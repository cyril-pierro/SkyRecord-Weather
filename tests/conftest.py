"""Shared pytest fixtures and deterministic upstream fakes."""

from __future__ import annotations

import os
from datetime import date, datetime, timedelta

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["AUTO_CREATE_TABLES"] = "true"
os.environ["APP_ENV"] = "test"
os.environ["YOUTUBE_API_KEY"] = ""
os.environ["LOG_LEVEL"] = "WARNING"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from api.deps import get_location_handler, get_weather_controller  # noqa: E402
from controller.weather_controller import WeatherController  # noqa: E402
from core.database import engine  # noqa: E402
from error.exceptions import LocationNotFoundError  # noqa: E402
from handler.weather_handler import WeatherBundle  # noqa: E402
from main import app  # noqa: E402
from model import Base  # noqa: E402
from schema.location import LocationCandidate  # noqa: E402
from util.dates import today_utc  # noqa: E402


class FakeLocationHandler:
    async def resolve(self, query: str) -> LocationCandidate:
        if "missing" in query.lower():
            raise LocationNotFoundError(
                "We could not resolve that location.",
                details={"query": query},
            )
        name = query.title()
        return LocationCandidate(
            name=name,
            latitude=40.7128,
            longitude=-74.0060,
            country="United States",
            admin1="New York",
            timezone="America/New_York",
            elevation=10.0,
            source="open-meteo",
            display_name=f"{name}, New York, United States",
        )

    async def search(self, query: str, limit: int = 5) -> list[LocationCandidate]:
        return [await self.resolve(query)][:limit]


class FakeWeatherHandler:
    async def get_bundle(
        self,
        latitude: float,
        longitude: float,
        start_date: date,
        end_date: date,
    ) -> WeatherBundle:
        daily = []
        current_day = start_date
        while current_day <= end_date:
            daily.append(
                {
                    "date": current_day,
                    "temp_max_c": 20.0,
                    "temp_min_c": 10.0,
                    "temp_mean_c": 15.0,
                    "precipitation_mm": 0.0,
                    "weather_code": 0,
                    "sunrise": f"{current_day.isoformat()}T06:30",
                    "sunset": f"{current_day.isoformat()}T18:30",
                }
            )
            current_day += timedelta(days=1)

        return WeatherBundle(
            daily=daily,
            current={
                "observed_at": datetime(2026, 1, 1, 12, 0),
                "temperature_c": 18.5,
                "apparent_c": 17.0,
                "humidity": 50,
                "precipitation_mm": 0.0,
                "wind_speed_kmh": 10.0,
                "wind_direction": 270,
                "weather_code": 1,
                "timezone": "America/New_York",
                "elevation": 12.0,
            },
            air_quality={
                "us_aqi": 40,
                "european_aqi": 25,
                "pm2_5": 8.0,
                "pm10": 12.0,
            },
            timezone="America/New_York",
            elevation=12.0,
        )

    async def get_current(self, latitude: float, longitude: float) -> dict:
        return {
            "observed_at": datetime(2026, 1, 1, 13, 0),
            "temperature_c": 19.0,
            "apparent_c": 18.0,
            "humidity": 48,
            "precipitation_mm": 0.0,
            "wind_speed_kmh": 11.0,
            "wind_direction": 260,
            "weather_code": 2,
            "timezone": "America/New_York",
            "elevation": 12.0,
        }

    async def get_air_quality(self, latitude: float, longitude: float) -> dict:
        return {
            "us_aqi": 42,
            "european_aqi": 27,
            "pm2_5": 9.0,
            "pm10": 13.0,
        }


@pytest.fixture(autouse=True)
def clean_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def controller() -> WeatherController:
    return WeatherController(FakeLocationHandler(), FakeWeatherHandler())


@pytest.fixture
def client(controller: WeatherController):
    app.dependency_overrides[get_weather_controller] = lambda: controller
    app.dependency_overrides[get_location_handler] = lambda: controller.location_handler
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def payload(
    location: str = "New York",
    start: date | None = None,
    end: date | None = None,
    notes: str | None = "first note",
) -> dict:
    today = today_utc()
    return {
        "location": location,
        "start_date": (start or today - timedelta(days=6)).isoformat(),
        "end_date": (end or today + timedelta(days=6)).isoformat(),
        "notes": notes,
    }
