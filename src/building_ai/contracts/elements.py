"""Stable element identities and directed relations."""

import re
from typing import Annotated, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    StrictStr,
    field_validator,
    model_validator,
)

from building_ai.foundation.identifiers import normalize_uuid
from building_ai.foundation.versioning import CONTRACT_SCHEMA_VERSION

__all__ = ["ElementRecord", "RelationRecord"]

_CanonicalUUID = Annotated[StrictStr, AfterValidator(normalize_uuid)]
_KIND_PATTERN = re.compile(r"[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*")


def _validate_kind(value: str) -> str:
    if _KIND_PATTERN.fullmatch(value) is None:
        raise ValueError("Kind must use the namespace.name format with lowercase ASCII letters")
    return value


_QualifiedKind = Annotated[StrictStr, AfterValidator(_validate_kind)]


class _VersionedRecord(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: StrictStr = CONTRACT_SCHEMA_VERSION

    @field_validator("schema_version")
    @classmethod
    def _require_current_schema(cls, value: str) -> str:
        if value != CONTRACT_SCHEMA_VERSION:
            raise ValueError(f"Records require schema version {CONTRACT_SCHEMA_VERSION}")
        return value


class ElementRecord(_VersionedRecord):
    """An element with optional geometry and ordered provenance references."""

    element_id: _CanonicalUUID
    element_kind: _QualifiedKind
    geometry_ref: _CanonicalUUID | None = None
    source_artifact_ids: tuple[_CanonicalUUID, ...] = ()

    @field_validator("source_artifact_ids")
    @classmethod
    def _sort_unique_sources(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if len(value) != len(set(value)):
            raise ValueError("Duplicate source artifact IDs are not allowed")
        return tuple(sorted(value))


class RelationRecord(_VersionedRecord):
    """A directed relation between two distinct element IDs."""

    relation_id: _CanonicalUUID
    relation_kind: _QualifiedKind
    source_element_id: _CanonicalUUID
    target_element_id: _CanonicalUUID

    @model_validator(mode="after")
    def _validate_endpoints(self) -> Self:
        if self.source_element_id == self.target_element_id:
            raise ValueError("Relation source and target must be different elements")
        return self
