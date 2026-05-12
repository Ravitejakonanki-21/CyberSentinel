"""
rate_limiter.py — Sliding-window rate limiter backed by Redis.

Limit: RATE_LIMIT_REQUESTS per RATE_LIMIT_WINDOW_SECONDS per client IP.
Uses Redis INCR + EXPIRE for an atomic sliding window.

Returns HTTP 429 with Retry-After header when limit is exceeded.
"""
from __future__ import annotations

import logging
import time
from datetime import datetime, timezone

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from config import settings

logger = logging.getLogger(__name__)

# Paths that bypass rate limiting
_EXEMPT_PATHS = {"/health", "/health/ready", "/docs", "/redoc", "/openapi.json"}


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Per-IP sliding window rate limiter using Redis.
    Key pattern: rate_limit:{ip}:{window_bucket}
    """

    async def dispatch(self, request: Request, call_next):
        # Skip exempt paths
        if request.url.path in _EXEMPT_PATHS:
            return await call_next(request)

        # Get client IP (respects X-Forwarded-For from reverse proxies)
        client_ip = self._get_client_ip(request)

        try:
            from database import get_redis
            redis = get_redis()
        except RuntimeError:
            # Redis not ready yet — let the request through
            return await call_next(request)

        # Sliding window bucket (keyed by minute)
        window = int(time.time() // settings.RATE_LIMIT_WINDOW_SECONDS)
        key = f"rate_limit:{client_ip}:{window}"

        try:
            count = await redis.incr(key)
            if count == 1:
                # Set TTL on first increment
                await redis.expire(key, settings.RATE_LIMIT_WINDOW_SECONDS * 2)

            if count > settings.RATE_LIMIT_REQUESTS:
                logger.warning("Rate limit exceeded for IP %s (%d requests)", client_ip, count)
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    headers={
                        "Retry-After": str(settings.RATE_LIMIT_WINDOW_SECONDS),
                        "X-RateLimit-Limit": str(settings.RATE_LIMIT_REQUESTS),
                        "X-RateLimit-Remaining": "0",
                    },
                    content={
                        "success": False,
                        "data": None,
                        "message": f"Rate limit exceeded. Max {settings.RATE_LIMIT_REQUESTS} requests per minute.",
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    },
                )
        except Exception as exc:
            # Never block requests on Redis errors — degrade gracefully
            logger.error("Rate limiter Redis error: %s", exc)

        response = await call_next(request)
        remaining = max(0, settings.RATE_LIMIT_REQUESTS - (count if "count" in dir() else 0))
        response.headers["X-RateLimit-Limit"] = str(settings.RATE_LIMIT_REQUESTS)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response

    @staticmethod
    def _get_client_ip(request: Request) -> str:
        """Extract real client IP, honouring X-Forwarded-For."""
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        if request.client:
            return request.client.host
        return "unknown"
