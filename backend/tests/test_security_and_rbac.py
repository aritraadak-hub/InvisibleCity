"""Tests for bcrypt password hashing, JWT tokens, and two-role (ADMIN / USER) RBAC."""

from fastapi.testclient import TestClient

from app.core.security import (
    ROLE_PERMISSIONS,
    create_access_token,
    decode_access_token,
    has_permission,
    hash_password,
    verify_password,
)
from app.main import app


def test_exactly_two_roles_configured():
    assert set(ROLE_PERMISSIONS.keys()) == {"ADMIN", "USER"}


def test_password_hash_and_verify():
    hashed = hash_password("SecureTest!Pass99")
    assert hashed != "SecureTest!Pass99"
    assert verify_password("SecureTest!Pass99", hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_jwt_round_trip():
    token = create_access_token("user@test.demo", "USER", {"uid": 7}, expires_minutes=120)
    payload = decode_access_token(token)
    assert payload["sub"] == "user@test.demo"
    assert payload["role"] == "USER"
    assert payload["uid"] == 7


def test_rbac_admin_and_user_permissions():
    assert has_permission("ADMIN", "admin:manage") is True
    assert has_permission("ADMIN", "assets:delete") is True
    assert has_permission("ADMIN", "imports:execute") is True
    assert has_permission("ADMIN", "audit:read") is True

    assert has_permission("USER", "dashboard:read") is True
    assert has_permission("USER", "assets:read") is True
    assert has_permission("USER", "excavation:create") is True
    assert has_permission("USER", "reports:generate") is True
    assert has_permission("USER", "assets:write") is False
    assert has_permission("USER", "assets:delete") is False
    assert has_permission("USER", "imports:execute") is False
    assert has_permission("USER", "admin:manage") is False
    assert has_permission("USER", "audit:read") is False
    assert has_permission("USER", "quality:resolve") is False


def test_protected_endpoint_rejects_unauthenticated_request():
    client = TestClient(app)
    r = client.get("/api/v1/assets")
    assert r.status_code == 401
