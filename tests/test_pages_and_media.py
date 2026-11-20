"""Page rendering, health, search, and media tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import payload


def test_home_page_renders(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "SkyRecord Weather" in response.text
    assert "Product Manager Accelerator" in response.text
    assert "Create a weather record" in response.text


def test_legacy_record_link_redirects(client: TestClient) -> None:
    response = client.get("/records/42", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"].startswith("/?record=42")


def test_healthcheck(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_location_search_uses_handler(client: TestClient) -> None:
    response = client.get("/api/locations/search", params={"q": "Paris"})
    assert response.status_code == 200
    body = response.json()
    assert body["query"] == "Paris"
    assert body["results"][0]["name"] == "Paris"


def test_media_links(client: TestClient) -> None:
    created = client.post("/api/weather", json=payload())
    assert created.status_code == 201
    record_id = created.json()["id"]

    response = client.get(f"/api/weather/{record_id}/media")
    assert response.status_code == 200
    body = response.json()
    assert "openstreetmap.org/export/embed.html" in body["map_embed_url"]
    assert "youtube.com/results" in body["youtube_search_url"]
    assert body["youtube_videos"] == []
