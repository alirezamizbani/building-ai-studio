from datetime import UTC, datetime, timedelta, timezone

import pytest

from building_ai.foundation.time_utils import (
    from_utc_iso,
    normalize_utc_datetime,
    to_utc_iso,
    utc_now,
)


def test_utc_now_has_explicit_utc_timezone():
    assert utc_now().tzinfo is UTC


def test_normalize_utc_datetime_converts_offset_across_date_boundary():
    value = datetime(2026, 1, 2, 1, 0, tzinfo=timezone(timedelta(hours=3, minutes=30)))
    normalized = normalize_utc_datetime(value)
    assert normalized == datetime(2026, 1, 1, 21, 30, tzinfo=UTC)
    assert normalized.tzinfo is UTC


@pytest.mark.parametrize("convert", [normalize_utc_datetime, to_utc_iso])
def test_naive_datetime_is_rejected(convert):
    with pytest.raises(ValueError, match="timezone-aware"):
        convert(datetime(2026, 1, 2))


def test_iso_round_trip_preserves_microseconds():
    value = datetime(2026, 1, 2, 1, 0, 2, 123456, tzinfo=UTC)
    encoded = to_utc_iso(value)
    assert encoded == "2026-01-02T01:00:02.123456Z"
    decoded = from_utc_iso(encoded)
    assert decoded == value
    assert decoded.microsecond == 123456
    assert decoded.tzinfo is UTC


def test_from_utc_iso_converts_explicit_offset():
    decoded = from_utc_iso("2026-01-02T01:00:02.000001+03:30")
    assert decoded == datetime(2026, 1, 1, 21, 30, 2, 1, tzinfo=UTC)
    assert decoded.tzinfo is UTC


@pytest.mark.parametrize(
    "value",
    [
        "invalid",
        "2026-02-30T01:00:02Z",
        "2026-01-02T01:00:02",
        "2026-01-02T01:00:02+01:60",
        "2026-01-02T01:00:02.1234567Z",
        None,
    ],
)
def test_from_utc_iso_rejects_invalid_or_ambiguous_values(value):
    with pytest.raises(ValueError, match="ISO 8601"):
        from_utc_iso(value)
