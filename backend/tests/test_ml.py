"""tests/test_ml.py — ML engine unit tests."""
import pytest
from ml.risk_scorer import compute_risk_score, score_to_severity
from ml.shap_explainer import explain_risk_score
from ml.anomaly_detector import AnomalyDetector
import pandas as pd
import numpy as np


def test_risk_score_high_vt():
    score = compute_risk_score(
        vt_positives=60, vt_total=70, abuse_score=90,
        category="malware", country="RU",
    )
    assert score >= 70


def test_risk_score_clean():
    score = compute_risk_score(
        vt_positives=0, vt_total=70, abuse_score=0,
        category="unknown", country="US",
    )
    assert score < 20


def test_risk_score_range():
    for _ in range(20):
        import random
        score = compute_risk_score(
            vt_positives=random.randint(0, 70),
            vt_total=72,
            abuse_score=random.randint(0, 100),
            category=random.choice(["malware", "spam", "unknown"]),
            country=random.choice(["US", "RU", "CN", None]),
        )
        assert 0 <= score <= 100


def test_severity_mapping():
    assert score_to_severity(85) == "critical"
    assert score_to_severity(65) == "high"
    assert score_to_severity(45) == "medium"
    assert score_to_severity(25) == "low"
    assert score_to_severity(5)  == "info"


def test_shap_contributions_sum_to_risk():
    shap = explain_risk_score(
        vt_positives=30, vt_total=72, abuse_score=60,
        category="phishing", country="CN",
    )
    risk = compute_risk_score(30, 72, 60, "phishing", "CN")
    total_shap = sum(shap.values())
    assert abs(total_shap - risk) < 0.1   # SHAP contributions sum to risk score


def test_anomaly_detector_train_predict():
    detector = AnomalyDetector(contamination=0.1)
    df = pd.DataFrame({
        "vt_positives": list(range(20)),
        "vt_total":     [72] * 20,
        "abuse_score":  [i * 5 for i in range(20)],
        "risk_score":   [i * 5 for i in range(20)],
        "retry_count":  [1] * 20,
    })
    detector.train(df)
    scores, flags = detector.predict(df)
    assert len(scores) == 20
    assert isinstance(flags[0], (bool, np.bool_))


def test_anomaly_detector_untrained():
    detector = AnomalyDetector.__new__(AnomalyDetector)
    detector._model  = None
    detector._scaler = None
    detector._contamination = 0.05
    df = pd.DataFrame({"vt_positives": [1], "vt_total": [10],
                       "abuse_score": [5], "risk_score": [10], "retry_count": [1]})
    scores, flags = detector.predict(df)
    assert len(scores) == 1
