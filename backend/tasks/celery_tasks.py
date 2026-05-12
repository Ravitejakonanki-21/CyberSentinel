"""
celery_tasks.py — Celery app definition and periodic task stubs.
Full task implementations added in Steps 3–4.
"""
from __future__ import annotations

import logging

from celery import Celery
from celery.schedules import crontab

from config import settings

logger = logging.getLogger(__name__)

# ── Celery app ────────────────────────────────────────────────────────────────
celery_app = Celery(
    "threat_intel",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["tasks.celery_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    result_expires=3600,         # Results kept for 1 hour
    worker_prefetch_multiplier=1,  # Fair task distribution
    task_acks_late=True,           # Acknowledge after completion (safer)
)

# ── Beat schedule (periodic tasks) ────────────────────────────────────────────
celery_app.conf.beat_schedule = {
    "fetch-threats-every-30-min": {
        "task": "tasks.celery_tasks.fetch_and_store_threats",
        "schedule": crontab(minute=f"*/{settings.THREAT_FETCH_INTERVAL_MINUTES}"),
    },
    "run-anomaly-detection-hourly": {
        "task": "tasks.celery_tasks.run_anomaly_detection",
        "schedule": crontab(minute=0),  # top of every hour
    },
}


# ── Task definitions ──────────────────────────────────────────────────────────

@celery_app.task(name="tasks.celery_tasks.fetch_and_store_threats", bind=True, max_retries=3)
def fetch_and_store_threats(self):
    """
    Periodic task: fetch threat data from VirusTotal + AbuseIPDB
    and persist to MongoDB. Implemented fully in STEP 3.
    """
    logger.info("Celery task: fetch_and_store_threats starting")
    try:
        # Placeholder — full implementation in Step 3
        import asyncio
        asyncio.run(_async_fetch_threats())
    except Exception as exc:
        logger.error("fetch_and_store_threats failed: %s", exc)
        raise self.retry(exc=exc, countdown=60)


@celery_app.task(name="tasks.celery_tasks.run_anomaly_detection", bind=True, max_retries=2)
def run_anomaly_detection(self):
    """
    Periodic task: run ML anomaly detection on recent threats.
    Implemented fully in STEP 4.
    """
    logger.info("Celery task: run_anomaly_detection starting")
    try:
        import asyncio
        asyncio.run(_async_run_anomaly_detection())
    except Exception as exc:
        logger.error("run_anomaly_detection failed: %s", exc)
        raise self.retry(exc=exc, countdown=120)


async def _async_fetch_threats():
    """Async implementation stub — replaced in Step 3."""
    pass


async def _async_run_anomaly_detection():
    """Async implementation stub — replaced in Step 4."""
    pass
