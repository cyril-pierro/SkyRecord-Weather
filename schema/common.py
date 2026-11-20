"""Shared response envelopes and pagination schemas."""

from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ErrorDetail(BaseModel):
    """Machine-readable error details returned by the API."""

    code: str
    message: str
    details: Any | None = None


class ErrorResponse(BaseModel):
    """Standard error envelope."""

    error: ErrorDetail


class Page(BaseModel, Generic[T]):
    """Generic pagination envelope."""

    items: list[T]
    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)


class MessageResponse(BaseModel):
    """Simple message response."""

    message: str
