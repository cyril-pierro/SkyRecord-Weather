"""Aggregate API router for health, location, and weather endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from api.routes import health, locations, weather

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(locations.router, prefix="/locations")
api_router.include_router(weather.router, prefix="/weather")
