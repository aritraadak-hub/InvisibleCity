"""Administration & RBAC user management endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import require_permission, serialize_user
from app.core.security import hash_password
from app.database.session import get_db
from app.models.domain import Role, User
from app.schemas.domain import AdminCreateUser, RoleOut, UserOut, UserRoleUpdate
from app.services.audit_service import log_audit_event

router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get("/roles", response_model=list[RoleOut])
def list_roles(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("admin:manage")),
) -> list[RoleOut]:
    return [RoleOut.model_validate(r) for r in db.query(Role).order_by(Role.id).all()]


@router.get("/users", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("admin:manage")),
) -> list[UserOut]:
    users = db.query(User).order_by(User.id).all()
    return [UserOut(**serialize_user(u)) for u in users]


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: AdminCreateUser,
    db: Session = Depends(get_db),
    admin: User = Depends(require_permission("admin:manage")),
) -> UserOut:
    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email already registered.")
    role = db.query(Role).filter(Role.name == payload.role_name).first()
    if not role:
        raise HTTPException(status_code=400, detail="Invalid role.")
    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role_id=role.id,
        organization=payload.organization,
        is_active=True,
    )
    db.add(user)
    db.flush()
    log_audit_event(
        db,
        action="user_created",
        entity_type="user",
        entity_id=email,
        user=admin,
        details={"role": role.name},
    )
    db.commit()
    db.refresh(user)
    return UserOut(**serialize_user(user))


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user_role(
    user_id: int,
    payload: UserRoleUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_permission("admin:manage")),
) -> UserOut:
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    role = db.query(Role).filter(Role.name == payload.role_name).first()
    if not role:
        raise HTTPException(status_code=400, detail="Invalid role.")
    target.role_id = role.id
    if payload.is_active is not None:
        target.is_active = payload.is_active
    log_audit_event(
        db,
        action="role_updated",
        entity_type="user",
        entity_id=target.email,
        user=admin,
        details={"role": role.name, "is_active": target.is_active},
    )
    db.commit()
    db.refresh(target)
    return UserOut(**serialize_user(target))
