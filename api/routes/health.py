"""Healthcheck endpoint."""

from __future__ import annotations

from fastapi import APIRouter

from config.settings import settings
from util.dates import utcnow

router = APIRouter(tags=["health"])


@router.get("/health")
def healthcheck() -> dict[str, str]:
    """Return application status and version information.

    Returns:
        A small status payload used by the UI and container health checks.
    """
    return {
        "status": "ok",
        "application": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
        "time_utc": utcnow().isoformat(timespec="seconds") + "Z",
    }
