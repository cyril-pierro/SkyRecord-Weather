"""Seed the database with example weather records."""

from __future__ import annotations

import asyncio
from datetime import timedelta

from controller.weather_controller import WeatherController
from core.database import SessionLocal, engine
from model import Base
from schema.weather import WeatherCreate
from util.dates import today_utc

# Each tuple is a user-style location query and the number of forecast days to include.
SAMPLES = [
    ("New York", 7),
    ("10001", 7),
    ("Eiffel Tower", 14),
]


async def seed() -> None:
    """Create sample records when the database is empty."""
    Base.metadata.create_all(bind=engine)
    controller = WeatherController()
    today = today_utc()

    with SessionLocal() as db:
        _, total = controller.list(db, limit=1, offset=0)
        if total:
            print(f"Database already has {total} record(s). Seed skipped.")
            return

        for location, forecast_days in SAMPLES:
            payload = WeatherCreate(
                location=location,
                start_date=today - timedelta(days=6),
                end_date=today + timedelta(days=forecast_days),
                notes="Seeded example record.",
            )
            try:
                record = await controller.create(db, payload)
            except Exception as exc:  # noqa: BLE001 - CLI should continue through failures
                print(f"Could not seed {location!r}: {exc}")
                continue
            print(
                f"Created record #{record.id}: {record.resolved_name} "
                f"({record.start_date} to {record.end_date}, {len(record.daily)} days)"
            )


if __name__ == "__main__":
    asyncio.run(seed())
