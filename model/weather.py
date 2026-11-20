"""Persistence models for weather records and daily observations."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from model.base import Base, TimestampMixin


class WeatherRecord(TimestampMixin, Base):
    """A stored location and date range with current weather.

    Attributes:
        id: Primary key.
        location_query: Original text entered by the user.
        resolved_name: Canonical place name returned by the geocoder.
        start_date: First day covered by the record.
        end_date: Last day covered by the record.
        daily: Daily rows associated with this record.
    """

    __tablename__ = "weather_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    location_query: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    resolved_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    country: Mapped[str | None] = mapped_column(String(120))
    admin1: Mapped[str | None] = mapped_column(String(120))
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    elevation: Mapped[float | None] = mapped_column(Float)
    timezone: Mapped[str | None] = mapped_column(String(80))

    start_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    end_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(Text)

    current_observed_at: Mapped[datetime | None] = mapped_column(DateTime())
    current_temperature_c: Mapped[float | None] = mapped_column(Float)
    current_apparent_c: Mapped[float | None] = mapped_column(Float)
    current_humidity: Mapped[int | None] = mapped_column(Integer)
    current_precipitation_mm: Mapped[float | None] = mapped_column(Float)
    current_wind_speed_kmh: Mapped[float | None] = mapped_column(Float)
    current_wind_direction: Mapped[int | None] = mapped_column(Integer)
    current_weather_code: Mapped[int | None] = mapped_column(Integer)

    air_quality_us_aqi: Mapped[int | None] = mapped_column(Integer)
    air_quality_european_aqi: Mapped[int | None] = mapped_column(Integer)
    air_quality_pm2_5: Mapped[float | None] = mapped_column(Float)
    air_quality_pm10: Mapped[float | None] = mapped_column(Float)

    refreshed_at: Mapped[datetime | None] = mapped_column(DateTime())

    daily: Mapped[list[WeatherDaily]] = relationship(
        back_populates="record",
        cascade="all, delete-orphan",
        order_by="WeatherDaily.date",
        lazy="select",
    )

    __table_args__ = (
        CheckConstraint("start_date <= end_date", name="ck_weather_records_date_order"),
        CheckConstraint("latitude >= -90 AND latitude <= 90", name="ck_weather_records_latitude"),
        CheckConstraint("longitude >= -180 AND longitude <= 180", name="ck_weather_records_longitude"),
    )

    def __repr__(self) -> str:
        """Return a concise debugging representation."""
        return f"<WeatherRecord id={self.id} location={self.resolved_name!r}>"


class WeatherDaily(Base):
    """One daily temperature and condition row for a weather record."""

    __tablename__ = "weather_daily"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    record_id: Mapped[int] = mapped_column(
        ForeignKey("weather_records.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    temp_max_c: Mapped[float | None] = mapped_column(Float)
    temp_min_c: Mapped[float | None] = mapped_column(Float)
    temp_mean_c: Mapped[float | None] = mapped_column(Float)
    precipitation_mm: Mapped[float | None] = mapped_column(Float)
    weather_code: Mapped[int | None] = mapped_column(Integer)
    sunrise: Mapped[str | None] = mapped_column(String(40))
    sunset: Mapped[str | None] = mapped_column(String(40))

    record: Mapped[WeatherRecord] = relationship(back_populates="daily")

    __table_args__ = (
        UniqueConstraint("record_id", "date", name="uq_weather_daily_record_date"),
        CheckConstraint(
            "temp_max_c IS NULL OR temp_min_c IS NULL OR temp_max_c >= temp_min_c",
            name="ck_weather_daily_temp_order",
        ),
    )

    def __repr__(self) -> str:
        """Return a concise debugging representation."""
        return f"<WeatherDaily record_id={self.record_id} date={self.date}>"
