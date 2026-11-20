"""FastAPI exception handlers that return a consistent error envelope."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from error.exceptions import AppError

logger = logging.getLogger(__name__)


def _error_body(code: str, message: str, details: Any | None = None) -> dict[str, Any]:
    """Build the standard error envelope.

    Args:
        code: Stable machine-readable error code.
        message: Human-readable error message.
        details: Optional structured context.

    Returns:
        A JSON-serializable error envelope.
    """
    return {"error": {"code": code, "message": message, "details": details}}


def register_exception_handlers(app: FastAPI) -> None:
    """Register handlers that normalize API errors.

    Args:
        app: FastAPI application to attach the handlers to.
    """

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        logger.warning("Application error on %s %s: %s", request.method, request.url.path, exc.message)
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_body(exc.code, exc.message, exc.details),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        details = []
        for item in exc.errors():
            details.append(
                {
                    "field": ".".join(str(part) for part in item.get("loc", ()) if part != "body"),
                    "message": item.get("msg"),
                    "type": item.get("type"),
                }
            )
        return JSONResponse(
            status_code=422,
            content=_error_body("request_validation_error", "Please check the submitted values.", details),
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        detail = exc.detail if isinstance(exc.detail, str) else "Request failed."
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_body("http_error", detail),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content=_error_body(
                "internal_server_error", "Something went wrong while processing the request."
            ),
        )
