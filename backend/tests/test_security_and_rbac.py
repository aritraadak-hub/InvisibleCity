"""Tests for bcrypt password hashing, JWT tokens, and RBAC permission boundaries."""

from fastapi.testclient import TestClient

from app.core.security import (
    create_access_token,
    decode_access_token,
    has_permission,
    hash_password,
    verify_password,
)
from app.main import app


def test_password_hash_and_verify():
    hashed = hash_password("SecureTest!Pass99")
    assert hashed != "SecureTest!Pass99"
    assert verify_password("SecureTest!Pass99", hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_jwt_round_trip():
    token = create_access_token("engineer@test.demo", "Engineer", {"uid": 7})
    payload = decode_access_token(token)
    assert payload["sub"] == "engineer@test.demo"
    assert payload["role"] == "Engineer"
    assert payload["uid"] == 7


def test_rbac_role_permissions():
    assert has_permission("Administrator", "admin:manage") is True
    assert has_permission("Administrator", "assets:delete") is True

    assert has_permission("Engineer", "excavation:create") is True
    assert has_permission("Engineer", "assets:delete") is False
    assert has_permission("Engineer", "admin:manage") is False

    assert has_permission("Data Analyst", "quality:resolve") is True
    assert has_permission("Data Analyst", "excavation:create") is False

    assert has_permission("Viewer", "dashboard:read") is True
    assert has_permission("Viewer", "assets:write") is False
    assert has_permission("Viewer", "reports:generate") is False


def test_protected_endpoint_rejects_unauthenticated_request():
    client = TestClient(app)
    r = client.get("/api/v1/assets")
    assert r.status_code == 401
