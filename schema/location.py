"""Location search schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class LocationCandidate(BaseModel):
    """A geocoded location candidate."""

    name: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    country: str | None = None
    admin1: str | None = None
    timezone: str | None = None
    elevation: float | None = None
    source: Literal["open-meteo", "nominatim", "coordinates"] = "open-meteo"
    display_name: str


class LocationSearchResponse(BaseModel):
    """Location search results for a user query."""

    query: str
    results: list[LocationCandidate]
