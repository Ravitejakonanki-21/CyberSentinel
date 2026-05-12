"""
database.py — Async database connections.

MongoDB  : Motor (async driver) connected to MongoDB Atlas
Redis    : aioredis (async) connected to Upstash via SSL (rediss://)

Both clients are module-level singletons initialised at startup
and cleanly disposed at shutdown via FastAPI lifespan hooks.
"""
from __future__ import annotations

import logging
from typing import Optional

import redis.asyncio as aioredis
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from config import settings

logger = logging.getLogger(__name__)

# ── MongoDB ───────────────────────────────────────────────────────────────────
_mongo_client: Optional[AsyncIOMotorClient] = None
_mongo_db: Optional[AsyncIOMotorDatabase] = None


async def connect_mongodb() -> None:
    """Open the Motor connection pool."""
    global _mongo_client, _mongo_db
    _mongo_client = AsyncIOMotorClient(
        settings.MONGODB_URL,
        serverSelectionTimeoutMS=5000,
        maxPoolSize=20,
        minPoolSize=2,
    )
    _mongo_db = _mongo_client[settings.MONGODB_DB_NAME]
    # Verify connection
    await _mongo_client.admin.command("ping")
    logger.info("✅ MongoDB connected — db=%s", settings.MONGODB_DB_NAME)


async def disconnect_mongodb() -> None:
    """Close the Motor connection pool."""
    global _mongo_client
    if _mongo_client:
        _mongo_client.close()
        logger.info("MongoDB disconnected")


def get_db() -> AsyncIOMotorDatabase:
    """Return the active database handle (used in route dependencies)."""
    if _mongo_db is None:
        raise RuntimeError("MongoDB not initialised — call connect_mongodb() first")
    return _mongo_db


# ── Redis ─────────────────────────────────────────────────────────────────────
_redis_client: Optional[aioredis.Redis] = None


async def connect_redis() -> None:
    """Open the Redis connection pool (SSL-aware for Upstash)."""
    global _redis_client
    _redis_client = aioredis.from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True,
        max_connections=20,
        socket_timeout=5,
    )
    # Verify connection
    await _redis_client.ping()
    logger.info("✅ Redis connected — %s", settings.REDIS_URL.split("@")[-1])


async def disconnect_redis() -> None:
    """Close the Redis connection pool."""
    global _redis_client
    if _redis_client:
        await _redis_client.aclose()
        logger.info("Redis disconnected")


def get_redis() -> aioredis.Redis:
    """Return the active Redis client (used in route dependencies)."""
    if _redis_client is None:
        raise RuntimeError("Redis not initialised — call connect_redis() first")
    return _redis_client


# ── Index bootstrap ────────────────────────────────────────────────────────────

async def create_indexes() -> None:
    """
    Ensure all required MongoDB indexes exist.
    Called once at startup — idempotent (Motor skips if already present).
    """
    db = get_db()

    # threats collection
    await db.threats.create_index([("ip_address", 1)])
    await db.threats.create_index([("created_at", -1)])
    await db.threats.create_index([("risk_score", -1)])
    await db.threats.create_index([("category", 1), ("created_at", -1)])
    await db.threats.create_index([("is_anomaly", 1)])

    # users collection
    await db.users.create_index([("email", 1)], unique=True)
    await db.users.create_index([("username", 1)], unique=True)

    # reports collection
    await db.reports.create_index([("created_at", -1)])
    await db.reports.create_index([("created_by", 1)])

    logger.info("✅ MongoDB indexes ensured")
