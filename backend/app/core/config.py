from __future__ import annotations

from typing import List
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized environment-driven configuration for InvisibleCity."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_NAME: str = "InvisibleCity API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"

    # PostgreSQL / PostGIS URL provided by Render (never hardcoded, never logged)
    DATABASE_URL: str | None = None

    # Authentication
    SECRET_KEY: str | None = None
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Optional external AI assistant config (defaults to rule-based engine)
    OPTIONAL_AI_API_KEY: str | None = None
    OPTIONAL_AI_MODEL: str | None = None

    # Default spatial reference systems
    STORAGE_SRID: int = 4326
    METRIC_SRID: int = 32643  # WGS 84 / UTM Zone 43N (metric CRS for fictional Indian city)

    # Safety disclaimer required across all assessments and reports
    SAFETY_WARNING: str = (
        "No conflicts found in available records does not confirm that underground "
        "utilities are absent. Professional utility locating, owner notification, "
        "permits and approved excavation procedures remain necessary."
    )

    @field_validator("DATABASE_URL", "SECRET_KEY", "OPTIONAL_AI_API_KEY", mode="before")
    @classmethod
    def empty_str_to_none(cls, value: str | None) -> str | None:
        if isinstance(value, str) and not value.strip():
            return None
        return value.strip() if isinstance(value, str) else value

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"


def get_settings() -> Settings:
    return Settings()


settings = get_settings()
