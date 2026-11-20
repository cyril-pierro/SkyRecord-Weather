"""Fetch and merge Open-Meteo weather and air-quality data."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from config.settings import settings
from error.exceptions import UpstreamServiceError
from model.weather import WeatherRecord
from util.dates import open_meteo_time_to_utc, today_utc, utcnow
from util.http import request_json

logger = logging.getLogger(__name__)

DAILY_FIELDS = ",".join(
    [
        "temperature_2m_max",
        "temperature_2m_min",
        "temperature_2m_mean",
        "precipitation_sum",
        "weather_code",
        "sunrise",
        "sunset",
    ]
)

CURRENT_FIELDS = ",".join(
    [
        "temperature_2m",
        "relative_humidity_2m",
        "apparent_temperature",
        "precipitation",
        "weather_code",
        "wind_speed_10m",
        "wind_direction_10m",
    ]
)

AIR_QUALITY_FIELDS = "us_aqi,european_aqi,pm2_5,pm10"


@dataclass(slots=True)
class DailyResult:
    """Daily rows plus location metadata returned by one provider call."""

    rows: list[dict[str, Any]] = field(default_factory=list)
    timezone: str | None = None
    elevation: float | None = None


@dataclass(slots=True)
class WeatherBundle:
    """Combined daily, current, and air-quality data for a record."""

    daily: list[dict[str, Any]]
    current: dict[str, Any] = field(default_factory=dict)
    air_quality: dict[str, Any] = field(default_factory=dict)
    timezone: str | None = None
    elevation: float | None = None


class WeatherHandler:
    """Fetch and combine Open-Meteo data for a location."""

    async def get_bundle(
        self,
        latitude: float,
        longitude: float,
        start_date: date,
        end_date: date,
    ) -> WeatherBundle:
        """Fetch current, air-quality, and daily data concurrently.

        Args:
            latitude: Location latitude in decimal degrees.
            longitude: Location longitude in decimal degrees.
            start_date: First requested day.
            end_date: Last requested day.

        Returns:
            The combined weather bundle.

        Raises:
            UpstreamServiceError: If the daily request fails or returns no rows.
        """
        current, air, daily = await asyncio.gather(
            self._optional(self.get_current(latitude, longitude)),
            self._optional(self.get_air_quality(latitude, longitude)),
            self.get_daily(latitude, longitude, start_date, end_date),
        )

        if not daily.rows:
            raise UpstreamServiceError(
                "The weather provider returned no data for that date range.",
                details={
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat(),
                },
            )

        return WeatherBundle(
            daily=daily.rows,
            current=current,
            air_quality=air,
            timezone=current.get("timezone") or air.get("timezone") or daily.timezone,
            elevation=current.get("elevation") or air.get("elevation") or daily.elevation,
        )

    async def get_daily(
        self,
        latitude: float,
        longitude: float,
        start_date: date,
        end_date: date,
    ) -> DailyResult:
        """Fetch daily rows while splitting archive and forecast windows.

        Open-Meteo serves older dates from its archive API and recent or future dates
        from its forecast API. Overlapping rows are merged by date before returning.

        Args:
            latitude: Location latitude in decimal degrees.
            longitude: Location longitude in decimal degrees.
            start_date: First requested day.
            end_date: Last requested day.

        Returns:
            Sorted daily rows with timezone and elevation metadata.

        Raises:
            UpstreamServiceError: If the dates fall outside the available windows.
        """
        today = today_utc()
        archive_last_day = today - timedelta(days=6)
        forecast_first_day = today - timedelta(days=5)
        forecast_last_day = today + timedelta(days=settings.max_forecast_days)

        # Split the range because Open-Meteo exposes older days only through its
        # archive endpoint and recent or future days through its forecast endpoint.
        requests: list[tuple[str, date, date]] = []
        if start_date <= archive_last_day:
            requests.append(("archive", start_date, min(end_date, archive_last_day)))
        if end_date >= forecast_first_day:
            first_day = max(start_date, forecast_first_day)
            last_day = min(end_date, forecast_last_day)
            if first_day <= last_day:
                requests.append(("forecast", first_day, last_day))

        if not requests:
            raise UpstreamServiceError("The requested dates are outside the available weather windows.")

        results = await asyncio.gather(
            *(
                self._fetch_daily(kind, latitude, longitude, part_start, part_end)
                for kind, part_start, part_end in requests
            )
        )

        # Merge by date so overlapping archive and forecast windows produce one row per day.
        merged: dict[date, dict[str, Any]] = {}
        timezone_name: str | None = None
        elevation: float | None = None
        for result in results:
            if timezone_name is None and result.timezone:
                timezone_name = result.timezone
            if elevation is None and result.elevation is not None:
                elevation = result.elevation
            for row in result.rows:
                merged[row["date"]] = row

        rows = [merged[key] for key in sorted(merged)]
        return DailyResult(rows=rows, timezone=timezone_name, elevation=elevation)

    async def get_current(self, latitude: float, longitude: float) -> dict[str, Any]:
        """Fetch the latest current-conditions snapshot.

        Args:
            latitude: Location latitude in decimal degrees.
            longitude: Location longitude in decimal degrees.

        Returns:
            Normalized current weather values and location metadata.
        """
        payload = await request_json(
            settings.open_meteo_forecast_url,
            params={
                "latitude": latitude,
                "longitude": longitude,
                "current": CURRENT_FIELDS,
                "timezone": "auto",
                "forecast_days": 1,
            },
        )
        current = payload.get("current") or {}
        return {
            "observed_at": open_meteo_time_to_utc(
                current.get("time"),
                payload.get("utc_offset_seconds"),
            ),
            "temperature_c": current.get("temperature_2m"),
            "apparent_c": current.get("apparent_temperature"),
            "humidity": current.get("relative_humidity_2m"),
            "precipitation_mm": current.get("precipitation"),
            "wind_speed_kmh": current.get("wind_speed_10m"),
            "wind_direction": current.get("wind_direction_10m"),
            "weather_code": current.get("weather_code"),
            "timezone": payload.get("timezone"),
            "elevation": payload.get("elevation"),
        }

    async def get_air_quality(self, latitude: float, longitude: float) -> dict[str, Any]:
        """Fetch the latest air-quality snapshot.

        Args:
            latitude: Location latitude in decimal degrees.
            longitude: Location longitude in decimal degrees.

        Returns:
            Normalized air-quality values and location metadata.
        """
        payload = await request_json(
            settings.open_meteo_air_quality_url,
            params={
                "latitude": latitude,
                "longitude": longitude,
                "current": AIR_QUALITY_FIELDS,
                "timezone": "auto",
            },
        )
        current = payload.get("current") or {}
        return {
            "observed_at": open_meteo_time_to_utc(
                current.get("time"),
                payload.get("utc_offset_seconds"),
            ),
            "us_aqi": current.get("us_aqi"),
            "european_aqi": current.get("european_aqi"),
            "pm2_5": current.get("pm2_5"),
            "pm10": current.get("pm10"),
            "timezone": payload.get("timezone"),
            "elevation": payload.get("elevation"),
        }

    async def _fetch_daily(
        self,
        kind: str,
        latitude: float,
        longitude: float,
        start_date: date,
        end_date: date,
    ) -> DailyResult:
        """Fetch one archive or forecast window and normalize its rows.

        Args:
            kind: Provider window to call, either `archive` or `forecast`.
            latitude: Location latitude in decimal degrees.
            longitude: Location longitude in decimal degrees.
            start_date: First day in this window.
            end_date: Last day in this window.

        Returns:
            The provider rows and associated metadata.
        """
        url = settings.open_meteo_archive_url if kind == "archive" else settings.open_meteo_forecast_url
        payload = await request_json(
            url,
            params={
                "latitude": latitude,
                "longitude": longitude,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "daily": DAILY_FIELDS,
                "timezone": "auto",
            },
        )
        daily = payload.get("daily") or {}
        times = daily.get("time") or []
        rows: list[dict[str, Any]] = []

        for index, time_value in enumerate(times):
            try:
                row_date = date.fromisoformat(time_value)
            except (TypeError, ValueError):
                continue
            rows.append(
                {
                    "date": row_date,
                    "temp_max_c": _pick(daily, "temperature_2m_max", index),
                    "temp_min_c": _pick(daily, "temperature_2m_min", index),
                    "temp_mean_c": _pick(daily, "temperature_2m_mean", index),
                    "precipitation_mm": _pick(daily, "precipitation_sum", index),
                    "weather_code": _pick(daily, "weather_code", index),
                    "sunrise": _pick(daily, "sunrise", index),
                    "sunset": _pick(daily, "sunset", index),
                }
            )

        return DailyResult(
            rows=rows,
            timezone=payload.get("timezone"),
            elevation=payload.get("elevation"),
        )

    async def _optional(self, coroutine: Any) -> dict[str, Any]:
        """Await an optional enrichment call and suppress upstream failures.

        Args:
            coroutine: Awaitable provider call.

        Returns:
            The provider payload, or an empty mapping when the call fails.
        """
        try:
            return await coroutine
        except UpstreamServiceError as exc:
            logger.warning("Optional enrichment failed: %s", exc.message)
            return {}


def _pick(payload: dict[str, Any], key: str, index: int) -> Any:
    """Return one value from a parallel-array provider field."""
    values = payload.get(key)
    if not isinstance(values, list) or index >= len(values):
        return None
    return values[index]


def apply_current_snapshot(
    record: WeatherRecord,
    *,
    current: dict[str, Any],
    air_quality: dict[str, Any],
    timezone: str | None = None,
    elevation: float | None = None,
) -> None:
    """Copy current and air-quality values onto a weather record.

    Args:
        record: SQLAlchemy record to update.
        current: Normalized current-conditions values.
        air_quality: Normalized air-quality values.
        timezone: Optional timezone override.
        elevation: Optional elevation override.
    """
    record.current_observed_at = current.get("observed_at")
    record.current_temperature_c = current.get("temperature_c")
    record.current_apparent_c = current.get("apparent_c")
    record.current_humidity = _as_int(current.get("humidity"))
    record.current_precipitation_mm = current.get("precipitation_mm")
    record.current_wind_speed_kmh = current.get("wind_speed_kmh")
    record.current_wind_direction = _as_int(current.get("wind_direction"))
    record.current_weather_code = _as_int(current.get("weather_code"))

    record.air_quality_us_aqi = _as_int(air_quality.get("us_aqi"))
    record.air_quality_european_aqi = _as_int(air_quality.get("european_aqi"))
    record.air_quality_pm2_5 = air_quality.get("pm2_5")
    record.air_quality_pm10 = air_quality.get("pm10")

    if timezone:
        record.timezone = timezone
    if elevation is not None:
        record.elevation = elevation
    record.refreshed_at = utcnow()


def _as_int(value: Any) -> int | None:
    """Convert a provider value to an integer when possible."""
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
