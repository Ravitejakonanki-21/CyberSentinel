"""
routes/analytics.py — ML-powered analytics endpoints.

GET /analytics/trends     — threat counts over time
GET /analytics/anomalies  — detected anomalies list
GET /analytics/risk-map   — risk scores by category
GET /analytics/summary    — KPI stats for dashboard cards
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query

from database import get_db
from middleware.auth_middleware import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()


def _envelope(data, message="OK"):
    return {"success": True, "data": data, "message": message,
            "timestamp": datetime.now(timezone.utc).isoformat()}


# ── GET /analytics/summary ────────────────────────────────────────────────────

@router.get("/summary", summary="Dashboard KPI summary cards")
async def get_summary(db=Depends(get_db), _=Depends(get_current_user)):
    total          = await db.threats.count_documents({})
    high_risk      = await db.threats.count_documents({"severity": {"$in": ["high", "critical"]}})
    anomalies      = await db.threats.count_documents({"is_anomaly": True})
    last_24h       = await db.threats.count_documents({
        "created_at": {"$gte": datetime.now(timezone.utc) - timedelta(hours=24)}
    })

    # Average risk score
    pipeline = [{"$group": {"_id": None, "avg_risk": {"$avg": "$risk_score"}}}]
    result = await db.threats.aggregate(pipeline).to_list(1)
    avg_risk = round(result[0]["avg_risk"], 1) if result else 0.0

    return _envelope(data={
        "total_threats":  total,
        "high_risk_count": high_risk,
        "anomaly_count":  anomalies,
        "threats_24h":    last_24h,
        "avg_risk_score": avg_risk,
    }, message="Dashboard summary fetched")


# ── GET /analytics/trends ─────────────────────────────────────────────────────

@router.get("/trends", summary="Threat counts grouped by day")
async def get_trends(
    days: int = Query(30, ge=1, le=90),
    db=Depends(get_db),
    _=Depends(get_current_user),
):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    pipeline = [
        {"$match": {"created_at": {"$gte": since}}},
        {"$group": {
            "_id": {
                "year":  {"$year":  "$created_at"},
                "month": {"$month": "$created_at"},
                "day":   {"$dayOfMonth": "$created_at"},
            },
            "count":    {"$sum": 1},
            "avg_risk": {"$avg": "$risk_score"},
            "anomalies":{"$sum": {"$cond": ["$is_anomaly", 1, 0]}},
        }},
        {"$sort": {"_id.year": 1, "_id.month": 1, "_id.day": 1}},
    ]
    docs = await db.threats.aggregate(pipeline).to_list(length=days + 5)
    trend = [
        {
            "date":       f"{d['_id']['year']}-{d['_id']['month']:02d}-{d['_id']['day']:02d}",
            "count":      d["count"],
            "avg_risk":   round(d["avg_risk"], 1),
            "anomalies":  d["anomalies"],
        }
        for d in docs
    ]
    return _envelope(data=trend, message=f"Trends for last {days} days")


# ── GET /analytics/anomalies ──────────────────────────────────────────────────

@router.get("/anomalies", summary="List detected anomalies")
async def get_anomalies(
    limit: int = Query(50, ge=1, le=200),
    db=Depends(get_db),
    _=Depends(get_current_user),
):
    cursor = (
        db.threats.find({"is_anomaly": True})
        .sort("anomaly_score", 1)   # most anomalous first (lowest score)
        .limit(limit)
    )
    docs = await cursor.to_list(length=limit)
    from models.threat import threat_doc_to_response
    return _envelope(
        data=[threat_doc_to_response(d) for d in docs],
        message=f"Found {len(docs)} anomalies",
    )


# ── GET /analytics/risk-map ───────────────────────────────────────────────────

@router.get("/risk-map", summary="Risk scores aggregated by category")
async def get_risk_map(db=Depends(get_db), _=Depends(get_current_user)):
    pipeline = [
        {"$group": {
            "_id":       "$category",
            "count":     {"$sum": 1},
            "avg_risk":  {"$avg": "$risk_score"},
            "max_risk":  {"$max": "$risk_score"},
            "anomalies": {"$sum": {"$cond": ["$is_anomaly", 1, 0]}},
        }},
        {"$sort": {"avg_risk": -1}},
    ]
    docs = await db.threats.aggregate(pipeline).to_list(length=20)
    risk_map = [
        {
            "category":  d["_id"] or "unknown",
            "count":     d["count"],
            "avg_risk":  round(d["avg_risk"], 1),
            "max_risk":  round(d["max_risk"], 1),
            "anomalies": d["anomalies"],
        }
        for d in docs
    ]
    return _envelope(data=risk_map, message="Risk map fetched")


# ── GET /analytics/by-country ─────────────────────────────────────────────────

@router.get("/by-country", summary="Threat counts by country (for heatmap)")
async def get_by_country(db=Depends(get_db), _=Depends(get_current_user)):
    pipeline = [
        {"$match": {"country": {"$ne": None}}},
        {"$group": {
            "_id":      "$country",
            "count":    {"$sum": 1},
            "avg_risk": {"$avg": "$risk_score"},
        }},
        {"$sort": {"count": -1}},
        {"$limit": 50},
    ]
    docs = await db.threats.aggregate(pipeline).to_list(length=50)
    return _envelope(
        data=[{"country": d["_id"], "count": d["count"], "avg_risk": round(d["avg_risk"], 1)} for d in docs],
        message="Country distribution fetched",
    )
