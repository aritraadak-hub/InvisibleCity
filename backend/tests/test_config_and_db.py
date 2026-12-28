"""Tests for Render DATABASE_URL normalization, TLS enforcement, redaction, and health endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.core.exceptions import DatabaseConfigurationError
from app.database.session import (
    is_external_postgres_host,
    normalize_database_url,
    redact_database_url,
)
from app.main import app


def test_missing_database_url_raises_clear_error():
    with pytest.raises(DatabaseConfigurationError, match="DATABASE_URL is not configured"):
        normalize_database_url(None)
    with pytest.raises(DatabaseConfigurationError):
        normalize_database_url("   ")


def test_sqlite_is_rejected():
    with pytest.raises(DatabaseConfigurationError, match="SQLite is not permitted"):
        normalize_database_url("sqlite:///./local.db")


def test_external_render_url_enforces_tls():
    raw = "postgres://user123:supersecret@dpg-abc123.oregon-postgres.render.com/invisibledb"
    normalized = normalize_database_url(raw)
    assert normalized.startswith("postgresql+psycopg") or normalized.startswith("postgresql+psycopg2")
    assert "sslmode=require" in normalized
    assert "supersecret" in normalized  # internal connection string retains auth


def test_internal_render_host_detection():
    assert is_external_postgres_host("dpg-xyz999-a") is False
    assert is_external_postgres_host("dpg-xyz999-a.oregon-postgres.render.com") is True
    assert is_external_postgres_host("localhost") is False


def test_redact_database_url_hides_password():
    raw = "postgresql://admin_user:MyTopSecret!99@dpg-123.singapore-postgres.render.com:5432/icdb"
    redacted = redact_database_url(raw)
    assert "MyTopSecret!99" not in redacted
    assert "admin_user" not in redacted
    assert "dpg-123.singapore-postgres.render.com" in redacted


def test_health_endpoints_never_expose_credentials():
    client = TestClient(app)
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    db_r = client.get("/api/v1/health/db")
    assert db_r.status_code == 200
    body = db_r.json()
    assert "status" in body
    assert "password" not in str(body).lower()
    assert "postgres://" not in str(body).lower()
