from uuid import UUID

import pytest

from building_ai.foundation.identifiers import derive_uuid, new_uuid, normalize_uuid

_NAMESPACE = "29a7d9f5-e73e-465c-8c74-ffb104b80dfe"


def test_new_uuid_is_canonical_uuid4():
    value = new_uuid()
    assert UUID(value).version == 4
    assert normalize_uuid(value) == value


def test_new_uuids_are_distinct():
    assert len({new_uuid() for _ in range(64)}) == 64


@pytest.mark.parametrize(
    "value",
    [
        "",
        "invalid",
        "00000000-0000-0000-0000-000000000000",
        "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
        _NAMESPACE.upper(),
        "{" + _NAMESPACE + "}",
        _NAMESPACE.replace("-", ""),
        " " + _NAMESPACE,
    ],
)
def test_normalize_uuid_rejects_invalid_or_noncanonical_values(value):
    with pytest.raises(ValueError, match="canonical"):
        normalize_uuid(value)


def test_normalize_uuid_rejects_non_string():
    with pytest.raises(TypeError, match="canonical"):
        normalize_uuid(None)


def test_derive_uuid_is_stable_and_canonical_uuid5():
    value = derive_uuid(_NAMESPACE, "dxf", "plan:column-1")
    assert value == derive_uuid(_NAMESPACE, "dxf", "plan:column-1")
    assert UUID(value).version == 5
    assert normalize_uuid(value) == value


def test_derive_uuid_distinguishes_type_and_key():
    values = {
        derive_uuid(_NAMESPACE, "dxf", "column-1"),
        derive_uuid(_NAMESPACE, "dxf", "column-2"),
        derive_uuid(_NAMESPACE, "ifc", "column-1"),
    }
    assert len(values) == 3
    assert derive_uuid(_NAMESPACE, "a:b", "c") != derive_uuid(_NAMESPACE, "a", "b:c")


def test_derive_uuid_rejects_invalid_namespace_and_non_string_source():
    with pytest.raises(ValueError, match="canonical"):
        derive_uuid("invalid", "dxf", "column-1")
    with pytest.raises(TypeError, match="must be strings"):
        derive_uuid(_NAMESPACE, "dxf", 1)
