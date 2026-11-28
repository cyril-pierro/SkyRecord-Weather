"""Environment-driven application settings."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and `.env`.

    Attributes:
        app_name: Display name used by the API and UI.
        app_env: Deployment environment identifier.
        database_url: SQLAlchemy connection URL.
        auto_create_tables: Whether startup may create missing tables.
        max_range_days: Maximum number of days accepted in one record.
        max_forecast_days: Forecast horizon exposed by the upstream provider.
        min_archive_date: Earliest date available from the archive provider.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "SkyRecord Weather"
    app_env: Literal["local", "docker", "test", "prod"] = "local"
    app_version: str = "1.0.0"
    owner_name: str = "Per Peter Badasu"
    owner_linkedin: str = "https://www.linkedin.com/in/cyrildavif/"
    pm_accelerator_url: str = "https://www.linkedin.com/company/product-manager-accelerator/"

    database_url: str = "sqlite:///./weather.db"
    auto_create_tables: bool = True

    max_range_days: int = 366
    max_forecast_days: int = 16
    min_archive_date: str = "1940-01-01"

    request_timeout_seconds: float = 12.0
    http_retries: int = 2

    open_meteo_geocoding_url: str = "https://geocoding-api.open-meteo.com/v1/search"
    open_meteo_forecast_url: str = "https://api.open-meteo.com/v1/forecast"
    open_meteo_archive_url: str = "https://archive-api.open-meteo.com/v1/archive"
    open_meteo_air_quality_url: str = "https://air-quality-api.open-meteo.com/v1/air-quality"
    nominatim_url: str = "https://nominatim.openstreetmap.org/search"
    nominatim_reverse_url: str = "https://nominatim.openstreetmap.org/reverse"
    nominatim_user_agent: str = "SkyRecordWeather/1.0 (PM Accelerator assessment)"
    youtube_api_key: str | None = None
    youtube_api_url: str = "https://www.googleapis.com/youtube/v3/search"
    map_embed_url: str = "https://www.openstreetmap.org/export/embed.html"

    log_level: str = "INFO"

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        """Normalize PostgreSQL URLs to the psycopg SQLAlchemy driver.

        Args:
            value: Raw database URL from the environment.

        Returns:
            A URL compatible with SQLAlchemy and psycopg.
        """
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+psycopg://", 1)
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value

    @field_validator("youtube_api_key", "owner_linkedin", mode="before")
    @classmethod
    def empty_string_to_none(cls, value: object) -> object:
        """Convert blank optional strings to `None`.

        Args:
            value: Raw setting value.

        Returns:
            The original value, or `None` when the value is blank.
        """
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("log_level")
    @classmethod
    def normalize_log_level(cls, value: str) -> str:
        """Normalize the configured log level to uppercase.

        Args:
            value: Raw log level.

        Returns:
            The uppercase log level.
        """
        return value.upper()


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings instance."""
    return Settings()


settings = get_settings()
