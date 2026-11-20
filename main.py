"""Application entry point for the SkyRecord Weather FastAPI service."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.router import api_router
from api.routes import pages
from config.settings import settings
from core.database import engine
from core.logging import configure_logging
from handler.exception_handler import register_exception_handlers
from model import Base

configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Configure application startup and shutdown behaviour.

    Args:
        app: FastAPI application that owns this lifespan context.

    Yields:
        None: Control back to FastAPI while the application is running.
    """
    if settings.auto_create_tables:
        Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    summary="Search any location, persist weather records, update them and export them.",
    description=(
        "A persistence-first weather API built for the Product Manager Accelerator "
        "backend engineering assessment. Resolves cities, postcodes, landmarks and "
        "GPS coordinates, stores daily temperatures in SQLAlchemy, and exports records "
        "as JSON, CSV, XML, Markdown or PDF."
    ),
    lifespan=lifespan,
    contact={"name": settings.owner_name, "url": settings.owner_linkedin},
    license_info={"name": "MIT"},
)

register_exception_handlers(app)
app.include_router(pages.router)
app.include_router(api_router, prefix="/api")
