import pytest
from pydantic import ValidationError

from building_ai.contracts.artifacts import sha256_bytes
from building_ai.contracts.evidence import EvidenceReference
from building_ai.foundation.identifiers import derive_uuid, new_uuid


@pytest.fixture
def evidence_fields():
    return {
        "artifact_id": derive_uuid(new_uuid(), "check", "report"),
        "sha256_hex": sha256_bytes(b"recorded evidence"),
        "evidence_kind": "calculation.report",
        "description": "  Recorded check details.  ",
    }


def test_evidence_round_trip_preserves_values_and_is_frozen(evidence_fields):
    evidence = EvidenceReference(**evidence_fields)
    restored = EvidenceReference.model_validate_json(evidence.model_dump_json())
    assert restored == evidence
    assert restored.model_dump() == evidence_fields
    with pytest.raises(ValidationError, match="frozen"):
        restored.description = "Changed"


def test_evidence_accepts_a_new_kind_and_inclusive_description_limit(evidence_fields):
    data = evidence_fields | {"evidence_kind": "future.inspect_2", "description": "x" * 1000}
    evidence = EvidenceReference(**data)
    assert evidence.evidence_kind == "future.inspect_2"
    assert len(evidence.description) == 1000


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("artifact_id", "bad"),
        ("artifact_id", "00000000-0000-0000-0000-000000000000"),
        ("sha256_hex", "a" * 63),
        ("sha256_hex", "A" * 64),
        ("sha256_hex", "g" * 64),
        ("sha256_hex", "0" * 64 + "\n"),
        ("evidence_kind", "report"),
        ("evidence_kind", "Geometry.report"),
        ("evidence_kind", "geometry.field-report"),
        ("description", ""),
        ("description", "   "),
        ("description", "x" * 1001),
        ("access_token", "unexpected-field"),
    ],
)
def test_evidence_rejects_invalid_fields(evidence_fields, field, value):
    with pytest.raises(ValidationError, match=field):
        EvidenceReference(**(evidence_fields | {field: value}))
