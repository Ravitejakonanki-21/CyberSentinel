"""
services/threat_ingestion.py — Fetch threat data from VirusTotal + AbuseIPDB.
"""
from __future__ import annotations

import asyncio
import ipaddress
import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple

import httpx

from config import settings
from models.threat import ThreatCategory, build_threat_document

logger = logging.getLogger(__name__)

VT_BASE   = "https://www.virustotal.com/api/v3"
ABUSE_BASE = "https://api.abuseipdb.com/api/v2"

# Sample IPs used when API keys are absent (demo / testing mode)
_DEMO_IPS = [
    "1.1.1.1", "8.8.8.8", "45.33.32.156",
    "192.168.1.1", "10.0.0.1", "185.220.101.1",
]


def _is_ip(target: str) -> bool:
    try:
        ipaddress.ip_address(target)
        return True
    except ValueError:
        return False


def _detect_type(target: str) -> str:
    if _is_ip(target):
        return "ip"
    if re.match(r"^https?://", target):
        return "url"
    return "domain"


# ── VirusTotal ────────────────────────────────────────────────────────────────

async def fetch_virustotal_ip(ip: str, client: httpx.AsyncClient) -> Optional[Dict[str, Any]]:
    if not settings.VIRUSTOTAL_API_KEY:
        return _demo_vt_data(ip)
    try:
        resp = await client.get(
            f"{VT_BASE}/ip_addresses/{ip}",
            headers={"x-apikey": settings.VIRUSTOTAL_API_KEY},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json().get("data", {}).get("attributes", {})
        stats = data.get("last_analysis_stats", {})
        return {
            "vt_positives": stats.get("malicious", 0),
            "vt_total":     sum(stats.values()),
            "country":      data.get("country"),
            "isp":          data.get("as_owner"),
            "ip_address":   ip,
        }
    except Exception as exc:
        logger.warning("VirusTotal IP lookup failed for %s: %s", ip, exc)
        return None


async def fetch_virustotal_url(url: str, client: httpx.AsyncClient) -> Optional[Dict[str, Any]]:
    if not settings.VIRUSTOTAL_API_KEY:
        return _demo_vt_data(url)
    try:
        import base64
        url_id = base64.urlsafe_b64encode(url.encode()).decode().rstrip("=")
        resp = await client.get(
            f"{VT_BASE}/urls/{url_id}",
            headers={"x-apikey": settings.VIRUSTOTAL_API_KEY},
            timeout=10,
        )
        resp.raise_for_status()
        data  = resp.json().get("data", {}).get("attributes", {})
        stats = data.get("last_analysis_stats", {})
        return {
            "vt_positives": stats.get("malicious", 0),
            "vt_total":     sum(stats.values()),
            "ip_address":   None,
            "country":      None,
            "isp":          None,
        }
    except Exception as exc:
        logger.warning("VirusTotal URL lookup failed for %s: %s", url, exc)
        return None


# ── AbuseIPDB ─────────────────────────────────────────────────────────────────

async def fetch_abuseipdb(ip: str, client: httpx.AsyncClient) -> Optional[Dict[str, Any]]:
    if not settings.ABUSEIPDB_API_KEY:
        return _demo_abuse_data(ip)
    try:
        resp = await client.get(
            f"{ABUSE_BASE}/check",
            params={"ipAddress": ip, "maxAgeInDays": 30, "verbose": ""},
            headers={"Key": settings.ABUSEIPDB_API_KEY, "Accept": "application/json"},
            timeout=10,
        )
        resp.raise_for_status()
        d = resp.json().get("data", {})
        return {
            "abuse_score": d.get("abuseConfidenceScore", 0),
            "country":     d.get("countryCode"),
            "isp":         d.get("isp"),
            "ip_address":  ip,
            "category":    _abuse_category(d.get("reports", [])),
        }
    except Exception as exc:
        logger.warning("AbuseIPDB lookup failed for %s: %s", ip, exc)
        return None


# ── Orchestrator ──────────────────────────────────────────────────────────────

async def scan_target(target: str, scanned_by: Optional[str] = None) -> dict:
    """
    Scan a URL / IP against VirusTotal and AbuseIPDB.
    Returns a threat document ready to insert into MongoDB.
    """
    target_type = _detect_type(target)
    raw: Dict[str, Any] = {"ip_address": None, "country": None, "isp": None}

    async with httpx.AsyncClient() as client:
        tasks = []
        if target_type == "ip":
            tasks = [
                fetch_virustotal_ip(target, client),
                fetch_abuseipdb(target, client),
            ]
        else:
            tasks = [
                fetch_virustotal_url(target, client),
            ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

    for r in results:
        if isinstance(r, dict):
            raw.update({k: v for k, v in r.items() if v is not None})

    # Determine category from combined data
    raw.setdefault("category", _infer_category(raw))

    doc = build_threat_document(
        target=target,
        target_type=target_type,
        raw_data=raw,
        source="virustotal+abuseipdb" if target_type == "ip" else "virustotal",
        scanned_by=scanned_by,
    )
    return doc


async def bulk_ingest_demo_threats(db) -> int:
    """
    Ingest demo threat records (used when no API keys are configured).
    Returns the count of inserted records.
    """
    inserted = 0
    async with httpx.AsyncClient() as client:
        for ip in _DEMO_IPS:
            try:
                doc = await scan_target(ip, scanned_by="system")
                result = await db.threats.insert_one(doc)
                if result.inserted_id:
                    inserted += 1
            except Exception as exc:
                logger.warning("Demo ingest failed for %s: %s", ip, exc)
    return inserted


# ── Category inference ─────────────────────────────────────────────────────────

def _infer_category(raw: dict) -> str:
    abuse = raw.get("abuse_score", 0) or 0
    vt    = raw.get("vt_positives", 0) or 0
    if vt > 10:  return ThreatCategory.MALWARE.value
    if vt > 5:   return ThreatCategory.PHISHING.value
    if abuse > 80: return ThreatCategory.BOTNET.value
    if abuse > 50: return ThreatCategory.SPAM.value
    return ThreatCategory.UNKNOWN.value


def _abuse_category(reports: list) -> str:
    # AbuseIPDB category IDs: 18=Brute-Force, 19=DDoS, 21=Malware, 22=Phishing
    cats = {r.get("categories", []) for r in reports if isinstance(r, dict)}
    flat = [c for sub in cats for c in sub]
    if 21 in flat: return ThreatCategory.MALWARE.value
    if 22 in flat: return ThreatCategory.PHISHING.value
    if 19 in flat: return ThreatCategory.DDoS.value
    return ThreatCategory.SPAM.value


# ── Demo data (no API keys) ───────────────────────────────────────────────────

import random

def _demo_vt_data(target: str) -> dict:
    positives = random.randint(0, 30)
    return {
        "vt_positives": positives,
        "vt_total":     72,
        "country":      random.choice(["US", "CN", "RU", "DE", "BR", "IN"]),
        "isp":          "Demo ISP",
        "ip_address":   target if _is_ip(target) else None,
    }


def _demo_abuse_data(ip: str) -> dict:
    return {
        "abuse_score": random.randint(0, 100),
        "country":     random.choice(["US", "CN", "RU", "DE", "BR"]),
        "isp":         "Demo ISP",
        "ip_address":  ip,
        "category":    random.choice([c.value for c in ThreatCategory]),
    }
