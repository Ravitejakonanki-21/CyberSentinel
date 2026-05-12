"""
services/ml_engine.py — ML orchestration: score + annotate threats.
"""
from __future__ import annotations

import logging
from typing import List

import pandas as pd

from ml.anomaly_detector import anomaly_detector
from ml.risk_scorer import compute_risk_score, score_to_severity
from ml.shap_explainer import explain_risk_score

logger = logging.getLogger(__name__)


async def score_and_annotate_threat(doc: dict) -> dict:
    """
    Compute risk_score, severity, SHAP explanation for a single threat document.
    Modifies doc in-place and returns it.
    """
    raw = doc.get("raw_data", {}) or {}
    vt_positives    = raw.get("vt_positives") or doc.get("vt_positives")
    vt_total        = raw.get("vt_total") or doc.get("vt_total")
    abuse_score     = raw.get("abuse_score") or doc.get("abuse_score")
    category        = doc.get("category", "unknown")
    country         = raw.get("country") or doc.get("country")

    risk_score = compute_risk_score(
        vt_positives=vt_positives,
        vt_total=vt_total,
        abuse_score=abuse_score,
        category=category,
        country=country,
    )
    severity = score_to_severity(risk_score)
    shap     = explain_risk_score(
        vt_positives=vt_positives,
        vt_total=vt_total,
        abuse_score=abuse_score,
        category=category,
        country=country,
    )

    doc.update({
        "risk_score":       risk_score,
        "severity":         severity,
        "shap_explanation": shap,
        "vt_positives":     vt_positives,
        "vt_total":         vt_total,
        "abuse_score":      abuse_score,
        "country":          country,
    })
    return doc


async def run_anomaly_detection_on_db(db) -> int:
    """
    Load all threats from MongoDB, train/re-score anomaly detector,
    and update each document with is_anomaly + anomaly_score.
    Returns number of anomalies found.
    """
    docs = await db.threats.find({}).to_list(length=5000)
    if len(docs) < 10:
        logger.info("Not enough threats for anomaly detection (%d)", len(docs))
        return 0

    df = pd.DataFrame([{
        "vt_positives": d.get("vt_positives", 0) or 0,
        "vt_total":     max(d.get("vt_total", 1) or 1, 1),
        "abuse_score":  d.get("abuse_score", 0) or 0,
        "risk_score":   d.get("risk_score", 0) or 0,
        "retry_count":  1,
        "_id":          d["_id"],
    } for d in docs])

    anomaly_detector.train(df)
    scores, flags = anomaly_detector.predict(df)

    anomaly_count = 0
    for i, doc in enumerate(docs):
        is_anom  = bool(flags[i])
        anom_scr = round(float(scores[i]), 4)
        await db.threats.update_one(
            {"_id": doc["_id"]},
            {"$set": {"is_anomaly": is_anom, "anomaly_score": anom_scr}},
        )
        if is_anom:
            anomaly_count += 1

    logger.info("Anomaly detection complete: %d anomalies in %d threats", anomaly_count, len(docs))
    return anomaly_count
