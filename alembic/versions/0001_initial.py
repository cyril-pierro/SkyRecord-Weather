"""Initial weather records and daily rows

Revision ID: 0001_initial
Revises:
Create Date: 2026-11-20

"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the weather records and daily observation tables."""
    op.create_table(
        "weather_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("location_query", sa.String(length=255), nullable=False),
        sa.Column("resolved_name", sa.String(length=255), nullable=False),
        sa.Column("country", sa.String(length=120), nullable=True),
        sa.Column("admin1", sa.String(length=120), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("elevation", sa.Float(), nullable=True),
        sa.Column("timezone", sa.String(length=80), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("current_observed_at", sa.DateTime(), nullable=True),
        sa.Column("current_temperature_c", sa.Float(), nullable=True),
        sa.Column("current_apparent_c", sa.Float(), nullable=True),
        sa.Column("current_humidity", sa.Integer(), nullable=True),
        sa.Column("current_precipitation_mm", sa.Float(), nullable=True),
        sa.Column("current_wind_speed_kmh", sa.Float(), nullable=True),
        sa.Column("current_wind_direction", sa.Integer(), nullable=True),
        sa.Column("current_weather_code", sa.Integer(), nullable=True),
        sa.Column("air_quality_us_aqi", sa.Integer(), nullable=True),
        sa.Column("air_quality_european_aqi", sa.Integer(), nullable=True),
        sa.Column("air_quality_pm2_5", sa.Float(), nullable=True),
        sa.Column("air_quality_pm10", sa.Float(), nullable=True),
        sa.Column("refreshed_at", sa.DateTime(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("start_date <= end_date", name="ck_weather_records_date_order"),
        sa.CheckConstraint(
            "latitude >= -90 AND latitude <= 90",
            name="ck_weather_records_latitude",
        ),
        sa.CheckConstraint(
            "longitude >= -180 AND longitude <= 180",
            name="ck_weather_records_longitude",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_weather_records_location_query", "weather_records", ["location_query"])
    op.create_index("ix_weather_records_resolved_name", "weather_records", ["resolved_name"])
    op.create_index("ix_weather_records_start_date", "weather_records", ["start_date"])
    op.create_index("ix_weather_records_end_date", "weather_records", ["end_date"])

    op.create_table(
        "weather_daily",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("record_id", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("temp_max_c", sa.Float(), nullable=True),
        sa.Column("temp_min_c", sa.Float(), nullable=True),
        sa.Column("temp_mean_c", sa.Float(), nullable=True),
        sa.Column("precipitation_mm", sa.Float(), nullable=True),
        sa.Column("weather_code", sa.Integer(), nullable=True),
        sa.Column("sunrise", sa.String(length=40), nullable=True),
        sa.Column("sunset", sa.String(length=40), nullable=True),
        sa.CheckConstraint(
            "temp_max_c IS NULL OR temp_min_c IS NULL OR temp_max_c >= temp_min_c",
            name="ck_weather_daily_temp_order",
        ),
        sa.ForeignKeyConstraint(["record_id"], ["weather_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("record_id", "date", name="uq_weather_daily_record_date"),
    )
    op.create_index("ix_weather_daily_record_id", "weather_daily", ["record_id"])
    op.create_index("ix_weather_daily_date", "weather_daily", ["date"])


def downgrade() -> None:
    """Drop the weather daily and weather records tables."""
    op.drop_index("ix_weather_daily_date", table_name="weather_daily")
    op.drop_index("ix_weather_daily_record_id", table_name="weather_daily")
    op.drop_table("weather_daily")
    op.drop_index("ix_weather_records_end_date", table_name="weather_records")
    op.drop_index("ix_weather_records_start_date", table_name="weather_records")
    op.drop_index("ix_weather_records_resolved_name", table_name="weather_records")
    op.drop_index("ix_weather_records_location_query", table_name="weather_records")
    op.drop_table("weather_records")
