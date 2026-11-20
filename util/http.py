"""Async JSON HTTP client with retry and error normalization."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx

from config.settings import settings
from constant.messages import UPSTREAM_UNAVAILABLE
from error.exceptions import UpstreamServiceError

logger = logging.getLogger(__name__)


async def request_json(
    url: str,
    params: dict[str, Any] | None = None,
    *,
    headers: dict[str, str] | None = None,
    timeout: float | None = None,
    retries: int | None = None,
) -> Any:
    """GET JSON from an upstream service with retries.

    Args:
        url: Upstream endpoint.
        params: Optional query parameters.
        headers: Optional request headers.
        timeout: Optional timeout override in seconds.
        retries: Optional retry-count override.

    Returns:
        The decoded JSON response.

    Raises:
        UpstreamServiceError: If the service fails or returns invalid JSON.
    """
    timeout_value = timeout or settings.request_timeout_seconds
    retry_count = settings.http_retries if retries is None else retries
    request_headers = {
        "Accept": "application/json",
        "User-Agent": settings.nominatim_user_agent,
        **(headers or {}),
    }

    last_error: Exception | None = None

    async with httpx.AsyncClient(timeout=timeout_value) as client:
        for attempt in range(retry_count + 1):
            try:
                response = await client.get(url, params=params, headers=request_headers)

                # Retry rate limits and server failures; surface other 4xx responses immediately.
                if response.status_code == 429 or response.status_code >= 500:
                    raise httpx.HTTPStatusError(
                        f"Upstream returned HTTP {response.status_code}",
                        request=response.request,
                        response=response,
                    )

                if response.status_code >= 400:
                    logger.warning("Upstream rejected request to %s with %s", url, response.status_code)
                    raise UpstreamServiceError(
                        UPSTREAM_UNAVAILABLE,
                        details={"url": url, "status_code": response.status_code},
                    )

                try:
                    return response.json()
                except ValueError as exc:
                    raise UpstreamServiceError(
                        "An upstream service returned an invalid response.",
                        details={"url": url},
                    ) from exc

            except UpstreamServiceError:
                raise
            except (httpx.TimeoutException, httpx.TransportError, httpx.HTTPStatusError) as exc:
                last_error = exc
                logger.warning(
                    "Request to %s failed on attempt %s/%s: %s",
                    url,
                    attempt + 1,
                    retry_count + 1,
                    exc,
                )
                if attempt < retry_count:
                    await asyncio.sleep(0.4 * (2**attempt))

    raise UpstreamServiceError(
        UPSTREAM_UNAVAILABLE,
        details={"url": url, "reason": str(last_error) if last_error else None},
    ) from last_error
