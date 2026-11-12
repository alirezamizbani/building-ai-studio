import pytest
from pydantic import ValidationError

from building_ai.contracts.elements import RelationRecord
from building_ai.foundation.identifiers import derive_uuid, new_uuid
from building_ai.foundation.versioning import CONTRACT_SCHEMA_VERSION


@pytest.fixture
def relation_fields():
    return {
        "relation_id": new_uuid(),
        "relation_kind": "architectural.references",
        "source_element_id": new_uuid(),
        "target_element_id": new_uuid(),
    }


def test_relation_preserves_direction(relation_fields):
    record = RelationRecord(**relation_fields)
    assert record.source_element_id == relation_fields["source_element_id"]
    assert record.target_element_id == relation_fields["target_element_id"]
    assert record.schema_version == CONTRACT_SCHEMA_VERSION
    reverse = RelationRecord(
        relation_id=new_uuid(),
        relation_kind=record.relation_kind,
        source_element_id=record.target_element_id,
        target_element_id=record.source_element_id,
    )
    assert reverse.source_element_id == record.target_element_id
    assert reverse.target_element_id == record.source_element_id


def test_relation_rejects_same_source_and_target(relation_fields):
    data = relation_fields | {"target_element_id": relation_fields["source_element_id"]}
    with pytest.raises(ValidationError, match="different elements"):
        RelationRecord(**data)


@pytest.mark.parametrize("field", ["relation_id", "source_element_id", "target_element_id"])
def test_relation_rejects_invalid_uuid(relation_fields, field):
    with pytest.raises(ValidationError, match="UUID"):
        RelationRecord(**(relation_fields | {field: "00000000-0000-0000-0000-000000000000"}))


def test_relation_kind_is_extensible_and_validated(relation_fields):
    record = RelationRecord(**(relation_fields | {"relation_kind": "future.new_link"}))
    assert record.relation_kind == "future.new_link"
    with pytest.raises(ValidationError, match="namespace.name"):
        RelationRecord(**(relation_fields | {"relation_kind": "future.new-link"}))


def test_relation_rejects_extras_and_other_schema_versions(relation_fields):
    with pytest.raises(ValidationError, match="extra"):
        RelationRecord(**relation_fields, capacity=1)
    with pytest.raises(ValidationError, match="schema version"):
        RelationRecord(**relation_fields, schema_version="2.0.0")


def test_relation_round_trips_ids_and_is_frozen(relation_fields):
    uuid5 = derive_uuid(relation_fields["relation_id"], "drawing", "relation-1")
    record = RelationRecord(**(relation_fields | {"relation_id": uuid5}))
    restored = RelationRecord.model_validate_json(record.model_dump_json())
    assert restored == record
    assert restored.relation_id == uuid5
    assert restored.source_element_id == relation_fields["source_element_id"]
    assert restored.target_element_id == relation_fields["target_element_id"]
    with pytest.raises(ValidationError, match="frozen"):
        restored.target_element_id = new_uuid()
