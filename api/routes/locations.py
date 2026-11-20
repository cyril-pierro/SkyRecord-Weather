"""Location search endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from api.deps import get_location_handler
from handler.location_handler import LocationHandler
from schema.location import LocationSearchResponse

router = APIRouter(tags=["locations"])


@router.get("/search", response_model=LocationSearchResponse)
async def search_locations(
    q: str = Query(min_length=2, max_length=255, description="City, postcode, landmark or lat,lon"),
    limit: int = Query(default=5, ge=1, le=10),
    handler: LocationHandler = Depends(get_location_handler),
) -> LocationSearchResponse:
    """Search for locations by city, postcode, landmark, or coordinates.

    Args:
        q: Free-text location query.
        limit: Maximum number of suggestions to return.
        handler: Location resolution handler.

    Returns:
        The original query and its location candidates.
    """
    results = await handler.search(q, limit=limit)
    return LocationSearchResponse(query=q, results=results)
