"""
report.py — Report data models.
"""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ReportStatus(str, Enum):
    PENDING    = "pending"
    GENERATING = "generating"
    READY      = "ready"
    FAILED     = "failed"


class ReportGenerateRequest(BaseModel):
    title:      str       = Field(..., min_length=3, max_length=200)
    date_from:  datetime
    date_to:    datetime
    categories: Optional[List[str]] = None   # filter by category; None = all
    include_shap: bool = True


class ReportResponse(BaseModel):
    id:         str
    title:      str
    status:     ReportStatus
    date_from:  datetime
    date_to:    datetime
    file_path:  Optional[str]
    file_size:  Optional[int]   # bytes
    created_by: str
    created_at: datetime
    summary:    Optional[Dict[str, Any]]


def build_report_document(
    title: str,
    date_from: datetime,
    date_to: datetime,
    created_by: str,
    categories: Optional[List[str]] = None,
) -> dict:
    now = datetime.now(timezone.utc)
    return {
        "title":      title,
        "status":     ReportStatus.PENDING.value,
        "date_from":  date_from,
        "date_to":    date_to,
        "categories": categories,
        "file_path":  None,
        "file_size":  None,
        "created_by": created_by,
        "created_at": now,
        "updated_at": now,
        "summary":    None,
        "error":      None,
    }
