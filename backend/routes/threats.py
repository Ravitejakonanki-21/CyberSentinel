"""
routes/threats.py — Threat CRUD + on-demand scan endpoints.

GET  /threats            paginated list with filters
POST /threats/scan       on-demand IP/URL scan (role: user+)
GET  /threats/{id}       single threat detail
DELETE /threats/{id}     delete threat (role: admin)
"""
from __future__ import annotations

import logging
import math
from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status

from database import get_db
from middleware.auth_middleware import get_current_user, require_admin, require_user
from models.threat import ScanRequest, ThreatCategory, threat_doc_to_response
from services.threat_ingestion import scan_target
from services.ml_engine import score_and_annotate_threat

logger = logging.getLogger(__name__)
router = APIRouter()


def _envelope(data, message="OK", success=True):
    return {"success": success, "data": data, "message": message,
            "timestamp": datetime.now(timezone.utc).isoformat()}


# ── GET /threats ──────────────────────────────────────────────────────────────

@router.get("/", summary="List threats with pagination and filters")
async def list_threats(
    page:      int             = Query(1, ge=1),
    limit:     int             = Query(20, ge=1, le=100),
    category:  Optional[str]   = Query(None),
    severity:  Optional[str]   = Query(None),
    is_anomaly: Optional[bool] = Query(None),
    search:    Optional[str]   = Query(None),
    sort_by:   str             = Query("created_at"),
    sort_dir:  int             = Query(-1, ge=-1, le=1),
    db=Depends(get_db),
    _=Depends(get_current_user),   # any authenticated user
):
    query: dict = {}
    if category:    query["category"]   = category
    if severity:    query["severity"]   = severity
    if is_anomaly is not None:
        query["is_anomaly"] = is_anomaly
    if search:
        query["$or"] = [
            {"target":    {"$regex": search, "$options": "i"}},
            {"ip_address": {"$regex": search, "$options": "i"}},
            {"country":   {"$regex": search, "$options": "i"}},
        ]

    total  = await db.threats.count_documents(query)
    skip   = (page - 1) * limit
    cursor = db.threats.find(query).sort(sort_by, sort_dir).skip(skip).limit(limit)
    docs   = await cursor.to_list(length=limit)
    pages  = math.ceil(total / limit) if total else 1

    return _envelope(
        data={
            "items": [threat_doc_to_response(d) for d in docs],
            "total": total,
            "page":  page,
            "limit": limit,
            "pages": pages,
        },
        message=f"Found {total} threats",
    )


# ── POST /threats/scan ────────────────────────────────────────────────────────

@router.post("/scan", status_code=status.HTTP_201_CREATED, summary="Scan a URL or IP on-demand")
async def scan_target_endpoint(
    body: ScanRequest,
    db=Depends(get_db),
    current_user: dict = Depends(require_user),
):
    logger.info("On-demand scan: %s by %s", body.target, current_user["username"])
    doc = await scan_target(body.target, scanned_by=current_user["_id"])

    # Run ML scoring immediately
    doc = await score_and_annotate_threat(doc)

    result = await db.threats.insert_one(doc)
    doc["_id"] = result.inserted_id

    return _envelope(
        data=threat_doc_to_response(doc),
        message=f"Scan complete for {body.target}",
    )


# ── GET /threats/{id} ─────────────────────────────────────────────────────────

@router.get("/{threat_id}", summary="Get a single threat by ID")
async def get_threat(
    threat_id: str,
    db=Depends(get_db),
    _=Depends(get_current_user),
):
    try:
        oid = ObjectId(threat_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid threat ID format")

    doc = await db.threats.find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=404, detail="Threat not found")

    return _envelope(data=threat_doc_to_response(doc), message="Threat fetched")


# ── DELETE /threats/{id} ──────────────────────────────────────────────────────

@router.delete("/{threat_id}", status_code=status.HTTP_200_OK, summary="Delete a threat (admin)")
async def delete_threat(
    threat_id: str,
    db=Depends(get_db),
    _=Depends(require_admin),
):
    try:
        oid = ObjectId(threat_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid threat ID format")

    result = await db.threats.delete_one({"_id": oid})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Threat not found")

    return _envelope(data={"deleted_id": threat_id}, message="Threat deleted")
