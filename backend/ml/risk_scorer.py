"""
ml/risk_scorer.py — Weighted 5-factor risk scoring model.

Factors:
  1. VirusTotal detection ratio   (weight: 35%)
  2. AbuseIPDB confidence score   (weight: 30%)
  3. Historical frequency          (weight: 15%)
  4. Category severity multiplier  (weight: 12%)
  5. Geolocation risk              (weight:  8%)

Output: risk_score ∈ [0, 100] → maps to severity label
"""
from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Category severity multipliers (0.0 → 1.0)
CATEGORY_WEIGHTS = {
    "ransomware":    1.0,
    "malware":       0.95,
    "botnet":        0.85,
    "phishing":      0.80,
    "ddos":          0.75,
    "cryptojacking": 0.70,
    "spam":          0.45,
    "unknown":       0.30,
}

# High-risk country codes (simplified)
HIGH_RISK_COUNTRIES = {"CN", "RU", "KP", "IR", "VN", "UA", "RO", "BR"}
MED_RISK_COUNTRIES  = {"NG", "IN", "PK", "ID", "EG", "MX", "TH"}


def compute_risk_score(
    vt_positives:    Optional[int],
    vt_total:        Optional[int],
    abuse_score:     Optional[int],
    category:        str,
    country:         Optional[str],
    historical_count: int = 1,
) -> float:
    """
    Compute composite risk score in [0, 100].

    Args:
        vt_positives:    Number of VirusTotal engine positives.
        vt_total:        Total VirusTotal engines checked.
        abuse_score:     AbuseIPDB confidence score (0–100).
        category:        Threat category string.
        country:         ISO country code.
        historical_count: Times this IP/URL has appeared in DB.

    Returns:
        Float score ∈ [0, 100].
    """
    # Factor 1 — VirusTotal ratio (35%)
    if vt_positives is not None and vt_total and vt_total > 0:
        vt_ratio  = vt_positives / vt_total
        vt_factor = min(vt_ratio * 2.5, 1.0)   # cap at 100%
    else:
        vt_factor = 0.0
    f1 = vt_factor * 35

    # Factor 2 — AbuseIPDB (30%)
    abuse  = (abuse_score or 0) / 100
    f2 = abuse * 30

    # Factor 3 — Historical frequency (15%)
    freq_score = min((historical_count - 1) / 10, 1.0)  # normalize: 10+ = max
    f3 = freq_score * 15

    # Factor 4 — Category weight (12%)
    cat_weight = CATEGORY_WEIGHTS.get(category, 0.3)
    f4 = cat_weight * 12

    # Factor 5 — Geolocation (8%)
    geo = 0.0
    if country in HIGH_RISK_COUNTRIES:
        geo = 1.0
    elif country in MED_RISK_COUNTRIES:
        geo = 0.5
    f5 = geo * 8

    score = f1 + f2 + f3 + f4 + f5
    return round(min(score, 100.0), 2)


def score_to_severity(score: float) -> str:
    """Map numeric risk score to severity label."""
    if score >= 80: return "critical"
    if score >= 60: return "high"
    if score >= 40: return "medium"
    if score >= 20: return "low"
    return "info"
