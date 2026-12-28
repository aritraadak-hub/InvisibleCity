"""FastAPI application entry point for InvisibleCity."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import settings
from app.core.exceptions import DatabaseConfigurationError, SpatialValidationError
from app.database.session import get_database_connection_info

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
logger = logging.getLogger("invisiblecity")


@asynccontextmanager
async def lifespan(_: FastAPI):
    info = get_database_connection_info()
    logger.info(
        "InvisibleCity API starting (env=%s, db_configured=%s, mode=%s, tls=%s)",
        settings.ENVIRONMENT,
        info["configured"],
        info["connection_mode"],
        info["tls_required"],
    )
    yield
    logger.info("InvisibleCity API shutting down")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Geospatial intelligence API for underground urban infrastructure, "
        "utility data quality, uncertainty visualization, and record-based "
        "excavation screening. Powered by PostgreSQL + PostGIS."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition", "X-Report-UID"],
)


@app.exception_handler(DatabaseConfigurationError)
async def db_config_error_handler(_: Request, exc: DatabaseConfigurationError) -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content={
            "detail": str(exc),
            "error_type": "database_configuration_error",
        },
    )


@app.exception_handler(SpatialValidationError)
async def spatial_error_handler(_: Request, exc: SpatialValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={
            "detail": str(exc),
            "error_type": "spatial_validation_error",
        },
    )


app.include_router(api_router)


@app.get("/", tags=["Root"])
def root() -> dict[str, str]:
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/api/v1/health",
        "db_health": "/api/v1/health/db",
    }
