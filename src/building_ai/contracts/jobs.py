"""Job metadata and the allowed status transitions."""

from datetime import datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BeforeValidator, Field, PlainSerializer

from building_ai.foundation.time_utils import (
    from_utc_iso,
    normalize_utc_datetime,
    to_utc_iso,
)

from .elements import _CanonicalUUID, _QualifiedKind, _VersionedRecord

__all__ = ["JobRecord", "JobStatus", "can_transition"]


class JobStatus(StrEnum):
    """Operational status of a job."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


_TRANSITIONS = {
    JobStatus.PENDING: (JobStatus.RUNNING, JobStatus.CANCELLED),
    JobStatus.RUNNING: (JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED),
}


def can_transition(current: JobStatus, target: JobStatus) -> bool:
    """Check a requested transition without changing a record."""
    current_status = JobStatus(current)
    target_status = JobStatus(target)
    return target_status in _TRANSITIONS.get(current_status, ())


def _parse_utc_timestamp(value: object) -> datetime:
    if isinstance(value, str):
        return from_utc_iso(value)
    if isinstance(value, datetime):
        return normalize_utc_datetime(value)
    raise ValueError("Expected a timezone-aware datetime or ISO 8601 timestamp")


_UTCTimestamp = Annotated[
    datetime,
    BeforeValidator(_parse_utc_timestamp),
    PlainSerializer(to_utc_iso, when_used="json"),
]


class JobRecord(_VersionedRecord):
    """An immutable job description with declared task and model-call limits."""

    job_id: _CanonicalUUID
    project_id: _CanonicalUUID
    job_kind: _QualifiedKind
    status: JobStatus = JobStatus.PENDING
    created_at: _UTCTimestamp
    max_agent_tasks: Annotated[int, Field(strict=True, ge=1, le=32)]
    max_model_calls: Annotated[int, Field(strict=True, ge=0, le=100)]
