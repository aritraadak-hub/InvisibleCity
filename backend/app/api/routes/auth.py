"""Authentication endpoints: login, register, profile."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, serialize_user
from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.database.session import get_db
from app.models.domain import Role, User
from app.schemas.domain import LoginRequest, RegisterRequest, TokenResponse, UserOut
from app.services.audit_service import log_audit_event

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Contact an administrator.",
        )

    user.last_login_at = datetime.now(timezone.utc)
    log_audit_event(
        db,
        action="user_login",
        entity_type="user",
        entity_id=str(user.id),
        user=user,
        details={"email": user.email, "role": user.role.name},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()

    ttl = 60 * 24 * 7 if payload.remember_me else settings.ACCESS_TOKEN_EXPIRE_MINUTES
    token = create_access_token(
        subject=user.email,
        role=user.role.name,
        extra_claims={"uid": user.id, "name": user.full_name},
        expires_minutes=ttl,
    )
    return TokenResponse(
        access_token=token,
        expires_in_minutes=ttl,
        user=UserOut(**serialize_user(user)),
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )
    user_role = db.query(Role).filter(Role.name == "USER").first()
    if not user_role:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="System roles are not initialized. Run database migrations.",
        )

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role_id=user_role.id,
        organization=payload.organization.strip(),
        is_active=True,
    )
    db.add(user)
    db.flush()
    log_audit_event(
        db,
        action="user_registered",
        entity_type="user",
        entity_id=str(user.id),
        user=user,
        details={"email": user.email, "assigned_role": "USER"},
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(
        subject=user.email,
        role="USER",
        extra_claims={"uid": user.id, "name": user.full_name},
    )
    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        user=UserOut(**serialize_user(user)),
    )


@router.get("/me", response_model=UserOut)
def read_me(user: User = Depends(get_current_user)) -> UserOut:
    return UserOut(**serialize_user(user))
