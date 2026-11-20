"""Build map and video links for stored weather records."""

from __future__ import annotations

import logging
from urllib.parse import quote, urlencode

from config.settings import settings
from error.exceptions import UpstreamServiceError
from model.weather import WeatherRecord
from schema.weather import MediaLinks, YouTubeVideo
from util.http import request_json

logger = logging.getLogger(__name__)


class MediaHandler:
    """Build static map links and optional YouTube results."""

    async def build(self, record: WeatherRecord) -> MediaLinks:
        """Build all media links for a record.

        Args:
            record: Stored weather record.

        Returns:
            Static map links plus optional YouTube videos.
        """
        links = self.build_static(record)
        links.youtube_videos = await self._youtube_videos(record)
        return links

    def build_static(self, record: WeatherRecord) -> MediaLinks:
        """Build map and YouTube search links without external calls.

        Args:
            record: Stored weather record.

        Returns:
            Static media links for the record's coordinates.
        """
        latitude = record.latitude
        longitude = record.longitude
        delta = 0.06

        bbox = ",".join(
            [
                f"{longitude - delta:.5f}",
                f"{latitude - delta:.5f}",
                f"{longitude + delta:.5f}",
                f"{latitude + delta:.5f}",
            ]
        )
        map_embed_url = (
            f"{settings.map_embed_url}?"
            f"{urlencode({'bbox': bbox, 'layer': 'mapnik', 'marker': f'{latitude},{longitude}'})}"
        )
        osm_url = (
            f"https://www.openstreetmap.org/?mlat={latitude}&mlon={longitude}#map=13/{latitude}/{longitude}"
        )
        google_maps_url = "https://www.google.com/maps/search/?api=1&" + urlencode(
            {"query": f"{latitude},{longitude}"}
        )
        youtube_query = quote(f"{_label(record)} weather travel guide")

        return MediaLinks(
            map_embed_url=map_embed_url,
            osm_url=osm_url,
            google_maps_url=google_maps_url,
            youtube_search_url=f"https://www.youtube.com/results?search_query={youtube_query}",
            youtube_videos=[],
        )

    async def _youtube_videos(self, record: WeatherRecord) -> list[YouTubeVideo]:
        """Fetch optional YouTube videos for the location.

        Args:
            record: Stored weather record.

        Returns:
            Up to three videos, or an empty list when no API key is configured.
        """
        if not settings.youtube_api_key:
            return []

        try:
            payload = await request_json(
                settings.youtube_api_url,
                params={
                    "part": "snippet",
                    "q": f"{_label(record)} weather travel guide",
                    "type": "video",
                    "maxResults": 3,
                    "key": settings.youtube_api_key,
                },
            )
        except UpstreamServiceError as exc:
            logger.warning("YouTube lookup failed: %s", exc.message)
            return []

        videos: list[YouTubeVideo] = []
        for item in payload.get("items") or []:
            video_id = (item.get("id") or {}).get("videoId")
            snippet = item.get("snippet") or {}
            if not video_id:
                continue
            thumbnails = snippet.get("thumbnails") or {}
            thumbnail = (thumbnails.get("medium") or thumbnails.get("default") or {}).get("url")
            videos.append(
                YouTubeVideo(
                    video_id=video_id,
                    title=snippet.get("title") or "Location video",
                    url=f"https://www.youtube.com/watch?v={video_id}",
                    thumbnail=thumbnail,
                )
            )
        return videos


def _label(record: WeatherRecord) -> str:
    """Return a display label for a weather record."""
    parts = [record.resolved_name]
    for value in (record.admin1, record.country):
        if value and value.lower() not in {part.lower() for part in parts}:
            parts.append(value)
    return ", ".join(parts)
