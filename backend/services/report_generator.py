"""
services/report_generator.py — PDF report generation using ReportLab.
"""
from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from config import settings

logger = logging.getLogger(__name__)


async def generate_pdf_report(
    db,
    report_id: str,
    title: str,
    date_from: datetime,
    date_to: datetime,
    categories: Optional[List[str]] = None,
) -> str:
    """
    Generate a PDF threat intelligence report.
    Returns the file path of the generated PDF.
    """
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch, cm
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        HRFlowable, PageBreak,
    )
    from reportlab.lib.enums import TA_CENTER, TA_LEFT

    # ── Fetch data ─────────────────────────────────────────────────────────────
    query: dict = {"created_at": {"$gte": date_from, "$lte": date_to}}
    if categories:
        query["category"] = {"$in": categories}

    threats = await db.threats.find(query).sort("risk_score", -1).to_list(length=500)
    total   = len(threats)
    high_risk = [t for t in threats if t.get("severity") in ("high", "critical")]
    anomalies = [t for t in threats if t.get("is_anomaly")]
    avg_risk  = round(sum(t.get("risk_score", 0) for t in threats) / max(total, 1), 1)

    # ── File path ──────────────────────────────────────────────────────────────
    os.makedirs(settings.REPORTS_DIR, exist_ok=True)
    file_path = os.path.join(settings.REPORTS_DIR, f"{report_id}.pdf")

    # ── Styles ─────────────────────────────────────────────────────────────────
    styles = getSampleStyleSheet()
    title_style   = ParagraphStyle("Title",   parent=styles["Title"],   fontSize=20, spaceAfter=12, textColor=colors.HexColor("#1a1a2e"))
    heading_style = ParagraphStyle("Heading", parent=styles["Heading2"], fontSize=14, spaceBefore=16, textColor=colors.HexColor("#16213e"))
    body_style    = ParagraphStyle("Body",    parent=styles["BodyText"], fontSize=10, spaceAfter=6)
    danger_style  = ParagraphStyle("Danger",  parent=styles["BodyText"], fontSize=10, textColor=colors.red)

    # ── Build elements ────────────────────────────────────────────────────────
    elements = []

    # Header
    elements.append(Paragraph("🛡 ThreatIntel Dashboard", title_style))
    elements.append(Paragraph(title, heading_style))
    elements.append(Paragraph(
        f"Report Period: {date_from.strftime('%Y-%m-%d')} to {date_to.strftime('%Y-%m-%d')} | "
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        body_style,
    ))
    elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#1a1a2e")))
    elements.append(Spacer(1, 0.2 * inch))

    # Executive Summary
    elements.append(Paragraph("Executive Summary", heading_style))
    summary_data = [
        ["Metric", "Value"],
        ["Total Threats Detected",    str(total)],
        ["High / Critical Severity",  str(len(high_risk))],
        ["Anomalies Detected",        str(len(anomalies))],
        ["Average Risk Score",        str(avg_risk)],
        ["Date Range",                f"{date_from.strftime('%Y-%m-%d')} → {date_to.strftime('%Y-%m-%d')}"],
    ]
    summary_table = Table(summary_data, colWidths=[3.5 * inch, 3.5 * inch])
    summary_table.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, 0), colors.HexColor("#16213e")),
        ("TEXTCOLOR",    (0, 0), (-1, 0), colors.white),
        ("FONTNAME",     (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",     (0, 0), (-1, -1), 10),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f5f5f5"), colors.white]),
        ("GRID",         (0, 0), (-1, -1), 0.5, colors.grey),
        ("LEFTPADDING",  (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING",   (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 6),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 0.3 * inch))

    # Top 10 High-Risk Threats
    elements.append(Paragraph("Top 10 High-Risk Threats", heading_style))
    top_threats = sorted(threats, key=lambda x: x.get("risk_score", 0), reverse=True)[:10]
    if top_threats:
        threat_data = [["Target", "Category", "Risk Score", "Severity", "Country"]]
        for t in top_threats:
            threat_data.append([
                str(t.get("target", ""))[:35],
                str(t.get("category", "unknown")),
                str(t.get("risk_score", 0)),
                str(t.get("severity", "info")).upper(),
                str(t.get("country", "N/A")),
            ])
        t_table = Table(threat_data, colWidths=[2.2*inch, 1.2*inch, 1*inch, 1*inch, 0.8*inch])
        t_table.setStyle(TableStyle([
            ("BACKGROUND",   (0, 0), (-1, 0), colors.HexColor("#e63946")),
            ("TEXTCOLOR",    (0, 0), (-1, 0), colors.white),
            ("FONTNAME",     (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",     (0, 0), (-1, -1), 9),
            ("ROWBACKGROUNDS",(0, 1), (-1, -1), [colors.HexColor("#fff5f5"), colors.white]),
            ("GRID",         (0, 0), (-1, -1), 0.5, colors.grey),
            ("LEFTPADDING",  (0, 0), (-1, -1), 6),
            ("TOPPADDING",   (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING",(0, 0), (-1, -1), 4),
        ]))
        elements.append(t_table)
    else:
        elements.append(Paragraph("No high-risk threats found in this period.", body_style))

    elements.append(Spacer(1, 0.3 * inch))

    # Anomalies
    elements.append(Paragraph("Detected Anomalies", heading_style))
    if anomalies:
        for a in anomalies[:5]:
            shap = a.get("shap_explanation") or {}
            shap_str = ", ".join(f"{k}: {v}" for k, v in list(shap.items())[:3])
            elements.append(Paragraph(
                f"<b>{a.get('target')}</b> — Risk: {a.get('risk_score')} | "
                f"Anomaly Score: {a.get('anomaly_score', 'N/A')} | SHAP: [{shap_str}]",
                body_style,
            ))
    else:
        elements.append(Paragraph("No anomalies detected in this period.", body_style))

    elements.append(Spacer(1, 0.2 * inch))
    elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
    elements.append(Paragraph(
        "This report was auto-generated by ThreatIntel Dashboard ML Engine. "
        "Do not distribute outside your organization.",
        ParagraphStyle("Footer", parent=styles["BodyText"], fontSize=8, textColor=colors.grey),
    ))

    # Build PDF
    doc = SimpleDocTemplate(file_path, pagesize=A4, rightMargin=1*cm, leftMargin=1*cm,
                            topMargin=1.5*cm, bottomMargin=1.5*cm)
    doc.build(elements)

    file_size = os.path.getsize(file_path)
    logger.info("✅ PDF report generated: %s (%d bytes)", file_path, file_size)
    return file_path, file_size, {
        "total_threats": total,
        "high_risk": len(high_risk),
        "anomalies": len(anomalies),
        "avg_risk": avg_risk,
    }
