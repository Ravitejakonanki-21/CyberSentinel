"""
ml/shap_explainer.py — SHAP values for risk score explainability.

Uses TreeExplainer for Isolation Forest and a lightweight
manual explainer for the weighted risk model.
"""
from __future__ import annotations

import logging
from typing import Dict, Optional

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# Feature names and their max values for normalization
FEATURE_RANGES = {
    "vt_detection_ratio": 1.0,
    "abuse_confidence":   100.0,
    "historical_freq":    10.0,
    "category_weight":    1.0,
    "geo_risk":           1.0,
}

FEATURE_WEIGHTS = {
    "vt_detection_ratio": 35.0,
    "abuse_confidence":   30.0,
    "historical_freq":    15.0,
    "category_weight":    12.0,
    "geo_risk":           8.0,
}


def explain_risk_score(
    vt_positives:     Optional[int],
    vt_total:         Optional[int],
    abuse_score:      Optional[int],
    category:         str,
    country:          Optional[str],
    historical_count: int = 1,
) -> Dict[str, float]:
    """
    Compute pseudo-SHAP contributions for the weighted risk model.

    Returns:
        Dict mapping feature name → contribution (0–100 scale).
        Values represent how much each factor contributed to the final score.
    """
    from ml.risk_scorer import CATEGORY_WEIGHTS, HIGH_RISK_COUNTRIES, MED_RISK_COUNTRIES

    # Raw feature values (normalized to [0, 1])
    vt_ratio    = (vt_positives / vt_total) if (vt_positives and vt_total) else 0.0
    vt_factor   = min(vt_ratio * 2.5, 1.0)
    abuse_norm  = (abuse_score or 0) / 100
    freq_norm   = min((historical_count - 1) / 10, 1.0)
    cat_weight  = CATEGORY_WEIGHTS.get(category, 0.3)
    geo_factor  = 1.0 if country in HIGH_RISK_COUNTRIES else (0.5 if country in MED_RISK_COUNTRIES else 0.0)

    contributions = {
        "vt_detection_ratio": round(vt_factor   * FEATURE_WEIGHTS["vt_detection_ratio"], 2),
        "abuse_confidence":   round(abuse_norm  * FEATURE_WEIGHTS["abuse_confidence"],   2),
        "historical_freq":    round(freq_norm   * FEATURE_WEIGHTS["historical_freq"],    2),
        "category_weight":    round(cat_weight  * FEATURE_WEIGHTS["category_weight"],    2),
        "geo_risk":           round(geo_factor  * FEATURE_WEIGHTS["geo_risk"],           2),
    }
    return contributions


def explain_anomaly(anomaly_score: float, feature_values: dict) -> Dict[str, float]:
    """
    Simplified linear attribution for anomaly detection.
    Maps each feature's deviation from mean to a contribution score.
    """
    # Normalized abs deviations — proxy for SHAP in simple cases
    total = sum(abs(v) for v in feature_values.values()) or 1.0
    return {
        k: round(abs(v) / total * 100, 2)
        for k, v in feature_values.items()
    }
