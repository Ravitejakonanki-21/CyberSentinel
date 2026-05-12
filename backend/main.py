"""
main.py — FastAPI application entrypoint.

Startup sequence:
  1. Connect MongoDB (Motor)
  2. Connect Redis (aioredis)
  3. Ensure DB indexes
  4. Mount all routers
  5. Register global exception handlers
  6. Register middleware (CORS, TrustedHost, rate-limiter)

All routes return a consistent envelope:
  { "success": bool, "data": any, "message": str, "timestamp": str }
"""
from __future__ import annotations

import logging
import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse

from config import settings
from database import (
    connect_mongodb,
    connect_redis,
    create_indexes,
    disconnect_mongodb,
    disconnect_redis,
)

# ── Routers (imported after DB modules to avoid circular imports) ──────────────
from routes.auth import router as auth_router
from routes.threats import router as threats_router
from routes.analytics import router as analytics_router
from routes.reports import router as reports_router
from middleware.rate_limiter import RateLimitMiddleware

logging.basicConfig(
    level=logging.getLevelName(settings.LOG_LEVEL),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# Ensure reports directory exists
os.makedirs(settings.REPORTS_DIR, exist_ok=True)


# ── Lifespan ──────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup → yield → Shutdown."""
    logger.info("🚀 Starting %s v%s [%s]", settings.APP_NAME, settings.APP_VERSION, settings.ENV)
    await connect_mongodb()
    await connect_redis()
    await create_indexes()
    logger.info("✅ All connections established — API ready")
    yield
    logger.info("⬇️  Shutting down...")
    await disconnect_redis()
    await disconnect_mongodb()
    logger.info("✅ Shutdown complete")


# ── Application factory ────────────────────────────────────────────────────────

def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "AI-Powered Threat Intelligence Dashboard — "
            "real-time cybersecurity analytics with ML anomaly detection."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # ── Middleware (order matters — outermost runs first) ─────────────────────
    # 1. TrustedHost — rejects requests with invalid Host headers
    if settings.ENV == "production":
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=settings.ALLOWED_HOSTS,
        )

    # 2. CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Response-Time-Ms"],
    )

    # 3. Rate limiter (100 req/min per IP, backed by Redis)
    app.add_middleware(RateLimitMiddleware)

    # ── Request ID + timing middleware ────────────────────────────────────────
    @app.middleware("http")
    async def request_context_middleware(request: Request, call_next):
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        start = datetime.now(timezone.utc)

        response = await call_next(request)

        elapsed_ms = (datetime.now(timezone.utc) - start).total_seconds() * 1000
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time-Ms"] = f"{elapsed_ms:.2f}"
        return response

    # ── Routers ───────────────────────────────────────────────────────────────
    prefix = settings.API_PREFIX
    app.include_router(auth_router,      prefix=f"{prefix}/auth",      tags=["Authentication"])
    app.include_router(threats_router,   prefix=f"{prefix}/threats",   tags=["Threats"])
    app.include_router(analytics_router, prefix=f"{prefix}/analytics", tags=["Analytics"])
    app.include_router(reports_router,   prefix=f"{prefix}/reports",   tags=["Reports"])

    # ── Health check ──────────────────────────────────────────────────────────
    @app.get("/health", tags=["Health"], summary="Liveness probe")
    async def health_check():
        return _envelope(
            data={
                "status": "healthy",
                "version": settings.APP_VERSION,
                "env": settings.ENV,
            },
            message="Service is running",
        )

    @app.get("/health/ready", tags=["Health"], summary="Readiness probe")
    async def readiness_check():
        from database import get_db, get_redis
        checks: dict = {}
        all_ok = True

        # MongoDB ping
        try:
            await get_db().client.admin.command("ping")
            checks["mongodb"] = "healthy"
        except Exception as exc:
            checks["mongodb"] = f"unhealthy: {exc}"
            all_ok = False

        # Redis ping
        try:
            await get_redis().ping()
            checks["redis"] = "healthy"
        except Exception as exc:
            checks["redis"] = f"unhealthy: {exc}"
            all_ok = False

        return JSONResponse(
            status_code=status.HTTP_200_OK if all_ok else status.HTTP_503_SERVICE_UNAVAILABLE,
            content=_envelope(
                data={"status": "ready" if all_ok else "degraded", "checks": checks},
                message="Readiness check complete",
                success=all_ok,
            ),
        )

    # ── Global exception handlers ─────────────────────────────────────────────
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=_envelope(
                data={"errors": exc.errors()},
                message="Validation error",
                success=False,
            ),
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        logger.error("Unhandled exception on %s: %s", request.url.path, exc, exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_envelope(
                data=None,
                message="Internal server error",
                success=False,
            ),
        )

    return app


# ── Response envelope helper ──────────────────────────────────────────────────

def _envelope(
    data=None,
    message: str = "OK",
    success: bool = True,
) -> dict:
    return {
        "success": success,
        "data": data,
        "message": message,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# ── WSGI entrypoint ───────────────────────────────────────────────────────────
app = create_app()
