"""Notifications endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.database.session import get_db
from app.models.domain import Notification, User
from app.schemas.domain import MessageResponse, NotificationOut

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=list[NotificationOut])
def list_notifications(
    unread_only: bool = False,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("notifications:read")),
) -> list[NotificationOut]:
    q = db.query(Notification).filter(
        or_(Notification.user_id.is_(None), Notification.user_id == user.id)
    )
    if unread_only:
        q = q.filter(Notification.is_read.is_(False))
    return [
        NotificationOut.model_validate(n)
        for n in q.order_by(Notification.created_at.desc()).limit(100).all()
    ]


@router.patch("/{notif_id}/read", response_model=NotificationOut)
def mark_read(
    notif_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("notifications:read")),
) -> NotificationOut:
    n = db.query(Notification).filter(Notification.id == notif_id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.is_read = True
    db.commit()
    db.refresh(n)
    return NotificationOut.model_validate(n)


@router.post("/mark-all-read", response_model=MessageResponse)
def mark_all_read(
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("notifications:read")),
) -> MessageResponse:
    db.query(Notification).filter(
        or_(Notification.user_id.is_(None), Notification.user_id == user.id),
        Notification.is_read.is_(False),
    ).update({"is_read": True}, synchronize_session=False)
    db.commit()
    return MessageResponse(message="All notifications marked as read.")
