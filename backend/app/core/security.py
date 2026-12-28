"""Password hashing, JWT tokens, and RBAC permission helpers."""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt

from app.core.config import settings

ROLE_PERMISSIONS: dict[str, set[str]] = {
    "Administrator": {
        "dashboard:read",
        "assets:read",
        "assets:write",
        "assets:delete",
        "quality:read",
        "quality:scan",
        "quality:resolve",
        "excavation:read",
        "excavation:create",
        "priorities:read",
        "priorities:write",
        "priorities:configure",
        "imports:execute",
        "reports:read",
        "reports:generate",
        "sources:read",
        "sources:write",
        "notifications:read",
        "notifications:write",
        "audit:read",
        "admin:manage",
        "assistant:use",
    },
    "Engineer": {
        "dashboard:read",
        "assets:read",
        "assets:write",
        "quality:read",
        "quality:scan",
        "quality:resolve",
        "excavation:read",
        "excavation:create",
        "priorities:read",
        "priorities:write",
        "imports:execute",
        "reports:read",
        "reports:generate",
        "sources:read",
        "sources:write",
        "notifications:read",
        "assistant:use",
    },
    "Data Analyst": {
        "dashboard:read",
        "assets:read",
        "assets:write",
        "quality:read",
        "quality:scan",
        "quality:resolve",
        "excavation:read",
        "priorities:read",
        "imports:execute",
        "reports:read",
        "reports:generate",
        "sources:read",
        "sources:write",
        "notifications:read",
        "assistant:use",
    },
    "Viewer": {
        "dashboard:read",
        "assets:read",
        "quality:read",
        "excavation:read",
        "priorities:read",
        "reports:read",
        "sources:read",
        "notifications:read",
        "assistant:use",
    },
}

# Ephemeral fallback key only for non-production runtime if SECRET_KEY is unset.
# Production always requires SECRET_KEY from environment.
_DEV_EPHEMERAL_SECRET: str = secrets.token_urlsafe(48)


def get_jwt_secret() -> str:
    if settings.SECRET_KEY:
        return settings.SECRET_KEY
    if settings.is_production:
        raise RuntimeError(
            "SECRET_KEY environment variable is required when ENVIRONMENT=production."
        )
    return _DEV_EPHEMERAL_SECRET


def hash_password(plain_password: str) -> str:
    password_bytes = plain_password.encode("utf-8")
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except (ValueError, TypeError):
        return False


def create_access_token(subject: str, role: str, extra_claims: dict[str, Any] | None = None) -> str:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, get_jwt_secret(), algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    return jwt.decode(
        token,
        get_jwt_secret(),
        algorithms=[settings.JWT_ALGORITHM],
    )


def has_permission(role_name: str, permission: str) -> bool:
    return permission in ROLE_PERMISSIONS.get(role_name, set())
