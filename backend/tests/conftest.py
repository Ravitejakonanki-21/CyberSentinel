"""
tests/conftest.py — Shared pytest fixtures.
"""
from __future__ import annotations

import asyncio
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def client():
    """AsyncClient with in-memory MongoDB (mongomock)."""
    import mongomock_motor
    from unittest.mock import patch, AsyncMock
    import redis.asyncio as aioredis
    from fakeredis.aioredis import FakeRedis

    # Patch MongoDB with mongomock
    mock_client = mongomock_motor.AsyncMongoMockClient()
    mock_db     = mock_client["test_threat_intel"]

    fake_redis = FakeRedis()

    with patch("database._mongo_db", mock_db), \
         patch("database._mongo_client", mock_client), \
         patch("database._redis_client", fake_redis):

        from main import app
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            yield ac


@pytest_asyncio.fixture
async def registered_user(client: AsyncClient) -> dict:
    """Register a fresh user and return credentials."""
    import uuid
    suffix = uuid.uuid4().hex[:6]
    payload = {
        "username": f"user_{suffix}",
        "email":    f"user_{suffix}@example.com",
        "password": "SecurePass1",
    }
    await client.post("/api/v1/auth/register", json=payload)
    return payload


@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient, registered_user: dict) -> dict:
    """Return Authorization headers for a logged-in user."""
    resp = await client.post("/api/v1/auth/login", json={
        "email":    registered_user["email"],
        "password": registered_user["password"],
    })
    token = resp.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}
