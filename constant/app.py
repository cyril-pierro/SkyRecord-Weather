"""Application copy, examples, and data-source metadata."""

from __future__ import annotations

APP_TAGLINE = "Search any place on earth. Keep the weather it remembers."

PM_ACCELERATOR_DESCRIPTION = (
    "Product Manager Accelerator (PMA) is a global career accelerator for product managers. "
    "It helps aspiring and experienced PMs land roles, level up their product craft, and build "
    "standout portfolios through mentorship, real-world projects, and an active alumni network."
)

LOCATION_EXAMPLES: list[dict[str, str]] = [
    {"label": "New York", "value": "New York"},
    {"label": "US ZIP 10001", "value": "10001"},
    {"label": "GPS coordinates", "value": "40.7128,-74.0060"},
    {"label": "Eiffel Tower", "value": "Eiffel Tower"},
    {"label": "London, UK", "value": "London, United Kingdom"},
    {"label": "Tokyo", "value": "Tokyo"},
]

DATA_SOURCES: list[dict[str, str]] = [
    {
        "name": "Open-Meteo",
        "url": "https://open-meteo.com/",
        "purpose": "Forecast, archive, geocoding and air quality",
    },
    {
        "name": "OpenStreetMap / Nominatim",
        "url": "https://www.openstreetmap.org/",
        "purpose": "Landmark search, reverse geocoding and maps",
    },
    {"name": "YouTube", "url": "https://www.youtube.com/", "purpose": "Location video discovery"},
]
