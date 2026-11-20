"""Resolve free-text locations and coordinates into location candidates."""

from __future__ import annotations

import logging
import re
from typing import Any

from config.settings import settings
from constant.messages import LOCATION_NOT_FOUND, LOCATION_QUERY_REQUIRED
from error.exceptions import LocationNotFoundError, UpstreamServiceError, ValidationAppError
from schema.location import LocationCandidate
from util.http import request_json

logger = logging.getLogger(__name__)

_COORDINATE_RE = re.compile(r"^\s*(-?\d{1,3}(?:\.\d+)?)\s*[,;\s]\s*(-?\d{1,3}(?:\.\d+)?)\s*$")


class LocationHandler:
    """Resolve user location text into geocoded candidates."""

    async def search(self, query: str, limit: int = 5) -> list[LocationCandidate]:
        """Search for a location using coordinates, Open-Meteo, then Nominatim.

        Args:
            query: Free-text location query.
            limit: Maximum number of candidates to return.

        Returns:
            Deduplicated location candidates, ordered by provider preference.

        Raises:
            ValidationAppError: If the query is empty or contains invalid coordinates.
            UpstreamServiceError: If every provider call fails.
        """
        cleaned = " ".join(query.split())
        if not cleaned:
            raise ValidationAppError(LOCATION_QUERY_REQUIRED)

        coordinates = self._parse_coordinates(cleaned)
        if coordinates is not None:
            return [await self._reverse_geocode(*coordinates)]

        # Try simplified Open-Meteo queries first, then fall back to Nominatim for landmarks.
        errors: list[UpstreamServiceError] = []
        any_success = False

        for candidate_query in self._candidate_queries(cleaned):
            try:
                results = await self._search_open_meteo(candidate_query, limit)
            except UpstreamServiceError as exc:
                errors.append(exc)
                continue
            any_success = True
            if results:
                return self._dedupe(results)[:limit]

        try:
            results = await self._search_nominatim(cleaned, limit)
        except UpstreamServiceError as exc:
            errors.append(exc)
        else:
            any_success = True
            if results:
                return self._dedupe(results)[:limit]

        if not any_success and errors:
            raise errors[-1]
        return []

    async def resolve(self, query: str) -> LocationCandidate:
        """Resolve the best location candidate for a query.

        Args:
            query: Free-text location query.

        Returns:
            The highest-ranked matching location.

        Raises:
            LocationNotFoundError: If no matching location can be found.
        """
        results = await self.search(query, limit=5)
        if not results:
            raise LocationNotFoundError(
                LOCATION_NOT_FOUND,
                details={"query": query, "suggestions": []},
            )
        return results[0]

    def _parse_coordinates(self, value: str) -> tuple[float, float] | None:
        """Parse a latitude/longitude pair and validate its bounds.

        Args:
            value: Candidate query text.

        Returns:
            A validated `(latitude, longitude)` pair, or `None` when the text is not a coordinate pair.

        Raises:
            ValidationAppError: If the parsed coordinates are out of range.
        """
        match = _COORDINATE_RE.match(value)
        if not match:
            return None
        latitude = float(match.group(1))
        longitude = float(match.group(2))
        if not -90 <= latitude <= 90:
            raise ValidationAppError("Latitude must be between -90 and 90.")
        if not -180 <= longitude <= 180:
            raise ValidationAppError("Longitude must be between -180 and 180.")
        return latitude, longitude

    def _candidate_queries(self, query: str) -> list[str]:
        """Build progressively simpler queries for geocoding fallbacks.

        Args:
            query: Original user query.

        Returns:
            Query variants in the order they should be attempted.
        """
        candidates = [query]
        simplified = re.sub(r"[^\w\s,.-]", " ", query)
        simplified = " ".join(simplified.split())
        if simplified and simplified not in candidates:
            candidates.append(simplified)
        if "," in query:
            first_part = query.split(",", 1)[0].strip()
            if len(first_part) >= 2 and first_part not in candidates:
                candidates.append(first_part)
        return candidates

    async def _search_open_meteo(self, query: str, limit: int) -> list[LocationCandidate]:
        """Search the Open-Meteo geocoding API.

        Args:
            query: Query text for the provider.
            limit: Maximum number of results.

        Returns:
            Normalized location candidates.
        """
        payload = await request_json(
            settings.open_meteo_geocoding_url,
            params={
                "name": query,
                "count": min(max(limit, 1), 20),
                "language": "en",
                "format": "json",
            },
        )
        results: list[LocationCandidate] = []
        for item in payload.get("results") or []:
            latitude = item.get("latitude")
            longitude = item.get("longitude")
            if latitude is None or longitude is None:
                continue
            name = item.get("name") or query
            admin1 = item.get("admin1")
            country = item.get("country")
            results.append(
                LocationCandidate(
                    name=name,
                    latitude=float(latitude),
                    longitude=float(longitude),
                    country=country,
                    admin1=admin1,
                    timezone=item.get("timezone"),
                    elevation=item.get("elevation"),
                    source="open-meteo",
                    display_name=self._display_name(name, admin1, country),
                )
            )
        return results

    async def _search_nominatim(self, query: str, limit: int) -> list[LocationCandidate]:
        """Search Nominatim for landmarks and fallback matches.

        Args:
            query: Query text for the provider.
            limit: Maximum number of results.

        Returns:
            Normalized location candidates.
        """
        payload = await request_json(
            settings.nominatim_url,
            params={
                "q": query,
                "format": "jsonv2",
                "addressdetails": 1,
                "limit": min(max(limit, 1), 10),
                "accept-language": "en",
            },
            headers={"User-Agent": settings.nominatim_user_agent},
        )
        if not isinstance(payload, list):
            return []

        results: list[LocationCandidate] = []
        for item in payload:
            try:
                latitude = float(item["lat"])
                longitude = float(item["lon"])
            except (KeyError, TypeError, ValueError):
                continue
            address = item.get("address") or {}
            name = (
                item.get("name")
                or self._first_present(
                    address,
                    "city",
                    "town",
                    "village",
                    "municipality",
                    "county",
                    "state",
                    "country",
                )
                or item.get("display_name", query).split(",", 1)[0]
            )
            admin1 = address.get("state") or address.get("region") or address.get("county")
            country = address.get("country")
            results.append(
                LocationCandidate(
                    name=name,
                    latitude=latitude,
                    longitude=longitude,
                    country=country,
                    admin1=admin1,
                    timezone=None,
                    elevation=None,
                    source="nominatim",
                    display_name=item.get("display_name") or self._display_name(name, admin1, country),
                )
            )
        return results

    async def _reverse_geocode(self, latitude: float, longitude: float) -> LocationCandidate:
        """Build a candidate from coordinates using reverse geocoding.

        Args:
            latitude: Location latitude in decimal degrees.
            longitude: Location longitude in decimal degrees.

        Returns:
            A location candidate using the resolved place name or a coordinate fallback.
        """
        fallback_name = f"{latitude:.4f}, {longitude:.4f}"
        try:
            payload = await request_json(
                settings.nominatim_reverse_url,
                params={
                    "lat": f"{latitude:.6f}",
                    "lon": f"{longitude:.6f}",
                    "format": "jsonv2",
                    "zoom": 10,
                    "addressdetails": 1,
                    "accept-language": "en",
                },
                headers={"User-Agent": settings.nominatim_user_agent},
            )
        except UpstreamServiceError:
            logger.warning("Reverse geocoding failed for %s,%s", latitude, longitude)
            payload = {}

        address = payload.get("address") or {}
        name = (
            payload.get("name")
            or self._first_present(
                address,
                "city",
                "town",
                "village",
                "municipality",
                "county",
                "state",
                "country",
            )
            or fallback_name
        )
        admin1 = address.get("state") or address.get("region") or address.get("county")
        country = address.get("country")

        return LocationCandidate(
            name=name,
            latitude=latitude,
            longitude=longitude,
            country=country,
            admin1=admin1,
            timezone=None,
            elevation=None,
            source="coordinates",
            display_name=payload.get("display_name") or self._display_name(name, admin1, country),
        )

    @staticmethod
    def _first_present(mapping: dict[str, Any], *keys: str) -> str | None:
        """Return the first truthy value found in a mapping.

        Args:
            mapping: Address mapping returned by Nominatim.
            *keys: Candidate keys in preference order.

        Returns:
            The first non-empty value, or `None`.
        """
        for key in keys:
            value = mapping.get(key)
            if value:
                return str(value)
        return None

    @staticmethod
    def _display_name(name: str, admin1: str | None, country: str | None) -> str:
        """Join a place name, admin area, and country without duplicates.

        Args:
            name: Primary place name.
            admin1: Optional state, region, or county.
            country: Optional country name.

        Returns:
            A comma-separated display label.
        """
        parts = [name]
        for part in (admin1, country):
            if part and part.lower() not in {value.lower() for value in parts}:
                parts.append(part)
        return ", ".join(parts)

    @staticmethod
    def _dedupe(results: list[LocationCandidate]) -> list[LocationCandidate]:
        """Remove duplicate candidates by rounded coordinates and name.

        Args:
            results: Candidate list in provider order.

        Returns:
            Deduplicated candidates in the original order.
        """
        seen: set[tuple[float, float, str]] = set()
        deduped: list[LocationCandidate] = []
        for item in results:
            key = (round(item.latitude, 3), round(item.longitude, 3), item.name.lower())
            if key in seen:
                continue
            seen.add(key)
            deduped.append(item)
        return deduped
