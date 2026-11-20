"""Weather request, response, and media schemas."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator

from constant.weather import describe_weather_code, weather_category


class WeatherDailyRead(BaseModel):
    """Serialized daily weather row with derived descriptions."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    date: date
    temp_max_c: float | None = None
    temp_min_c: float | None = None
    temp_mean_c: float | None = None
    precipitation_mm: float | None = None
    weather_code: int | None = None
    sunrise: str | None = None
    sunset: str | None = None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def weather_description(self) -> str:
        """Return the WMO description for this row."""
        return describe_weather_code(self.weather_code)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def weather_category(self) -> str:
        """Return the UI category for this row."""
        return weather_category(self.weather_code)


class WeatherRecordBase(BaseModel):
    """Fields shared by weather record responses."""

    location_query: str
    resolved_name: str
    country: str | None = None
    admin1: str | None = None
    latitude: float
    longitude: float
    elevation: float | None = None
    timezone: str | None = None
    start_date: date
    end_date: date
    notes: str | None = None


class WeatherRecordSummary(WeatherRecordBase):
    """Compact weather record used in list responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    current_temperature_c: float | None = None
    current_weather_code: int | None = None
    current_observed_at: datetime | None = None
    air_quality_us_aqi: int | None = None
    refreshed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    @computed_field  # type: ignore[prop-decorator]
    @property
    def location_label(self) -> str:
        """Return a display label with admin area and country."""
        return _location_label(self.resolved_name, self.admin1, self.country)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def current_weather_description(self) -> str:
        """Return the WMO description for current conditions."""
        return describe_weather_code(self.current_weather_code)


class WeatherRecordRead(WeatherRecordSummary):
    """Full weather record including daily rows."""

    current_apparent_c: float | None = None
    current_humidity: int | None = None
    current_precipitation_mm: float | None = None
    current_wind_speed_kmh: float | None = None
    current_wind_direction: int | None = None
    air_quality_european_aqi: int | None = None
    air_quality_pm2_5: float | None = None
    air_quality_pm10: float | None = None
    daily: list[WeatherDailyRead] = Field(default_factory=list)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def range_days(self) -> int:
        """Return the inclusive number of days in the stored range."""
        return (self.end_date - self.start_date).days + 1

    @computed_field  # type: ignore[prop-decorator]
    @property
    def current_weather_category(self) -> str:
        """Return the UI category for current conditions."""
        return weather_category(self.current_weather_code)


class WeatherListResponse(BaseModel):
    """Paginated list of weather record summaries."""

    items: list[WeatherRecordSummary]
    total: int
    limit: int
    offset: int


class WeatherCreate(BaseModel):
    """Payload for creating a weather record."""

    location: str = Field(min_length=2, max_length=255, examples=["New York", "10001", "48.8584,2.2945"])
    start_date: date
    end_date: date
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("location")
    @classmethod
    def clean_location(cls, value: str) -> str:
        """Collapse whitespace and reject empty locations."""
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("Location cannot be empty.")
        return cleaned

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        """Strip notes and convert blank strings to `None`."""
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @model_validator(mode="after")
    def validate_dates(self) -> WeatherCreate:
        """Ensure the end date is not before the start date."""
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date.")
        return self


class WeatherUpdate(BaseModel):
    """Payload for partially updating a weather record."""

    location: str | None = Field(default=None, min_length=2, max_length=255)
    start_date: date | None = None
    end_date: date | None = None
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("location")
    @classmethod
    def clean_location(cls, value: str | None) -> str | None:
        """Collapse whitespace and reject empty locations."""
        if value is None:
            return None
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("Location cannot be empty.")
        return cleaned

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        """Strip notes and convert blank strings to `None`."""
        if value is None:
            return None
        return value.strip() or None

    @model_validator(mode="after")
    def validate_dates(self) -> WeatherUpdate:
        """Ensure supplied dates remain in chronological order."""
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date.")
        return self


class YouTubeVideo(BaseModel):
    """A YouTube search result for a location."""

    video_id: str
    title: str
    url: str
    thumbnail: str | None = None


class MediaLinks(BaseModel):
    """Map and video links associated with a weather record."""

    map_embed_url: str
    osm_url: str
    google_maps_url: str
    youtube_search_url: str
    youtube_videos: list[YouTubeVideo] = Field(default_factory=list)


class RefreshResponse(BaseModel):
    """Result of refreshing a record's current conditions."""

    record_id: int
    status: str
    message: str


def _location_label(name: str, admin1: str | None, country: str | None) -> str:
    """Join name, admin area, and country without duplicates."""
    parts = [name]
    for part in (admin1, country):
        if part and part.lower() not in {value.lower() for value in parts}:
            parts.append(part)
    return ", ".join(parts)
