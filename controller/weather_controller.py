"""CRUD and refresh orchestration for weather records."""

from __future__ import annotations

import logging

from sqlalchemy import func, or_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from constant.messages import RECORD_NOT_FOUND
from error.exceptions import AppError, RecordNotFoundError, UpstreamServiceError
from handler.location_handler import LocationHandler
from handler.weather_handler import WeatherHandler, apply_current_snapshot
from model.weather import WeatherDaily, WeatherRecord
from schema.weather import WeatherCreate, WeatherUpdate
from util.dates import utcnow, validate_date_range

logger = logging.getLogger(__name__)


class WeatherController:
    """Coordinate persistence with location and weather handlers."""

    def __init__(
        self,
        location_handler: LocationHandler | None = None,
        weather_handler: WeatherHandler | None = None,
    ) -> None:
        """Initialize the controller with optional injected handlers.

        Args:
            location_handler: Location resolver. A default instance is created when omitted.
            weather_handler: Weather provider. A default instance is created when omitted.
        """
        self.location_handler = location_handler or LocationHandler()
        self.weather_handler = weather_handler or WeatherHandler()

    async def create(self, db: Session, payload: WeatherCreate) -> WeatherRecord:
        """Resolve a location, fetch weather, and persist a new record.

        Args:
            db: Request-scoped database session.
            payload: Validated create request.

        Returns:
            The persisted record with its daily rows.

        Raises:
            AppError: If the record cannot be saved.
        """
        validate_date_range(payload.start_date, payload.end_date)
        candidate = await self.location_handler.resolve(payload.location)
        bundle = await self.weather_handler.get_bundle(
            candidate.latitude,
            candidate.longitude,
            payload.start_date,
            payload.end_date,
        )

        record = WeatherRecord(
            location_query=payload.location,
            resolved_name=candidate.name,
            country=candidate.country,
            admin1=candidate.admin1,
            latitude=candidate.latitude,
            longitude=candidate.longitude,
            elevation=bundle.elevation if bundle.elevation is not None else candidate.elevation,
            timezone=bundle.timezone or candidate.timezone,
            start_date=payload.start_date,
            end_date=payload.end_date,
            notes=payload.notes,
        )
        apply_current_snapshot(
            record,
            current=bundle.current,
            air_quality=bundle.air_quality,
            timezone=bundle.timezone or candidate.timezone,
            elevation=bundle.elevation if bundle.elevation is not None else candidate.elevation,
        )
        record.daily = [WeatherDaily(**row) for row in bundle.daily]

        try:
            db.add(record)
            db.commit()
        except SQLAlchemyError as exc:
            db.rollback()
            logger.exception("Could not create weather record")
            raise AppError(
                "Could not save the weather record.",
                status_code=500,
                code="database_error",
            ) from exc

        return self.get(db, record.id)

    def list(
        self,
        db: Session,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
    ) -> tuple[list[WeatherRecord], int]:
        """Return a page of records and the total match count.

        Args:
            db: Request-scoped database session.
            limit: Maximum number of records to return.
            offset: Number of records to skip.
            search: Optional location text filter.

        Returns:
            A tuple of records and the total number of matches.
        """
        statement = select(WeatherRecord)
        if search and search.strip():
            pattern = f"%{search.strip()}%"
            statement = statement.where(
                or_(
                    WeatherRecord.location_query.ilike(pattern),
                    WeatherRecord.resolved_name.ilike(pattern),
                    WeatherRecord.country.ilike(pattern),
                    WeatherRecord.admin1.ilike(pattern),
                )
            )

        total = db.scalar(select(func.count()).select_from(statement.order_by(None).subquery())) or 0
        records = list(
            db.scalars(
                statement.order_by(WeatherRecord.created_at.desc(), WeatherRecord.id.desc())
                .limit(limit)
                .offset(offset)
            ).all()
        )
        return records, total

    def get(self, db: Session, record_id: int) -> WeatherRecord:
        """Load one record with its daily rows.

        Args:
            db: Request-scoped database session.
            record_id: Primary key of the record.

        Returns:
            The stored record.

        Raises:
            RecordNotFoundError: If no record has the given id.
        """
        record = db.scalar(
            select(WeatherRecord)
            .options(selectinload(WeatherRecord.daily))
            .where(WeatherRecord.id == record_id)
        )
        if record is None:
            raise RecordNotFoundError(RECORD_NOT_FOUND, details={"record_id": record_id})
        return record

    async def update(self, db: Session, record_id: int, payload: WeatherUpdate) -> WeatherRecord:
        """Update location, dates, or notes and refresh weather when needed.

        Changing the location or date range triggers a fresh upstream fetch. A notes-only
        update avoids external calls.

        Args:
            db: Request-scoped database session.
            record_id: Primary key of the record.
            payload: Validated partial update.

        Returns:
            The updated record.

        Raises:
            AppError: If the record cannot be saved.
        """
        record = self.get(db, record_id)

        new_location_query = payload.location if payload.location is not None else record.location_query
        new_start_date = payload.start_date or record.start_date
        new_end_date = payload.end_date or record.end_date
        validate_date_range(new_start_date, new_end_date)

        location_changed = payload.location is not None and payload.location != record.location_query
        dates_changed = new_start_date != record.start_date or new_end_date != record.end_date
        notes_changed = "notes" in payload.model_fields_set

        candidate = None
        if location_changed:
            candidate = await self.location_handler.resolve(new_location_query)

        if location_changed or dates_changed:
            latitude = candidate.latitude if candidate else record.latitude
            longitude = candidate.longitude if candidate else record.longitude
            bundle = await self.weather_handler.get_bundle(
                latitude,
                longitude,
                new_start_date,
                new_end_date,
            )

            if candidate is not None:
                record.location_query = new_location_query
                record.resolved_name = candidate.name
                record.country = candidate.country
                record.admin1 = candidate.admin1
                record.latitude = candidate.latitude
                record.longitude = candidate.longitude
                record.elevation = bundle.elevation if bundle.elevation is not None else candidate.elevation

            record.start_date = new_start_date
            record.end_date = new_end_date
            record.daily.clear()
            # Flush the orphan deletion before inserting the refreshed rows so the
            # (record_id, date) unique constraint is not violated for overlapping dates.
            db.flush()
            record.daily.extend(WeatherDaily(**row) for row in bundle.daily)
            apply_current_snapshot(
                record,
                current=bundle.current,
                air_quality=bundle.air_quality,
                timezone=bundle.timezone or record.timezone,
                elevation=bundle.elevation if bundle.elevation is not None else record.elevation,
            )

        if notes_changed:
            record.notes = payload.notes

        if location_changed or dates_changed or notes_changed:
            try:
                db.commit()
            except SQLAlchemyError as exc:
                db.rollback()
                logger.exception("Could not update weather record %s", record_id)
                raise AppError(
                    "Could not update the weather record.",
                    status_code=500,
                    code="database_error",
                ) from exc

        return self.get(db, record_id)

    def delete(self, db: Session, record_id: int) -> None:
        """Delete a record and its daily rows.

        Args:
            db: Request-scoped database session.
            record_id: Primary key of the record.
        """
        record = self.get(db, record_id)
        try:
            db.delete(record)
            db.commit()
        except SQLAlchemyError as exc:
            db.rollback()
            logger.exception("Could not delete weather record %s", record_id)
            raise AppError(
                "Could not delete the weather record.",
                status_code=500,
                code="database_error",
            ) from exc

    async def refresh(self, db: Session, record_id: int) -> WeatherRecord:
        """Refresh current conditions and air quality for a stored record.

        Args:
            db: Request-scoped database session.
            record_id: Primary key of the record.

        Returns:
            The refreshed record.
        """
        record = self.get(db, record_id)
        current = await self.weather_handler.get_current(record.latitude, record.longitude)
        try:
            air_quality = await self.weather_handler.get_air_quality(record.latitude, record.longitude)
        except UpstreamServiceError:
            air_quality = {}

        apply_current_snapshot(
            record,
            current=current,
            air_quality=air_quality,
            timezone=current.get("timezone") or record.timezone,
            elevation=current.get("elevation") or record.elevation,
        )
        record.refreshed_at = utcnow()

        try:
            db.commit()
        except SQLAlchemyError as exc:
            db.rollback()
            logger.exception("Could not refresh weather record %s", record_id)
            raise AppError(
                "Could not refresh the weather record.",
                status_code=500,
                code="database_error",
            ) from exc

        return self.get(db, record_id)
