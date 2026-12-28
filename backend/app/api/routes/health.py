"""Health and database connectivity diagnostic routes (no credentials exposed)."""

from datetime import datetime, timezone

from fastapi import APIRouter

from app.core.config import settings
from app.database.session import check_database_health
from app.schemas.domain import DatabaseHealthResponse, HealthResponse

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", response_model=HealthResponse)
def api_health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/db", response_model=DatabaseHealthResponse)
def database_health() -> DatabaseHealthResponse:
    result = check_database_health()
    return DatabaseHealthResponse(**result)
