"""Immutable descriptions of assigned work and reported outcomes."""

from typing import Annotated, Literal

from pydantic import AfterValidator, Field, StringConstraints, field_validator

from .elements import _CanonicalUUID, _QualifiedKind, _VersionedRecord
from .jobs import _UTCTimestamp

__all__ = ["AgentResult", "AgentTask"]


def _require_nonblank(value: str) -> str:
    if not value.strip():
        raise ValueError("Text must not be blank")
    return value


_AgentText = Annotated[
    str,
    StringConstraints(strict=True, min_length=1, max_length=10_000),
    AfterValidator(_require_nonblank),
]


class AgentTask(_VersionedRecord):
    """Work assigned to a named role with a declared model-call limit."""

    task_id: _CanonicalUUID
    job_id: _CanonicalUUID
    agent_role: _QualifiedKind
    instruction: _AgentText
    max_model_calls: Annotated[int, Field(strict=True, ge=0, le=20)]


class AgentResult(_VersionedRecord):
    """An operational outcome and references to its reported outputs."""

    task_id: _CanonicalUUID
    outcome: Literal["SUCCEEDED", "FAILED", "BLOCKED"]
    summary: _AgentText
    output_artifact_ids: tuple[_CanonicalUUID, ...] = ()
    completed_at: _UTCTimestamp

    @field_validator("output_artifact_ids")
    @classmethod
    def _sort_unique_artifacts(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if len(value) != len(set(value)):
            raise ValueError("Duplicate output artifact IDs are not allowed")
        return tuple(sorted(value))
