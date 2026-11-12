import json
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from building_ai.contracts.evidence import EvidenceReference
from building_ai.contracts.verification import VerificationResult, VerificationStatus
from building_ai.foundation.identifiers import new_uuid
from building_ai.foundation.versioning import CONTRACT_SCHEMA_VERSION

_FIRST = "10000000-0000-4000-8000-000000000001"
_SECOND = "20000000-0000-4000-8000-000000000002"


def _evidence(artifact_id):
    return EvidenceReference(
        artifact_id=artifact_id,
        sha256_hex="a" * 64,
        evidence_kind="geometry.inspection",
        description="Inspection output.",
    )


@pytest.fixture
def verification_fields():
    return {
        "verification_id": new_uuid(),
        "subject_id": new_uuid(),
        "subject_kind": "drawing.plan",
        "check_id": "geometry.closure_2",
        "check_version": "2.4.1",
        "summary": "Recorded check outcome.",
        "evaluated_at": "2026-01-02T01:00:02.123456+03:30",
    }


@pytest.mark.parametrize("status", [VerificationStatus.PASS, VerificationStatus.FAIL])
def test_pass_and_fail_require_evidence(verification_fields, status):
    with pytest.raises(ValidationError, match="requires at least one evidence reference"):
        VerificationResult(**verification_fields, status=status)
    result = VerificationResult(**verification_fields, status=status, evidence_refs=[_evidence(_FIRST)])
    assert result.status is status


@pytest.mark.parametrize("status", [VerificationStatus.BLOCKED, VerificationStatus.NOT_APPLICABLE])
@pytest.mark.parametrize("reason", [None, "", "  "])
def test_blocked_and_not_applicable_require_nonblank_reason(verification_fields, status, reason):
    with pytest.raises(ValidationError, match="requires a nonblank reason"):
        VerificationResult(**verification_fields, status=status, reason=reason)


@pytest.mark.parametrize("status", [VerificationStatus.BLOCKED, VerificationStatus.NOT_APPLICABLE])
def test_reason_can_support_a_result_without_evidence(verification_fields, status):
    result = VerificationResult(**verification_fields, status=status, reason="Outside check scope.")
    assert result.status is status
    assert result.evidence_refs == ()


def test_status_is_required_even_with_evidence(verification_fields):
    with pytest.raises(ValidationError, match="status"):
        VerificationResult(**verification_fields, evidence_refs=[_evidence(_FIRST)])


def test_repeated_artifact_is_rejected_even_with_different_metadata(verification_fields):
    first = _evidence(_FIRST)
    second = EvidenceReference.model_validate(first.model_dump() | {"sha256_hex": "b" * 64})
    with pytest.raises(ValidationError, match="Duplicate evidence"):
        VerificationResult(**verification_fields, status="FAIL", evidence_refs=[first, second])


def test_round_trip_preserves_explicit_outcome_versions_utc_and_order(verification_fields):
    first, second = _evidence(_FIRST), _evidence(_SECOND)
    result = VerificationResult(**verification_fields, status="FAIL", evidence_refs=[second, first])
    assert result.schema_version == CONTRACT_SCHEMA_VERSION
    assert result.check_version == "2.4.1"
    assert result.evidence_refs == (first, second)
    assert result.evaluated_at.tzinfo is UTC
    assert result.evaluated_at == datetime(2026, 1, 1, 21, 30, 2, 123456, tzinfo=UTC)
    payload = result.model_dump_json()
    assert json.loads(payload)["evaluated_at"] == "2026-01-01T21:30:02.123456Z"
    restored = VerificationResult.model_validate_json(payload)
    assert restored == result
    assert restored.status is VerificationStatus.FAIL
    assert restored.evaluated_at.tzinfo is UTC
    with pytest.raises(ValidationError, match="frozen"):
        restored.status = VerificationStatus.PASS
    with pytest.raises(ValidationError, match="frozen"):
        restored.evidence_refs[0].description = "Changed"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("verification_id", "bad"),
        ("subject_id", "bad"),
        ("subject_kind", "Drawing.plan"),
        ("check_id", "closure"),
        ("schema_version", "1.0.1"),
        ("check_version", "2.4"),
        ("check_version", "02.4.1"),
        ("check_version", "-2.4.1"),
        ("check_version", "2.4.1+metadata"),
        ("status", "COMPLETED"),
        ("summary", ""),
        ("summary", "   "),
        ("summary", "x" * 2001),
        ("reason", "x" * 2001),
        ("evaluated_at", datetime(2026, 1, 2)),
        ("evaluated_at", "2026-01-02T01:00:02"),
        ("unknown", "extra"),
    ],
)
def test_invalid_verification_fields(verification_fields, field, value):
    data = verification_fields | {"status": "FAIL", "evidence_refs": [_evidence(_FIRST)]}
    with pytest.raises(ValidationError, match=field):
        VerificationResult(**(data | {field: value}))
