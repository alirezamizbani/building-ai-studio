"""Timezone-aware UTC timestamps and their ISO 8601 representation."""

import re
from datetime import UTC, datetime

_ISO_TIMESTAMP = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
)


def utc_now() -> datetime:
    """Return the current time as a timezone-aware UTC datetime."""
    return datetime.now(UTC)


def normalize_utc_datetime(value: datetime) -> datetime:
    """Convert a timezone-aware datetime to UTC."""
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("Expected a timezone-aware datetime with a valid UTC offset")
    try:
        return value.astimezone(UTC)
    except OverflowError as error:
        raise ValueError("Datetime is outside the representable UTC range") from error


def to_utc_iso(value: datetime) -> str:
    """Serialize an aware datetime as ISO 8601 with a Z suffix."""
    return normalize_utc_datetime(value).isoformat().removesuffix("+00:00") + "Z"


def from_utc_iso(value: str) -> datetime:
    """Parse an ISO 8601 timestamp with an explicit offset and return UTC."""
    if not isinstance(value, str) or _ISO_TIMESTAMP.fullmatch(value) is None:
        raise ValueError("Expected an ISO 8601 timestamp with seconds and Z or ±HH:MM")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"Invalid ISO 8601 timestamp: {value!r}") from error
    return normalize_utc_datetime(parsed)
