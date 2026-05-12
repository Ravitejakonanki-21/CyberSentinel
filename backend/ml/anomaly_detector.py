"""
ml/anomaly_detector.py — Isolation Forest anomaly detection on threat data.

Trains on historical threat features and flags outliers as anomalies.
"""
from __future__ import annotations

import logging
import os
import pickle
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

logger = logging.getLogger(__name__)

MODEL_PATH  = "/tmp/isolation_forest.pkl"
SCALER_PATH = "/tmp/scaler.pkl"

# Feature columns used for training
FEATURE_COLS = [
    "vt_positives",
    "vt_ratio",          # vt_positives / vt_total
    "abuse_score",
    "risk_score",
    "retry_count",       # proxy: same IP seen multiple times
]


class AnomalyDetector:
    """
    Isolation Forest wrapper with persistence.

    Usage:
        detector = AnomalyDetector()
        detector.train(df)
        scores, is_anomaly = detector.predict(df)
    """

    def __init__(self, contamination: float = 0.05):
        self._contamination = contamination
        self._model: Optional[IsolationForest] = None
        self._scaler: Optional[StandardScaler] = None
        self._load_model()

    # ── Training ──────────────────────────────────────────────────────────────

    def train(self, df: pd.DataFrame) -> None:
        """Fit Isolation Forest on threat feature matrix."""
        X = self._extract_features(df)
        if X.shape[0] < 10:
            logger.warning("Not enough data to train anomaly detector (%d rows)", X.shape[0])
            return

        self._scaler = StandardScaler()
        X_scaled = self._scaler.fit_transform(X)

        self._model = IsolationForest(
            n_estimators=200,
            contamination=self._contamination,
            max_samples="auto",
            random_state=42,
            n_jobs=-1,
        )
        self._model.fit(X_scaled)
        self._save_model()
        logger.info("✅ Anomaly detector trained on %d samples", X.shape[0])

    # ── Prediction ────────────────────────────────────────────────────────────

    def predict(self, df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """
        Returns:
            scores    — anomaly scores (lower = more anomalous)
            is_anomaly — boolean mask (-1 from sklearn → True)
        """
        if self._model is None or self._scaler is None:
            logger.warning("Anomaly detector not trained — returning defaults")
            n = len(df)
            return np.zeros(n), np.zeros(n, dtype=bool)

        X = self._extract_features(df)
        X_scaled = self._scaler.transform(X)

        raw_preds  = self._model.predict(X_scaled)       # 1=normal, -1=anomaly
        scores     = self._model.score_samples(X_scaled)  # negative → anomalous

        is_anomaly = raw_preds == -1
        return scores, is_anomaly

    def predict_single(self, features: dict) -> Tuple[float, bool]:
        """Score a single threat dict."""
        df = pd.DataFrame([features])
        scores, flags = self.predict(df)
        return float(scores[0]), bool(flags[0])

    # ── Feature engineering ───────────────────────────────────────────────────

    @staticmethod
    def _extract_features(df: pd.DataFrame) -> np.ndarray:
        """Build the numeric feature matrix."""
        df = df.copy()
        df["vt_positives"] = df.get("vt_positives", 0).fillna(0).astype(float)
        df["vt_total"]     = df.get("vt_total", 1).fillna(1).replace(0, 1).astype(float)
        df["vt_ratio"]     = df["vt_positives"] / df["vt_total"]
        df["abuse_score"]  = df.get("abuse_score", 0).fillna(0).astype(float)
        df["risk_score"]   = df.get("risk_score", 0).fillna(0).astype(float)
        df["retry_count"]  = df.get("retry_count", 1).fillna(1).astype(float)

        return df[["vt_positives", "vt_ratio", "abuse_score", "risk_score", "retry_count"]].values

    # ── Persistence ───────────────────────────────────────────────────────────

    def _save_model(self) -> None:
        with open(MODEL_PATH, "wb") as f:
            pickle.dump(self._model, f)
        with open(SCALER_PATH, "wb") as f:
            pickle.dump(self._scaler, f)

    def _load_model(self) -> None:
        if os.path.exists(MODEL_PATH) and os.path.exists(SCALER_PATH):
            with open(MODEL_PATH, "rb") as f:
                self._model = pickle.load(f)
            with open(SCALER_PATH, "rb") as f:
                self._scaler = pickle.load(f)
            logger.info("Anomaly detector loaded from disk")


# Module-level singleton
anomaly_detector = AnomalyDetector()
