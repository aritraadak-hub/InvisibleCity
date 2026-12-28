"""Data Quality Engine routes."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_permission
from app.database.session import get_db
from app.models.domain import DataQualityIssue, Notification, User, UtilityAsset
from app.schemas.domain import (
    DataQualityIssueOut,
    DataQualityIssueUpdate,
    QualityScanResponse,
)
from app.services.audit_service import log_audit_event
from app.services.quality_engine import run_quality_scan

router = APIRouter(prefix="/quality", tags=["Data Quality"])


def _serialize_issue(issue: DataQualityIssue) -> DataQualityIssueOut:
    return DataQualityIssueOut(
        id=issue.id,
        issue_uid=issue.issue_uid,
        asset_id=issue.asset_id,
        asset_uid_ref=issue.asset_uid_ref,
        asset_name=issue.asset.name if issue.asset else None,
        utility_type=issue.asset.utility_type.name if (issue.asset and issue.asset.utility_type) else None,
        issue_type=issue.issue_type,
        severity=issue.severity,
        explanation=issue.explanation,
        recommended_action=issue.recommended_action,
        resolution_status=issue.resolution_status,
        assigned_to_id=issue.assigned_to_id,
        assigned_to_email=issue.assigned_to.email if issue.assigned_to else None,
        resolved_by_email=issue.resolved_by.email if issue.resolved_by else None,
        resolution_notes=issue.resolution_notes,
        detected_at=issue.detected_at,
        resolved_at=issue.resolved_at,
    )


@router.get("/issues", response_model=list[DataQualityIssueOut])
def list_issues(
    severity: str | None = None,
    issue_type: str | None = None,
    status_filter: str | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("quality:read")),
) -> list[DataQualityIssueOut]:
    q = db.query(DataQualityIssue).options(
        joinedload(DataQualityIssue.asset).joinedload(UtilityAsset.utility_type),
        joinedload(DataQualityIssue.assigned_to),
        joinedload(DataQualityIssue.resolved_by),
    )
    if severity and severity != "all":
        q = q.filter(DataQualityIssue.severity == severity)
    if issue_type and issue_type != "all":
        q = q.filter(DataQualityIssue.issue_type == issue_type)
    if status_filter and status_filter != "all":
        q = q.filter(DataQualityIssue.resolution_status == status_filter)
    if search and search.strip():
        term = f"%{search.strip()}%"
        q = q.filter(
            (DataQualityIssue.issue_uid.ilike(term))
            | (DataQualityIssue.asset_uid_ref.ilike(term))
            | (DataQualityIssue.explanation.ilike(term))
        )
    issues = q.order_by(DataQualityIssue.detected_at.desc(), DataQualityIssue.id.desc()).all()
    return [_serialize_issue(i) for i in issues]


@router.post("/scan", response_model=QualityScanResponse)
def trigger_quality_scan(
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("quality:scan")),
) -> QualityScanResponse:
    result = run_quality_scan(db)
    log_audit_event(
        db,
        action="quality_scan",
        entity_type="data_quality",
        entity_id="full_scan",
        user=user,
        details=result,
    )
    if result["new_issues_created"] > 0:
        db.add(
            Notification(
                title="New Data Quality Issues Flagged",
                message=f"Quality scan detected {result['new_issues_created']} new issue(s).",
                category="quality",
                severity="warning",
                link_path="/data-quality",
            )
        )
    db.commit()
    return QualityScanResponse(**result)


@router.patch("/issues/{issue_id}", response_model=DataQualityIssueOut)
def update_issue(
    issue_id: int,
    payload: DataQualityIssueUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("quality:resolve")),
) -> DataQualityIssueOut:
    issue = db.query(DataQualityIssue).filter(DataQualityIssue.id == issue_id).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Data quality issue not found.")

    if payload.assigned_to_id is not None:
        assignee = db.query(User).filter(User.id == payload.assigned_to_id).first()
        if not assignee:
            raise HTTPException(status_code=400, detail="Assigned user not found.")
        issue.assigned_to_id = assignee.id

    if payload.resolution_notes is not None:
        issue.resolution_notes = payload.resolution_notes

    action = "issue_updated"
    if payload.resolution_status is not None:
        issue.resolution_status = payload.resolution_status
        if payload.resolution_status == "Resolved":
            issue.resolved_by_id = user.id
            issue.resolved_at = datetime.now(timezone.utc)
            action = "issue_resolved"

    log_audit_event(
        db,
        action=action,
        entity_type="data_quality_issue",
        entity_id=issue.issue_uid,
        user=user,
        details={
            "status": issue.resolution_status,
            "assigned_to_id": issue.assigned_to_id,
        },
    )
    db.commit()
    db.refresh(issue)
    return _serialize_issue(issue)
