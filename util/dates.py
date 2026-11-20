"""Date and time parsing, validation, and formatting helpers."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from config.settings import settings
from constant.messages import (
    DATE_IN_FUTURE,
    DATE_RANGE_TOO_LONG,
    DATE_TOO_OLD,
    INVALID_DATE_RANGE,
)
from error.exceptions import ValidationAppError


def utcnow() -> datetime:
    """Return the current UTC time as a timezone-naive datetime."""
    return datetime.now(UTC).replace(tzinfo=None)


def today_utc() -> date:
    """Return the current UTC date."""
    return datetime.now(UTC).date()


def parse_iso_date(value: str) -> date:
    """Parse an ISO date string.

    Args:
        value: Date text in `YYYY-MM-DD` format.

    Returns:
        The parsed date.

    Raises:
        ValidationAppError: If the value is not a valid ISO date.
    """
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValidationAppError("Use ISO dates in YYYY-MM-DD format.", details={"value": value}) from exc


def min_archive_date() -> date:
    """Return the configured earliest archive date."""
    return date.fromisoformat(settings.min_archive_date)


def validate_date_range(start: date, end: date) -> None:
    """Validate ordering, archive floor, forecast horizon, and length.

    Args:
        start: First date in the requested range.
        end: Last date in the requested range.

    Raises:
        ValidationAppError: If the range is invalid or unsupported.
    """
    if end < start:
        raise ValidationAppError(
            INVALID_DATE_RANGE,
            details={"start_date": start.isoformat(), "end_date": end.isoformat()},
        )

    earliest = min_archive_date()
    if start < earliest:
        raise ValidationAppError(
            DATE_TOO_OLD,
            details={"start_date": start.isoformat(), "earliest": earliest.isoformat()},
        )

    latest = today_utc() + timedelta(days=settings.max_forecast_days)
    if end > latest:
        raise ValidationAppError(
            DATE_IN_FUTURE,
            details={"end_date": end.isoformat(), "latest": latest.isoformat()},
        )

    span = (end - start).days + 1
    if span > settings.max_range_days:
        raise ValidationAppError(
            DATE_RANGE_TOO_LONG,
            details={"days": span, "max_days": settings.max_range_days},
        )


def iso_date(value: date) -> str:
    """Return an ISO-formatted date string.

    Args:
        value: Date to format.

    Returns:
        The date in `YYYY-MM-DD` format.
    """
    return value.isoformat()


def format_datetime_for_timezone(value: datetime | None, timezone_name: str | None) -> str:
    """Format a UTC datetime in a target timezone.

    Args:
        value: Timezone-naive UTC datetime.
        timezone_name: Optional IANA timezone name.

    Returns:
        A formatted timestamp, or `No data` when the value is missing.
    """
    if value is None:
        return "No data"
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    if timezone_name:
        try:
            value = value.astimezone(ZoneInfo(timezone_name))
        except (ZoneInfoNotFoundError, ValueError):
            pass
    return value.strftime("%Y-%m-%d %H:%M %Z").strip()


def open_meteo_time_to_utc(value: str | None, utc_offset_seconds: int | None) -> datetime | None:
    """Convert an Open-Meteo local time to a naive UTC datetime.

    Args:
        value: Local ISO timestamp from the provider.
        utc_offset_seconds: Offset reported by the provider.

    Returns:
        A timezone-naive UTC datetime, or `None` when parsing fails.
    """
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None and utc_offset_seconds is not None:
        parsed = parsed.replace(tzinfo=timezone(timedelta(seconds=utc_offset_seconds)))
    elif parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC).replace(tzinfo=None)


def format_local_time(value: str | None) -> str:
    """Format an ISO datetime as `HH:MM`.

    Args:
        value: ISO datetime string.

    Returns:
        The local clock time, the original value, or `No data`.
    """
    if not value:
        return "No data"
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return value
    return parsed.strftime("%H:%M")


def date_span_label(start: date, end: date) -> str:
    """Format a human-readable date range label.

    Args:
        start: First date in the range.
        end: Last date in the range.

    Returns:
        A compact label for display.
    """
    if start == end:
        return start.strftime("%b %d, %Y")
    if start.year == end.year:
        return f"{start.strftime('%b %d')} - {end.strftime('%b %d, %Y')}"
    return f"{start.strftime('%b %d, %Y')} - {end.strftime('%b %d, %Y')}"


def day_bounds_utc(value: date) -> tuple[datetime, datetime]:
    """Return the half-open UTC bounds for a calendar date.

    Args:
        value: Calendar date.

    Returns:
        The start of the date and the start of the following date.
    """
    start = datetime.combine(value, time.min)
    return start, start + timedelta(days=1)
