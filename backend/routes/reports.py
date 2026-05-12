"""
routes/reports.py — PDF report CRUD endpoints.

POST /reports/generate   — generate PDF report (role: user+)
GET  /reports            — list all reports
GET  /reports/{id}/download — download PDF file
DELETE /reports/{id}     — delete report (admin)
"""
from __future__ import annotations

import logging
import os
from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import FileResponse

from database import get_db
from middleware.auth_middleware import get_current_user, require_admin, require_user
from models.report import ReportGenerateRequest, ReportStatus, build_report_document

logger = logging.getLogger(__name__)
router = APIRouter()


def _envelope(data, message="OK", success=True):
    return {"success": success, "data": data, "message": message,
            "timestamp": datetime.now(timezone.utc).isoformat()}


async def _generate_report_bg(report_id: str, title: str, date_from, date_to, categories):
    """Background task: generate PDF and update MongoDB record."""
    from database import get_db as _get_db
    from services.report_generator import generate_pdf_report

    db = _get_db()
    oid = ObjectId(report_id)
    await db.reports.update_one({"_id": oid}, {"$set": {"status": ReportStatus.GENERATING.value}})
    try:
        file_path, file_size, summary = await generate_pdf_report(
            db=db, report_id=report_id, title=title,
            date_from=date_from, date_to=date_to, categories=categories,
        )
        await db.reports.update_one({"_id": oid}, {"$set": {
            "status":    ReportStatus.READY.value,
            "file_path": file_path,
            "file_size": file_size,
            "summary":   summary,
            "updated_at": datetime.now(timezone.utc),
        }})
    except Exception as exc:
        logger.error("Report generation failed: %s", exc)
        await db.reports.update_one({"_id": oid}, {"$set": {
            "status": ReportStatus.FAILED.value,
            "error":  str(exc),
        }})


@router.post("/generate", status_code=201, summary="Generate a PDF report")
async def generate_report(
    body: ReportGenerateRequest,
    background_tasks: BackgroundTasks,
    db=Depends(get_db),
    current_user: dict = Depends(require_user),
):
    doc = build_report_document(
        title=body.title,
        date_from=body.date_from,
        date_to=body.date_to,
        created_by=current_user["_id"],
        categories=body.categories,
    )
    result = await db.reports.insert_one(doc)
    report_id = str(result.inserted_id)

    background_tasks.add_task(
        _generate_report_bg,
        report_id=report_id,
        title=body.title,
        date_from=body.date_from,
        date_to=body.date_to,
        categories=body.categories,
    )
    return _envelope(
        data={"report_id": report_id, "status": "pending"},
        message="Report generation started",
    )


@router.get("/", summary="List all reports")
async def list_reports(db=Depends(get_db), current_user: dict = Depends(get_current_user)):
    query = {} if current_user.get("role") == "admin" else {"created_by": current_user["_id"]}
    docs  = await db.reports.find(query).sort("created_at", -1).to_list(100)
    items = [{
        "id":         str(d["_id"]),
        "title":      d["title"],
        "status":     d["status"],
        "created_at": d["created_at"].isoformat() if d.get("created_at") else None,
        "file_size":  d.get("file_size"),
        "summary":    d.get("summary"),
    } for d in docs]
    return _envelope(data=items, message=f"{len(items)} reports found")


@router.get("/{report_id}/download", summary="Download PDF report")
async def download_report(
    report_id: str,
    db=Depends(get_db),
    _=Depends(get_current_user),
):
    try:
        oid = ObjectId(report_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid report ID")

    doc = await db.reports.find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=404, detail="Report not found")
    if doc["status"] != ReportStatus.READY.value:
        raise HTTPException(status_code=409, detail=f"Report not ready — status: {doc['status']}")
    if not doc.get("file_path") or not os.path.exists(doc["file_path"]):
        raise HTTPException(status_code=404, detail="Report file not found on disk")

    return FileResponse(
        path=doc["file_path"],
        filename=f"threatintel_report_{report_id}.pdf",
        media_type="application/pdf",
    )


@router.delete("/{report_id}", summary="Delete report (admin)")
async def delete_report(
    report_id: str,
    db=Depends(get_db),
    _=Depends(require_admin),
):
    try:
        oid = ObjectId(report_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid report ID")

    doc = await db.reports.find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=404, detail="Report not found")

    # Remove file from disk
    if doc.get("file_path") and os.path.exists(doc["file_path"]):
        os.remove(doc["file_path"])

    await db.reports.delete_one({"_id": oid})
    return _envelope(data={"deleted_id": report_id}, message="Report deleted")
