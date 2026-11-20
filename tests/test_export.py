"""Export format tests."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from tests.conftest import payload


@pytest.fixture
def record_id(client: TestClient) -> int:
    response = client.post("/api/weather", json=payload())
    assert response.status_code == 201
    return response.json()["id"]


@pytest.mark.parametrize(
    ("export_format", "content_type"),
    [
        ("json", "application/json"),
        ("csv", "text/csv"),
        ("xml", "application/xml"),
        ("markdown", "text/markdown"),
        ("pdf", "application/pdf"),
    ],
)
def test_export_formats(client: TestClient, record_id: int, export_format: str, content_type: str) -> None:
    response = client.get(f"/api/weather/{record_id}/export", params={"format": export_format})
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith(content_type)
    assert "attachment" in response.headers["content-disposition"]
    assert len(response.content) > 0

    if export_format == "json":
        body = json.loads(response.content)
        assert body["record"]["id"] == record_id
        assert len(body["record"]["daily"]) == 13
        assert body["record"]["current"]["weather_description"] == "Mainly clear"
    elif export_format == "csv":
        text = response.content.decode("utf-8")
        assert "record_id" in text
        assert "New York" in text
        assert "Clear sky" in text
    elif export_format == "xml":
        text = response.content.decode("utf-8")
        assert text.startswith("<?xml")
        assert "<weatherExport>" in text
        assert "<resolved_name>New York</resolved_name>" in text
    elif export_format == "markdown":
        text = response.content.decode("utf-8")
        assert "# SkyRecord Weather - New York" in text
        assert "## Daily weather" in text
    elif export_format == "pdf":
        assert response.content.startswith(b"%PDF")


def test_unsupported_export_format_is_rejected(client: TestClient, record_id: int) -> None:
    response = client.get(f"/api/weather/{record_id}/export", params={"format": "yaml"})
    assert response.status_code == 422


def test_export_of_missing_record_is_404(client: TestClient) -> None:
    response = client.get("/api/weather/9999/export", params={"format": "json"})
    assert response.status_code == 404
