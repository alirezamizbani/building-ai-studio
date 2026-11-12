"""References to evidence recorded by an independent check."""

from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    StrictStr,
    StringConstraints,
    field_validator,
)

from .artifacts import _SHA256_HEX
from .elements import _CanonicalUUID, _QualifiedKind

__all__ = ["EvidenceReference"]


class EvidenceReference(BaseModel):
    """Identify expected evidence without resolving or authenticating it."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    artifact_id: _CanonicalUUID
    sha256_hex: StrictStr
    evidence_kind: _QualifiedKind
    description: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=1000)]

    @field_validator("sha256_hex")
    @classmethod
    def _validate_sha256(cls, value: str) -> str:
        if _SHA256_HEX.fullmatch(value) is None:
            raise ValueError("SHA-256 must contain exactly 64 lowercase hexadecimal characters")
        return value

    @field_validator("description")
    @classmethod
    def _require_description(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Evidence description must not be blank")
        return value
