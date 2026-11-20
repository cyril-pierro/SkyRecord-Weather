"""Typed application exceptions mapped to HTTP responses."""

from __future__ import annotations

from typing import Any


class AppError(Exception):
    """Base application error with an HTTP status and stable error code.

    Attributes:
        status_code: HTTP status code returned to clients.
        code: Stable machine-readable error code.
    """

    status_code: int = 400
    code: str = "app_error"

    def __init__(
        self,
        message: str,
        *,
        details: Any | None = None,
        status_code: int | None = None,
        code: str | None = None,
    ) -> None:
        """Initialize an application error.

        Args:
            message: Human-readable error message.
            details: Optional structured context for the client.
            status_code: Optional override for the default HTTP status.
            code: Optional override for the default error code.
        """
        super().__init__(message)
        self.message = message
        self.details = details
        if status_code is not None:
            self.status_code = status_code
        if code is not None:
            self.code = code


class ValidationAppError(AppError):
    """Error raised when request data is semantically invalid."""

    status_code = 422
    code = "validation_error"


class NotFoundError(AppError):
    """Base error for missing resources."""

    status_code = 404
    code = "not_found"


class RecordNotFoundError(NotFoundError):
    """Error raised when a weather record does not exist."""

    code = "record_not_found"


class LocationNotFoundError(NotFoundError):
    """Error raised when a location cannot be resolved."""

    code = "location_not_found"


class UpstreamServiceError(AppError):
    """Error raised when an upstream provider fails."""

    status_code = 502
    code = "upstream_service_error"


class ExportError(AppError):
    """Error raised when an export cannot be produced."""

    status_code = 400
    code = "export_error"
