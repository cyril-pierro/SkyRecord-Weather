"""Weather CRUD, refresh, export, and media endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from api.deps import (
    get_export_controller,
    get_media_handler,
    get_weather_controller,
)
from constant.export import ExportFormat
from constant.messages import REFRESH_COMPLETE
from controller.export_controller import ExportController
from controller.weather_controller import WeatherController
from core.database import get_db
from handler.media_handler import MediaHandler
from schema.weather import (
    MediaLinks,
    RefreshResponse,
    WeatherCreate,
    WeatherListResponse,
    WeatherRecordRead,
    WeatherRecordSummary,
    WeatherUpdate,
)

router = APIRouter(tags=["weather"])


@router.post(
    "",
    response_model=WeatherRecordRead,
    status_code=status.HTTP_201_CREATED,
    summary="Resolve a location, fetch its weather and persist the record",
)
async def create_weather_record(
    payload: WeatherCreate,
    db: Session = Depends(get_db),
    controller: WeatherController = Depends(get_weather_controller),
) -> WeatherRecordRead:
    """Create a weather record for a resolved location.

    Args:
        payload: Location, date range, and optional notes.
        db: Request-scoped database session.
        controller: Weather use-case controller.

    Returns:
        The persisted record with its daily rows.
    """
    record = await controller.create(db, payload)
    return WeatherRecordRead.model_validate(record)


@router.get("", response_model=WeatherListResponse, summary="List stored weather records")
def list_weather_records(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    search: str | None = Query(default=None, max_length=255),
    db: Session = Depends(get_db),
    controller: WeatherController = Depends(get_weather_controller),
) -> WeatherListResponse:
    """Return a paginated list of stored weather records.

    Args:
        limit: Maximum number of records to return.
        offset: Number of records to skip.
        search: Optional location text filter.
        db: Request-scoped database session.
        controller: Weather use-case controller.

    Returns:
        A page of record summaries and the total match count.
    """
    records, total = controller.list(db, limit=limit, offset=offset, search=search)
    return WeatherListResponse(
        items=[WeatherRecordSummary.model_validate(record) for record in records],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{record_id}", response_model=WeatherRecordRead, summary="Read one weather record")
def get_weather_record(
    record_id: int,
    db: Session = Depends(get_db),
    controller: WeatherController = Depends(get_weather_controller),
) -> WeatherRecordRead:
    """Return one stored weather record.

    Args:
        record_id: Primary key of the record.
        db: Request-scoped database session.
        controller: Weather use-case controller.

    Returns:
        The stored record with its daily rows.
    """
    return WeatherRecordRead.model_validate(controller.get(db, record_id))


@router.put("/{record_id}", response_model=WeatherRecordRead, summary="Update a weather record")
@router.patch("/{record_id}", response_model=WeatherRecordRead, summary="Partially update a weather record")
async def update_weather_record(
    record_id: int,
    payload: WeatherUpdate,
    db: Session = Depends(get_db),
    controller: WeatherController = Depends(get_weather_controller),
) -> WeatherRecordRead:
    """Update or partially update a stored weather record.

    Args:
        record_id: Primary key of the record.
        payload: Fields to update.
        db: Request-scoped database session.
        controller: Weather use-case controller.

    Returns:
        The updated record.
    """
    record = await controller.update(db, record_id, payload)
    return WeatherRecordRead.model_validate(record)


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a weather record")
def delete_weather_record(
    record_id: int,
    db: Session = Depends(get_db),
    controller: WeatherController = Depends(get_weather_controller),
) -> Response:
    """Delete a stored weather record.

    Args:
        record_id: Primary key of the record.
        db: Request-scoped database session.
        controller: Weather use-case controller.

    Returns:
        An empty 204 response.
    """
    controller.delete(db, record_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{record_id}/refresh", response_model=RefreshResponse, summary="Refresh current conditions")
async def refresh_weather_record(
    record_id: int,
    db: Session = Depends(get_db),
    controller: WeatherController = Depends(get_weather_controller),
) -> RefreshResponse:
    """Refresh current conditions for a stored record.

    Args:
        record_id: Primary key of the record.
        db: Request-scoped database session.
        controller: Weather use-case controller.

    Returns:
        A refresh confirmation payload.
    """
    record = await controller.refresh(db, record_id)
    return RefreshResponse(
        record_id=record.id,
        status="refreshed",
        message=REFRESH_COMPLETE,
    )


@router.get("/{record_id}/export", summary="Export a record as JSON, CSV, XML, Markdown or PDF")
async def export_weather_record(
    record_id: int,
    export_format: ExportFormat = Query(default=ExportFormat.json, alias="format"),
    db: Session = Depends(get_db),
    controller: WeatherController = Depends(get_weather_controller),
    exporter: ExportController = Depends(get_export_controller),
) -> Response:
    """Download a stored record in the requested format.

    Args:
        record_id: Primary key of the record.
        export_format: Desired export format.
        db: Request-scoped database session.
        controller: Weather use-case controller.
        exporter: Export controller.

    Returns:
        A downloadable response with the serialized record.
    """
    record = controller.get(db, record_id)
    result = await run_in_threadpool(exporter.export, record, export_format)
    return Response(
        content=result.content,
        media_type=result.media_type,
        headers={"Content-Disposition": f'attachment; filename="{result.filename}"'},
    )


@router.get("/{record_id}/media", response_model=MediaLinks, summary="Map and video links for a location")
async def get_weather_media(
    record_id: int,
    db: Session = Depends(get_db),
    controller: WeatherController = Depends(get_weather_controller),
    media: MediaHandler = Depends(get_media_handler),
) -> MediaLinks:
    """Return map and video links for a stored record.

    Args:
        record_id: Primary key of the record.
        db: Request-scoped database session.
        controller: Weather use-case controller.
        media: Media handler.

    Returns:
        Map links and optional YouTube videos for the record's location.
    """
    record = controller.get(db, record_id)
    return await media.build(record)
