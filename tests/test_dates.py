"""Date validation tests."""

from __future__ import annotations

from datetime import timedelta

import pytest

from error.exceptions import ValidationAppError
from util.dates import today_utc, validate_date_range


def test_valid_recent_range_passes() -> None:
    today = today_utc()
    validate_date_range(today - timedelta(days=6), today + timedelta(days=6))


def test_reversed_range_is_rejected() -> None:
    today = today_utc()
    with pytest.raises(ValidationAppError) as error:
        validate_date_range(today, today - timedelta(days=1))
    assert error.value.code == "validation_error"


def test_future_horizon_is_rejected() -> None:
    today = today_utc()
    with pytest.raises(ValidationAppError):
        validate_date_range(today, today + timedelta(days=40))


def test_range_older_than_archive_is_rejected() -> None:
    with pytest.raises(ValidationAppError):
        validate_date_range(today_utc() - timedelta(days=40000), today_utc())


def test_overlong_range_is_rejected() -> None:
    today = today_utc()
    with pytest.raises(ValidationAppError):
        validate_date_range(today - timedelta(days=400), today)
