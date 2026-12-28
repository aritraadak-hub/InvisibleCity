"""Audit logs endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.database.session import get_db
from app.models.domain import AuditEvent, User
from app.schemas.domain import AuditEventOut

router = APIRouter(prefix="/audit", tags=["Audit Logs"])


@router.get("", response_model=list[AuditEventOut])
def list_audit_events(
    action: str | None = None,
    search: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("audit:read")),
) -> list[AuditEventOut]:
    q = db.query(AuditEvent)
    if action and action != "all":
        q = q.filter(AuditEvent.action == action)
    if search and search.strip():
        term = f"%{search.strip()}%"
        q = q.filter(
            (AuditEvent.user_email.ilike(term))
            | (AuditEvent.entity_id.ilike(term))
            | (AuditEvent.entity_type.ilike(term))
        )
    return [
        AuditEventOut.model_validate(ev)
        for ev in q.order_by(AuditEvent.created_at.desc()).limit(limit).all()
    ]
