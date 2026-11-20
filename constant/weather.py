"""WMO weather code descriptions and UI categories."""

from __future__ import annotations

WMO_CODES: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snowfall",
    73: "Moderate snowfall",
    75: "Heavy snowfall",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}

WEATHER_CATEGORIES: dict[int, str] = {
    0: "clear",
    1: "clear",
    2: "cloudy",
    3: "cloudy",
    45: "fog",
    48: "fog",
    51: "drizzle",
    53: "drizzle",
    55: "drizzle",
    56: "drizzle",
    57: "drizzle",
    61: "rain",
    63: "rain",
    65: "rain",
    66: "rain",
    67: "rain",
    71: "snow",
    73: "snow",
    75: "snow",
    77: "snow",
    80: "rain",
    81: "rain",
    82: "rain",
    85: "snow",
    86: "snow",
    95: "storm",
    96: "storm",
    99: "storm",
}


def describe_weather_code(code: int | None) -> str:
    """Return a human-readable WMO description for a weather code.

    Args:
        code: WMO weather code, or `None` when data is unavailable.

    Returns:
        A readable weather description.
    """
    if code is None:
        return "No data"
    return WMO_CODES.get(int(code), f"Unknown weather code ({code})")


def weather_category(code: int | None) -> str:
    """Return the UI category used for a WMO weather code.

    Args:
        code: WMO weather code, or `None` when data is unavailable.

    Returns:
        A category such as `clear`, `rain`, or `unknown`.
    """
    if code is None:
        return "unknown"
    return WEATHER_CATEGORIES.get(int(code), "unknown")
