"""
threat.py — Threat data models for MongoDB documents and API I/O.
"""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ThreatCategory(str, Enum):
    MALWARE       = "malware"
    PHISHING      = "phishing"
    SPAM          = "spam"
    BOTNET        = "botnet"
    RANSOMWARE    = "ransomware"
    DDoS          = "ddos"
    CRYPTOJACKING = "cryptojacking"
    UNKNOWN       = "unknown"


class ThreatSeverity(str, Enum):
    CRITICAL = "critical"   # risk_score >= 80
    HIGH     = "high"       # risk_score >= 60
    MEDIUM   = "medium"     # risk_score >= 40
    LOW      = "low"        # risk_score >= 20
    INFO     = "info"       # risk_score < 20


class ScanRequest(BaseModel):
    target: str = Field(..., description="IP address or URL to scan")
    scan_type: str = Field("auto", description="auto | ip | url")


class ThreatResponse(BaseModel):
    id:              str
    target:          str
    target_type:     str                      # ip | url | domain
    ip_address:      Optional[str]
    category:        ThreatCategory
    severity:        ThreatSeverity
    risk_score:      float = Field(ge=0, le=100)
    is_anomaly:      bool
    anomaly_score:   Optional[float]
    country:         Optional[str]
    isp:             Optional[str]
    abuse_score:     Optional[int]            # AbuseIPDB 0-100
    vt_positives:    Optional[int]            # VirusTotal detections
    vt_total:        Optional[int]
    shap_explanation: Optional[Dict[str, float]]
    raw_data:        Optional[Dict[str, Any]]
    source:          str                      # virustotal | abuseipdb | manual
    created_at:      datetime
    scanned_by:      Optional[str]            # user who triggered manual scan


class ThreatListResponse(BaseModel):
    items:   List[ThreatResponse]
    total:   int
    page:    int
    limit:   int
    pages:   int


def build_threat_document(
    target: str,
    target_type: str,
    raw_data: Dict[str, Any],
    source: str,
    scanned_by: Optional[str] = None,
) -> dict:
    """Build a threat MongoDB document from raw API data."""
    now = datetime.now(timezone.utc)
    return {
        "target":           target,
        "target_type":      target_type,
        "ip_address":       raw_data.get("ip_address"),
        "category":         raw_data.get("category", ThreatCategory.UNKNOWN.value),
        "severity":         ThreatSeverity.INFO.value,  # updated by ML engine
        "risk_score":       0.0,                        # updated by ML engine
        "is_anomaly":       False,
        "anomaly_score":    None,
        "country":          raw_data.get("country"),
        "isp":              raw_data.get("isp"),
        "abuse_score":      raw_data.get("abuse_score"),
        "vt_positives":     raw_data.get("vt_positives"),
        "vt_total":         raw_data.get("vt_total"),
        "shap_explanation": None,
        "raw_data":         raw_data,
        "source":           source,
        "created_at":       now,
        "updated_at":       now,
        "scanned_by":       scanned_by,
    }


def threat_doc_to_response(doc: dict) -> dict:
    return {
        "id":               str(doc.get("_id", "")),
        "target":           doc.get("target", ""),
        "target_type":      doc.get("target_type", "unknown"),
        "ip_address":       doc.get("ip_address"),
        "category":         doc.get("category", "unknown"),
        "severity":         doc.get("severity", "info"),
        "risk_score":       doc.get("risk_score", 0.0),
        "is_anomaly":       doc.get("is_anomaly", False),
        "anomaly_score":    doc.get("anomaly_score"),
        "country":          doc.get("country"),
        "isp":              doc.get("isp"),
        "abuse_score":      doc.get("abuse_score"),
        "vt_positives":     doc.get("vt_positives"),
        "vt_total":         doc.get("vt_total"),
        "shap_explanation": doc.get("shap_explanation"),
        "raw_data":         doc.get("raw_data"),
        "source":           doc.get("source", "unknown"),
        "created_at":       doc.get("created_at", datetime.now(timezone.utc)),
        "scanned_by":       doc.get("scanned_by"),
    }
