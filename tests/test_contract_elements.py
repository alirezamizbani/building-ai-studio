import json

import pytest
from pydantic import ValidationError

from building_ai.contracts.elements import ElementRecord
from building_ai.foundation.identifiers import derive_uuid, new_uuid
from building_ai.foundation.versioning import CONTRACT_SCHEMA_VERSION

_FIRST = "10000000-0000-4000-8000-000000000001"
_SECOND = "20000000-0000-4000-8000-000000000002"


def test_element_accepts_uuid4_and_uuid5_without_geometry():
    uuid4 = new_uuid()
    uuid5 = derive_uuid(uuid4, "drawing", "element-1")
    for element_id in (uuid4, uuid5):
        record = ElementRecord(element_id=element_id, element_kind="architectural.wall")
        assert record.element_id == element_id
        assert record.schema_version == CONTRACT_SCHEMA_VERSION
        assert record.geometry_ref is None
        assert record.source_artifact_ids == ()


@pytest.mark.parametrize("kind", ["architectural.wall", "structural.column", "future.custom_2"])
def test_kind_is_extensible(kind):
    assert ElementRecord(element_id=new_uuid(), element_kind=kind).element_kind == kind


@pytest.mark.parametrize(
    "kind",
    ["", "wall", ".wall", "a.", "a.b.c", " a.b", "a.b\n", "A.b", "a.B", "1a.b", "a._b", "a.b-c"],
)
def test_invalid_kind_is_rejected(kind):
    with pytest.raises(ValidationError, match="namespace.name"):
        ElementRecord(element_id=new_uuid(), element_kind=kind)


@pytest.mark.parametrize("field", ["element_id", "geometry_ref", "source_artifact_ids"])
def test_element_references_require_valid_uuids(field):
    data = {"element_id": new_uuid(), "element_kind": "architectural.wall"}
    data[field] = ["bad"] if field == "source_artifact_ids" else "bad"
    with pytest.raises(ValidationError, match="UUID"):
        ElementRecord(**data)


def test_duplicate_sources_are_rejected():
    with pytest.raises(ValidationError, match="Duplicate"):
        ElementRecord(
            element_id=new_uuid(),
            element_kind="architectural.wall",
            source_artifact_ids=[_FIRST, _FIRST],
        )


def test_round_trip_preserves_sorted_artifact_ids_and_geometry():
    record = ElementRecord(
        element_id=new_uuid(),
        element_kind="architectural.wall",
        geometry_ref=new_uuid(),
        source_artifact_ids=[_SECOND, _FIRST],
    )
    assert record.source_artifact_ids == (_FIRST, _SECOND)
    payload = record.model_dump_json()
    assert json.loads(payload)["source_artifact_ids"] == [_FIRST, _SECOND]
    assert ElementRecord.model_validate_json(payload) == record


def test_edit_retains_identity_and_original_is_frozen():
    original = ElementRecord(element_id=new_uuid(), element_kind="architectural.wall")
    edited = ElementRecord.model_validate(original.model_dump() | {"geometry_ref": new_uuid()})
    assert edited.element_id == original.element_id
    assert edited.geometry_ref is not None
    assert original.geometry_ref is None
    with pytest.raises(ValidationError, match="frozen"):
        original.element_id = new_uuid()


def test_unknown_fields_and_schema_versions_are_rejected():
    data = {"element_id": new_uuid(), "element_kind": "architectural.wall"}
    with pytest.raises(ValidationError, match="extra"):
        ElementRecord(**data, material="concrete")
    with pytest.raises(ValidationError, match="schema version"):
        ElementRecord(**data, schema_version="1.0.1")
