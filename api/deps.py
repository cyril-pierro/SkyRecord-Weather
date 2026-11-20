"""Dependency providers shared by the API routes."""

from __future__ import annotations

from controller.export_controller import ExportController
from controller.weather_controller import WeatherController
from handler.location_handler import LocationHandler
from handler.media_handler import MediaHandler

weather_controller = WeatherController()
export_controller = ExportController()
location_handler = LocationHandler()
media_handler = MediaHandler()


def get_weather_controller() -> WeatherController:
    """Return the shared weather controller."""
    return weather_controller


def get_export_controller() -> ExportController:
    """Return the shared export controller."""
    return export_controller


def get_location_handler() -> LocationHandler:
    """Return the shared location handler."""
    return location_handler


def get_media_handler() -> MediaHandler:
    """Return the shared media handler."""
    return media_handler
