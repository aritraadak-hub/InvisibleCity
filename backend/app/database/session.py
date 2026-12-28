"""Centralized Render PostgreSQL + PostGIS database connection module.

Security guarantees:
- Reads DATABASE_URL solely from environment variables.
- Never falls back to SQLite or a fake database.
- Never logs passwords or complete connection strings.
- Normalizes Render postgres:// URLs for SQLAlchemy + psycopg driver.
- Requires TLS (sslmode=require) for external database connections.
"""

from __future__ import annotations

import logging
from typing import Any, Generator
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.core.exceptions import DatabaseConfigurationError

logger = logging.getLogger(__name__)

_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def _detect_pg_driver() -> str:
    """Return installed SQLAlchemy PostgreSQL driver name."""
    try:
        import psycopg  # noqa: F401

        return "postgresql+psycopg"
    except ImportError:
        try:
            import psycopg2  # noqa: F401

            return "postgresql+psycopg2"
        except ImportError:
            return "postgresql+psycopg"


def is_external_postgres_host(hostname: str | None) -> bool:
    """Determine whether a hostname refers to an external (public) PostgreSQL host."""
    if not hostname:
        return True
    host = hostname.lower()
    if host in {"localhost", "127.0.0.1", "::1"}:
        return False
    # Render internal database hostnames look like dpg-xxxxx-a (no dots)
    if "." not in host and host.startswith("dpg-"):
        return False
    # External Render hosts contain render.com (or any FQDN outside private internal naming)
    return True


def normalize_database_url(raw_url: str | None, require_tls_for_external: bool = True) -> str:
    """Validate and normalize a PostgreSQL DATABASE_URL for SQLAlchemy + TLS.

    Raises DatabaseConfigurationError when missing or non-PostgreSQL.
    """
    if not raw_url or not raw_url.strip():
        raise DatabaseConfigurationError(
            "DATABASE_URL is not configured. Copy backend/.env.example to backend/.env "
            "and set your Render PostgreSQL External Database URL for local development "
            "(or Internal Database URL when deployed on Render in the same region)."
        )

    cleaned = raw_url.strip()
    parsed = urlsplit(cleaned)
    scheme = parsed.scheme.lower()

    if scheme in {"sqlite", "sqlite+pysqlite"}:
        raise DatabaseConfigurationError(
            "SQLite is not permitted for InvisibleCity. Configure a PostgreSQL/PostGIS "
            "DATABASE_URL (hosted on Render)."
        )

    if scheme not in {
        "postgres",
        "postgresql",
        "postgresql+psycopg",
        "postgresql+psycopg2",
    }:
        raise DatabaseConfigurationError(
            f"Unsupported database scheme '{scheme}'. Expected a PostgreSQL URL."
        )

    target_scheme = _detect_pg_driver() if scheme in {"postgres", "postgresql"} else scheme

    query_params = dict(parse_qsl(parsed.query, keep_blank_values=True))
    if require_tls_for_external and is_external_postgres_host(parsed.hostname):
        if "sslmode" not in {k.lower() for k in query_params}:
            query_params["sslmode"] = "require"

    normalized = urlunsplit(
        (
            target_scheme,
            parsed.netloc,
            parsed.path,
            urlencode(query_params),
            parsed.fragment,
        )
    )
    return normalized


def redact_database_url(raw_url: str | None) -> str:
    """Return a safe, credential-free representation of a database URL for logs."""
    if not raw_url:
        return "<unconfigured>"
    try:
        parsed = urlsplit(raw_url.strip())
        host = parsed.hostname or "<unknown-host>"
        port = f":{parsed.port}" if parsed.port else ""
        db = parsed.path or ""
        return f"{parsed.scheme}://***:***@{host}{port}{db}"
    except Exception:
        return "<invalid-url>"


def get_database_connection_info() -> dict[str, Any]:
    """Return non-sensitive diagnostic info about the configured connection."""
    raw = settings.DATABASE_URL
    if not raw:
        return {
            "configured": False,
            "connection_mode": "unconfigured",
            "host_type": None,
            "tls_required": False,
        }
    parsed = urlsplit(raw.strip())
    external = is_external_postgres_host(parsed.hostname)
    query_lower = {k.lower(): v for k, v in parse_qsl(parsed.query)}
    sslmode = query_lower.get("sslmode") or ("require" if external else "prefer")
    return {
        "configured": True,
        "connection_mode": "external" if external else "internal",
        "host_type": "render_external"
        if (parsed.hostname and "render.com" in parsed.hostname.lower())
        else ("render_internal" if not external else "postgres_external"),
        "tls_required": sslmode.lower() in {"require", "verify-ca", "verify-full"},
        "sslmode": sslmode,
    }


def get_engine() -> Engine:
    """Create or return the singleton SQLAlchemy Engine with pooling & health checks."""
    global _engine
    if _engine is None:
        normalized_url = normalize_database_url(settings.DATABASE_URL)
        info = get_database_connection_info()
        logger.info(
            "Initializing PostgreSQL engine (mode=%s, tls_required=%s)",
            info["connection_mode"],
            info["tls_required"],
        )
        _engine = create_engine(
            normalized_url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
            pool_recycle=300,
            pool_timeout=30,
            future=True,
        )
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            bind=get_engine(),
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
            future=True,
        )
    return _SessionLocal


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session."""
    SessionFactory = get_session_factory()
    db = SessionFactory()
    try:
        yield db
    finally:
        db.close()


def check_database_health() -> dict[str, Any]:
    """Check PostgreSQL connectivity and PostGIS availability without exposing credentials."""
    info = get_database_connection_info()
    if not info["configured"]:
        return {
            "status": "unconfigured",
            "database_connected": False,
            "postgis_available": False,
            "postgis_version": None,
            "postgres_version": None,
            "connection_mode": "unconfigured",
            "tls_required": False,
            "message": (
                "DATABASE_URL is not configured. Add your Render PostgreSQL URL to "
                "backend/.env (External URL locally, Internal URL on Render)."
            ),
        }

    try:
        engine = get_engine()
        with engine.connect() as conn:
            pg_version_raw = conn.execute(text("SELECT version();")).scalar()
            pg_version = (
                str(pg_version_raw).split(",")[0] if pg_version_raw else "PostgreSQL"
            )
            try:
                postgis_version = conn.execute(
                    text("SELECT PostGIS_Version();")
                ).scalar()
                postgis_available = bool(postgis_version)
            except Exception:
                postgis_version = None
                postgis_available = False

        return {
            "status": "healthy" if postgis_available else "degraded",
            "database_connected": True,
            "postgis_available": postgis_available,
            "postgis_version": str(postgis_version) if postgis_version else None,
            "postgres_version": pg_version,
            "connection_mode": info["connection_mode"],
            "tls_required": info["tls_required"],
            "message": (
                "Connected to PostgreSQL with PostGIS enabled."
                if postgis_available
                else "Connected to PostgreSQL, but PostGIS extension is not enabled. Run Alembic migrations."
            ),
        }
    except DatabaseConfigurationError as exc:
        return {
            "status": "error",
            "database_connected": False,
            "postgis_available": False,
            "postgis_version": None,
            "postgres_version": None,
            "connection_mode": info["connection_mode"],
            "tls_required": info["tls_required"],
            "message": str(exc),
        }
    except Exception as exc:
        logger.warning("Database health check failed: %s", type(exc).__name__)
        return {
            "status": "unreachable",
            "database_connected": False,
            "postgis_available": False,
            "postgis_version": None,
            "postgres_version": None,
            "connection_mode": info["connection_mode"],
            "tls_required": info["tls_required"],
            "message": (
                f"Unable to connect to PostgreSQL ({type(exc).__name__}). "
                "Verify DATABASE_URL, Render database status, and TLS settings."
            ),
        }
