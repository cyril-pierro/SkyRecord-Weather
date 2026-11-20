"""Text, number, escaping, and filename formatting helpers."""

from __future__ import annotations

import html
import re
from decimal import Decimal
from typing import Any

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def slugify(value: str) -> str:
    """Convert text to a lowercase, hyphen-separated slug."""
    cleaned = _SLUG_RE.sub("-", value.strip().lower()).strip("-")
    return cleaned or "location"


def safe_filename(value: str) -> str:
    """Convert text to a bounded filename-safe slug."""
    return slugify(value)[:80]


def format_coordinates(latitude: float, longitude: float) -> str:
    """Format coordinates as human-readable latitude and longitude."""
    lat_hemisphere = "N" if latitude >= 0 else "S"
    lon_hemisphere = "E" if longitude >= 0 else "W"
    return f"{abs(latitude):.4f} deg {lat_hemisphere}, {abs(longitude):.4f} deg {lon_hemisphere}"


def format_temperature(value: float | None) -> str:
    """Format a Celsius temperature with one decimal place."""
    if value is None:
        return "No data"
    return f"{value:.1f} deg C"


def format_number(value: float | int | None, suffix: str = "") -> str:
    """Format an integer or float with an optional suffix."""
    if value is None:
        return "No data"
    if isinstance(value, float) and not value.is_integer():
        return f"{value:.1f}{suffix}"
    return f"{int(value)}{suffix}"


def escape_markdown_cell(value: Any) -> str:
    """Escape a value for safe use inside a Markdown table cell."""
    if value is None:
        return ""
    return str(value).replace("|", "\\|").replace("\n", " ")


def escape_xml(value: Any) -> str:
    """Escape a value for safe use in XML content."""
    if value is None:
        return ""
    return html.escape(str(value), quote=True)


def to_plain(value: Any) -> Any:
    """Convert `Decimal` values to floats for JSON serialization."""
    if isinstance(value, Decimal):
        return float(value)
    return value
