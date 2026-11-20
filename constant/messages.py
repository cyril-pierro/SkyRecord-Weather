"""User-facing message constants."""

from __future__ import annotations

RECORD_NOT_FOUND = "Weather record not found."
LOCATION_NOT_FOUND = "We could not resolve that location. Try a city, postcode, landmark or lat,lon pair."
LOCATION_QUERY_REQUIRED = "Enter a location to search."
UPSTREAM_UNAVAILABLE = "An upstream weather service is unavailable right now. Please try again."
EXPORT_UNSUPPORTED = "That export format is not supported."
INVALID_DATE_RANGE = "The end date must be on or after the start date."
DATE_RANGE_TOO_LONG = "The date range is too large."
DATE_IN_FUTURE = "The end date is beyond the available forecast window."
DATE_TOO_OLD = "The start date is before the earliest available archive date."
REFRESH_QUEUED = "Refresh queued. The record will update in a few seconds."
REFRESH_COMPLETE = "Weather snapshot refreshed."
