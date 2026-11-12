import pytest

from building_ai.foundation.versioning import (
    CONTRACT_SCHEMA_VERSION,
    is_schema_compatible,
    parse_schema_version,
    require_schema_compatible,
)


def test_parse_schema_version_returns_immutable_numeric_components():
    parsed = parse_schema_version(CONTRACT_SCHEMA_VERSION)
    assert isinstance(parsed, tuple)
    assert parsed == (1, 0, 0)


@pytest.mark.parametrize(
    "value",
    ["1.0", "01.0.0", "1.00.0", "1.0.01", "-1.0.0", "1.0.0-rc.1", "1.0.0+meta",
     "1.0.0\n", "۱.۰.۰", None],
)
def test_parse_schema_version_rejects_invalid_versions(value):
    with pytest.raises(ValueError, match="MAJOR.MINOR.PATCH"):
        parse_schema_version(value)


@pytest.mark.parametrize(
    ("document", "supported", "expected"),
    [
        ("1.1.0", "1.2.0", True),
        ("2.0.0", "1.0.0", False),
        ("1.3.0", "1.2.0", False),
        ("1.2.9", "1.2.0", True),
        ("1.2.0", "1.2.9", True),
    ],
)
def test_schema_compatibility(document, supported, expected):
    assert is_schema_compatible(document, supported) is expected


def test_require_schema_compatible_rejects_incompatible_versions():
    with pytest.raises(ValueError, match=r"2\.0\.0.*incompatible.*1\.0\.0"):
        require_schema_compatible("2.0.0", "1.0.0")
    assert require_schema_compatible("1.1.0", "1.2.0") is None
