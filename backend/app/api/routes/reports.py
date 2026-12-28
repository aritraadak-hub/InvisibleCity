"""Report generation & download routes (PDF and CSV)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.database.session import get_db
from app.models.domain import Report, User
from app.schemas.domain import ReportGenerateRequest, ReportOut
from app.services.audit_service import log_audit_event
from app.services.report_service import build_report_payload

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("", response_model=list[ReportOut])
def list_reports(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("reports:read")),
) -> list[ReportOut]:
    items = db.query(Report).order_by(Report.created_at.desc()).limit(50).all()
    return [
        ReportOut(
            id=r.id,
            report_uid=r.report_uid,
            report_type=r.report_type,
            title=r.title,
            format=r.format,
            parameters=r.parameters,
            summary=r.summary,
            data_sources_used=r.data_sources_used,
            methodology=r.methodology,
            limitations=r.limitations,
            file_name=r.file_name,
            created_by_email=r.created_by.email if r.created_by else None,
            created_at=r.created_at,
        )
        for r in items
    ]


@router.post("/generate")
def generate_report(
    payload: ReportGenerateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("reports:generate")),
) -> Response:
    report, content_bytes = build_report_payload(
        db,
        report_type=payload.report_type,
        fmt=payload.format,
        title=payload.title,
        assessment_id=payload.assessment_id,
        user=user,
    )
    log_audit_event(
        db,
        action="report_generated",
        entity_type="report",
        entity_id=report.report_uid,
        user=user,
        details={"report_type": report.report_type, "format": report.format},
    )
    db.commit()

    media_type = "application/pdf" if report.format == "pdf" else "text/csv; charset=utf-8"
    return Response(
        content=content_bytes,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{report.file_name}"',
            "X-Report-UID": report.report_uid,
        },
    )


@router.get("/{report_id}/download")
def redownload_report(
    report_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("reports:read")),
) -> Response:
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")
    _, content_bytes = build_report_payload(
        db,
        report_type=report.report_type,
        fmt=report.format,
        title=report.title,
        assessment_id=(report.parameters or {}).get("assessment_id"),
        user=user,
    )
    media_type = "application/pdf" if report.format == "pdf" else "text/csv; charset=utf-8"
    return Response(
        content=content_bytes,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{report.file_name}"'},
    )
