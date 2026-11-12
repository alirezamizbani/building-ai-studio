"""Recorded verification outcomes and their structural evidence requirements."""

from enum import StrEnum
from typing import Annotated, Self

from pydantic import StrictStr, StringConstraints, field_validator, model_validator

from building_ai.foundation.versioning import parse_schema_version

from .elements import _CanonicalUUID, _QualifiedKind, _VersionedRecord
from .evidence import EvidenceReference
from .jobs import _UTCTimestamp

__all__ = ["VerificationResult", "VerificationStatus"]


class VerificationStatus(StrEnum):
    """Status explicitly reported by a verification check."""

    PASS = "PASS"
    FAIL = "FAIL"
    BLOCKED = "BLOCKED"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class VerificationResult(_VersionedRecord):
    """An immutable record of one check against a subject."""

    verification_id: _CanonicalUUID
    subject_id: _CanonicalUUID
    subject_kind: _QualifiedKind
    check_id: _QualifiedKind
    check_version: StrictStr
    status: VerificationStatus
    summary: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=2000)]
    reason: Annotated[str, StringConstraints(strict=True, max_length=2000)] | None = None
    evidence_refs: tuple[EvidenceReference, ...] = ()
    evaluated_at: _UTCTimestamp

    @field_validator("check_version")
    @classmethod
    def _validate_check_version(cls, value: str) -> str:
        parse_schema_version(value)
        return value

    @field_validator("summary")
    @classmethod
    def _require_summary(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Verification summary must not be blank")
        return value

    @field_validator("evidence_refs")
    @classmethod
    def _order_evidence(cls, value: tuple[EvidenceReference, ...]) -> tuple[EvidenceReference, ...]:
        if len({reference.artifact_id for reference in value}) != len(value):
            raise ValueError("Duplicate evidence artifact IDs are not allowed")
        return tuple(sorted(value, key=lambda reference: reference.artifact_id))

    @model_validator(mode="after")
    def _validate_outcome_requirements(self) -> Self:
        if self.status in (VerificationStatus.PASS, VerificationStatus.FAIL):
            if not self.evidence_refs:
                raise ValueError(f"{self.status} requires at least one evidence reference")
        elif self.reason is None or not self.reason.strip():
            raise ValueError(f"{self.status} requires a nonblank reason")
        return self
