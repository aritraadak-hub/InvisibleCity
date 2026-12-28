"""Data import wizard routes (GeoJSON, CSV coordinates, CSV WKT)."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.exceptions import SpatialValidationError
from app.database.session import get_db
from app.models.domain import ImportJob, User
from app.services.audit_service import log_audit_event
from app.services.import_service import execute_import, preview_import_file

router = APIRouter(prefix="/imports", tags=["Data Import"])


@router.post("/preview")
async def preview_file(
    file: UploadFile = File(...),
    file_format: str = Form(...),
    _: User = Depends(require_permission("imports:execute")),
) -> dict[str, Any]:
    content = await file.read()
    if len(content) > 15 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File exceeds 15 MB upload limit.")
    try:
        return preview_import_file(file.filename or "upload", content, file_format)
    except SpatialValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/execute")
async def run_import(
    file: UploadFile = File(...),
    file_format: str = Form(...),
    declared_crs: str = Form(...),
    field_mapping_json: str = Form("{}"),
    default_source_id: int | None = Form(None),
    dry_run: bool = Form(False),
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("imports:execute")),
) -> dict[str, Any]:
    content = await file.read()
    try:
        field_mapping = json.loads(field_mapping_json) if field_mapping_json else {}
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="field_mapping_json must be valid JSON.")

    try:
        result = execute_import(
            db,
            filename=file.filename or "upload",
            content=content,
            file_format=file_format,
            declared_crs=declared_crs,
            field_mapping=field_mapping,
            default_source_id=default_source_id,
            dry_run=dry_run,
            user=user,
        )
    except SpatialValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not dry_run:
        log_audit_event(
            db,
            action="data_imported",
            entity_type="import_job",
            entity_id=result["job_uid"],
            user=user,
            details={
                "filename": result["filename"],
                "crs": result["declared_crs"],
                "imported": result["imported_rows"],
                "rejected": result["rejected_rows"],
            },
        )
        db.commit()
    return result


@router.get("/history")
def import_history(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("sources:read")),
) -> list[dict[str, Any]]:
    jobs = db.query(ImportJob).order_by(ImportJob.created_at.desc()).limit(30).all()
    return [
        {
            "id": j.id,
            "job_uid": j.job_uid,
            "filename": j.filename,
            "file_format": j.file_format,
            "declared_crs": j.declared_crs,
            "total_rows": j.total_rows,
            "imported_rows": j.imported_rows,
            "rejected_rows": j.rejected_rows,
            "error_summary": j.error_summary,
            "created_at": j.created_at.isoformat(),
        }
        for j in jobs
    ]
