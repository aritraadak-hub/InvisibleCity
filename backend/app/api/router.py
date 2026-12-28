"""Primary API v1 router aggregating all domain routes."""

from fastapi import APIRouter

from app.api.routes import (
    admin,
    assets,
    assistant,
    audit,
    auth,
    dashboard,
    excavation,
    health,
    imports,
    map,
    notifications,
    priorities,
    quality,
    reports,
    sources,
    uncertainty,
)

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)
api_router.include_router(assets.router)
api_router.include_router(map.router)
api_router.include_router(quality.router)
api_router.include_router(uncertainty.router)
api_router.include_router(excavation.router)
api_router.include_router(priorities.router)
api_router.include_router(imports.router)
api_router.include_router(reports.router)
api_router.include_router(sources.router)
api_router.include_router(notifications.router)
api_router.include_router(audit.router)
api_router.include_router(admin.router)
api_router.include_router(assistant.router)
