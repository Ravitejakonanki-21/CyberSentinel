"""tests/test_threats.py — Threat endpoint tests."""
import pytest

pytestmark = pytest.mark.asyncio


@pytest.mark.asyncio
async def test_list_threats_authenticated(client, auth_headers):
    resp = await client.get("/api/v1/threats/", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert "items" in data["data"]
    assert "total" in data["data"]


@pytest.mark.asyncio
async def test_list_threats_unauthenticated(client):
    resp = await client.get("/api/v1/threats/")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_scan_target(client, auth_headers):
    resp = await client.post("/api/v1/threats/scan",
        json={"target": "8.8.8.8", "scan_type": "ip"},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["target"] == "8.8.8.8"
    assert "risk_score" in data
    assert 0 <= data["risk_score"] <= 100


@pytest.mark.asyncio
async def test_get_threat_invalid_id(client, auth_headers):
    resp = await client.get("/api/v1/threats/invalid-id", headers=auth_headers)
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_get_threat_not_found(client, auth_headers):
    resp = await client.get(
        "/api/v1/threats/507f1f77bcf86cd799439011",
        headers=auth_headers,
    )
    assert resp.status_code == 404
