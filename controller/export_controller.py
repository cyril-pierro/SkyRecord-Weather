"""Build and serialize weather record exports."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from config.settings import settings
from constant.export import EXPORT_EXTENSIONS, EXPORT_MEDIA_TYPES, ExportFormat
from constant.weather import describe_weather_code
from error.exceptions import ExportError
from model.weather import WeatherRecord
from tools.exporters import (
    export_csv,
    export_json,
    export_markdown,
    export_pdf,
    export_xml,
)
from util.dates import utcnow
from util.text import safe_filename


@dataclass(slots=True)
class ExportResult:
    """Serialized export payload and its HTTP metadata."""

    content: bytes
    media_type: str
    filename: str


_EXPORTERS: dict[ExportFormat, Callable[[dict[str, Any]], bytes]] = {
    ExportFormat.json: export_json,
    ExportFormat.csv: export_csv,
    ExportFormat.xml: export_xml,
    ExportFormat.markdown: export_markdown,
    ExportFormat.pdf: export_pdf,
}


class ExportController:
    """Build export payloads and delegate serialization."""

    def export(self, record: WeatherRecord, export_format: ExportFormat) -> ExportResult:
        """Serialize a record in the requested format.

        Args:
            record: Stored weather record.
            export_format: Desired output format.

        Returns:
            The serialized bytes, media type, and attachment filename.

        Raises:
            ExportError: If no exporter supports the requested format.
        """
        exporter = _EXPORTERS.get(export_format)
        if exporter is None:
            raise ExportError("That export format is not supported.", details={"format": export_format})

        payload = self.build_payload(record)
        content = exporter(payload)
        filename = self._filename(record, export_format)
        return ExportResult(
            content=content,
            media_type=EXPORT_MEDIA_TYPES[export_format],
            filename=filename,
        )

    def build_payload(self, record: WeatherRecord) -> dict[str, Any]:
        """Build the canonical dictionary used by every exporter.

        Args:
            record: Stored weather record.

        Returns:
            A JSON-serializable export payload.
        """
        return {
            "generated_at": utcnow().isoformat(timespec="seconds") + "Z",
            "application": settings.app_name,
            "owner": settings.owner_name,
            "record": {
                "id": record.id,
                "location_query": record.location_query,
                "resolved_name": record.resolved_name,
                "country": record.country,
                "admin1": record.admin1,
                "latitude": record.latitude,
                "longitude": record.longitude,
                "elevation": record.elevation,
                "timezone": record.timezone,
                "start_date": record.start_date.isoformat(),
                "end_date": record.end_date.isoformat(),
                "notes": record.notes,
                "created_at": _iso(record.created_at),
                "updated_at": _iso(record.updated_at),
                "refreshed_at": _iso(record.refreshed_at),
                "current": {
                    "observed_at": _iso(record.current_observed_at),
                    "temperature_c": record.current_temperature_c,
                    "apparent_c": record.current_apparent_c,
                    "humidity": record.current_humidity,
                    "precipitation_mm": record.current_precipitation_mm,
                    "wind_speed_kmh": record.current_wind_speed_kmh,
                    "wind_direction": record.current_wind_direction,
                    "weather_code": record.current_weather_code,
                    "weather_description": describe_weather_code(record.current_weather_code),
                },
                "air_quality": {
                    "us_aqi": record.air_quality_us_aqi,
                    "european_aqi": record.air_quality_european_aqi,
                    "pm2_5": record.air_quality_pm2_5,
                    "pm10": record.air_quality_pm10,
                },
                "daily": [
                    {
                        "date": day.date.isoformat(),
                        "temp_max_c": day.temp_max_c,
                        "temp_min_c": day.temp_min_c,
                        "temp_mean_c": day.temp_mean_c,
                        "precipitation_mm": day.precipitation_mm,
                        "weather_code": day.weather_code,
                        "weather_description": describe_weather_code(day.weather_code),
                        "sunrise": day.sunrise,
                        "sunset": day.sunset,
                    }
                    for day in sorted(record.daily, key=lambda item: item.date)
                ],
            },
        }

    def _filename(self, record: WeatherRecord, export_format: ExportFormat) -> str:
        """Build a safe attachment filename for an export.

        Args:
            record: Stored weather record.
            export_format: Desired output format.

        Returns:
            A filename containing the record id, location slug, and date range.
        """
        extension = EXPORT_EXTENSIONS[export_format]
        location = safe_filename(record.resolved_name)
        return (
            f"weather-{record.id}-{location}-{record.start_date.isoformat()}-"
            f"{record.end_date.isoformat()}.{extension}"
        )


def _iso(value: datetime | date | None) -> str | None:
    """Serialize a date or datetime to ISO format.

    Args:
        value: Date, datetime, or `None`.

    Returns:
        An ISO string, or `None`.
    """
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat(timespec="seconds")
    return value.isoformat()
