"""Audit logging service for traceability and compliance."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models.domain import AuditEvent, User


def log_audit_event(
    db: Session,
    *,
    action: str,
    entity_type: str,
    entity_id: str,
    user: User | None = None,
    details: dict[str, Any] | None = None,
    ip_address: str | None = None,
) -> AuditEvent:
    event = AuditEvent(
        user_id=user.id if user else None,
        user_email=user.email if user else "system",
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        details=details or {},
        ip_address=ip_address,
    )
    db.add(event)
    db.flush()
    return event
