"""
config.py — Application configuration via Pydantic BaseSettings.

All values read from environment variables or .env file.
Never hardcode secrets — everything comes from here.
"""
from __future__ import annotations

from functools import lru_cache
from typing import List, Optional

from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ── App ──────────────────────────────────────────────────────────────────
    APP_NAME: str = "CyberSentinel"
    APP_VERSION: str = "1.0.0"
    ENV: str = "development"           # development | staging | production
    DEBUG: bool = True
    API_PREFIX: str = "/api/v1"
    ALLOWED_HOSTS: List[str] = ["*"]
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",        # Vite dev server
        "http://localhost:3000",
        "https://threat-intel.vercel.app",
    ]

    # ── Security / JWT ────────────────────────────────────────────────────────
    SECRET_KEY: str = "change-me-minimum-32-characters-long!!"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ── MongoDB Atlas ─────────────────────────────────────────────────────────
    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB_NAME: str = "threat_intel"

    # ── Redis / Upstash (use rediss:// for SSL in production) ─────────────────
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── Celery ────────────────────────────────────────────────────────────────
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    # ── External APIs ─────────────────────────────────────────────────────────
    VIRUSTOTAL_API_KEY: Optional[str] = None
    ABUSEIPDB_API_KEY: Optional[str] = None
    THREAT_FETCH_INTERVAL_MINUTES: int = 30

    # ── Rate limiting ─────────────────────────────────────────────────────────
    RATE_LIMIT_REQUESTS: int = 100      # per minute per IP
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    # ── Reports ────────────────────────────────────────────────────────────────
    REPORTS_DIR: str = "/tmp/reports"   # override in prod to mounted volume

    # ── Logging ───────────────────────────────────────────────────────────────
    LOG_LEVEL: str = "INFO"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    @field_validator("ALLOWED_HOSTS", mode="before")
    @classmethod
    def parse_hosts(cls, v):
        if isinstance(v, str):
            return [h.strip() for h in v.split(",")]
        return v

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Singleton — same Settings instance for the process lifetime."""
    return Settings()


settings = get_settings()
