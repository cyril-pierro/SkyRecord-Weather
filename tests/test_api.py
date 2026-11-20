"""End-to-end API behaviour tests."""

from __future__ import annotations

from datetime import timedelta

from fastapi.testclient import TestClient

from tests.conftest import payload
from util.dates import today_utc


def test_create_read_update_delete_flow(client: TestClient) -> None:
    today = today_utc()

    create = client.post("/api/weather", json=payload())
    assert create.status_code == 201, create.text
    record = create.json()
    record_id = record["id"]

    assert record["resolved_name"] == "New York"
    assert record["location_label"] == "New York, United States"
    assert record["current_weather_description"] == "Mainly clear"
    assert record["current_temperature_c"] == 18.5
    assert record["air_quality_us_aqi"] == 40
    assert record["range_days"] == 13
    assert len(record["daily"]) == 13
    assert record["daily"][0]["weather_description"] == "Clear sky"

    listing = client.get("/api/weather")
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    assert listing.json()["items"][0]["id"] == record_id

    filtered = client.get("/api/weather", params={"search": "York"})
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1

    fetched = client.get(f"/api/weather/{record_id}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == record_id

    patched = client.patch(f"/api/weather/{record_id}", json={"notes": "updated note"})
    assert patched.status_code == 200
    assert patched.json()["notes"] == "updated note"
    assert len(patched.json()["daily"]) == 13

    updated = client.put(
        f"/api/weather/{record_id}",
        json={
            "location": "London",
            "start_date": (today - timedelta(days=2)).isoformat(),
            "end_date": (today + timedelta(days=2)).isoformat(),
            "notes": None,
        },
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["resolved_name"] == "London"
    assert updated.json()["notes"] is None
    assert updated.json()["range_days"] == 5
    assert len(updated.json()["daily"]) == 5

    refreshed = client.post(f"/api/weather/{record_id}/refresh")
    assert refreshed.status_code == 200
    refreshed_record = client.get(f"/api/weather/{record_id}").json()
    assert refreshed_record["current_temperature_c"] == 19.0

    deleted = client.delete(f"/api/weather/{record_id}")
    assert deleted.status_code == 204
    assert client.get(f"/api/weather/{record_id}").status_code == 404
    assert client.get("/api/weather").json()["total"] == 0


def test_create_validation_errors(client: TestClient) -> None:
    today = today_utc()

    reversed_range = client.post(
        "/api/weather",
        json=payload(start=today, end=today - timedelta(days=1)),
    )
    assert reversed_range.status_code == 422
    assert reversed_range.json()["error"]["code"] == "request_validation_error"

    too_far = client.post(
        "/api/weather",
        json=payload(start=today, end=today + timedelta(days=40)),
    )
    assert too_far.status_code == 422
    assert too_far.json()["error"]["code"] == "validation_error"

    too_long = client.post(
        "/api/weather",
        json=payload(start=today - timedelta(days=400), end=today),
    )
    assert too_long.status_code == 422
    assert too_long.json()["error"]["code"] == "validation_error"

    missing_location = client.post("/api/weather", json=payload(location="missing place"))
    assert missing_location.status_code == 404
    assert missing_location.json()["error"]["code"] == "location_not_found"

    empty_location = client.post("/api/weather", json=payload(location=" "))
    assert empty_location.status_code == 422


def test_missing_record_returns_structured_error(client: TestClient) -> None:
    response = client.get("/api/weather/9999")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "record_not_found"
