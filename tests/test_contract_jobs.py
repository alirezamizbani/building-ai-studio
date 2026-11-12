import json
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from building_ai.contracts.jobs import JobRecord, JobStatus, can_transition
from building_ai.foundation.identifiers import derive_uuid, new_uuid
from building_ai.foundation.versioning import CONTRACT_SCHEMA_VERSION

_ALLOWED = {
    ("PENDING", "RUNNING"),
    ("PENDING", "CANCELLED"),
    ("RUNNING", "COMPLETED"),
    ("RUNNING", "FAILED"),
    ("RUNNING", "CANCELLED"),
}


@pytest.mark.parametrize("current", list(JobStatus))
@pytest.mark.parametrize("target", list(JobStatus))
def test_transition_matrix(current, target):
    assert can_transition(current, target) is ((current.value, target.value) in _ALLOWED)


@pytest.mark.parametrize(("current", "target"), [("unknown", "RUNNING"), ("PENDING", "unknown")])
def test_invalid_status_is_rejected_by_transition_check(current, target):
    with pytest.raises(ValueError, match="JobStatus"):
        can_transition(current, target)


@pytest.fixture
def job_fields():
    project_id = new_uuid()
    return {
        "job_id": derive_uuid(project_id, "job", "first"),
        "project_id": project_id,
        "job_kind": "drawing.inspect_2",
        "created_at": "2026-01-02T01:00:02.123456+03:30",
        "max_agent_tasks": 1,
        "max_model_calls": 0,
    }


def test_job_defaults_to_pending_and_round_trips_utc(job_fields):
    record = JobRecord(**job_fields)
    assert record.status is JobStatus.PENDING
    assert record.schema_version == CONTRACT_SCHEMA_VERSION
    assert record.created_at.tzinfo is UTC
    assert record.created_at == datetime(2026, 1, 1, 21, 30, 2, 123456, tzinfo=UTC)
    payload = record.model_dump_json()
    assert json.loads(payload)["created_at"] == "2026-01-01T21:30:02.123456Z"
    restored = JobRecord.model_validate_json(payload)
    assert restored == record
    assert restored.job_id == job_fields["job_id"]
    assert restored.project_id == job_fields["project_id"]
    assert restored.created_at.tzinfo is UTC


def test_job_accepts_upper_limits_and_explicit_status(job_fields):
    record = JobRecord(
        **(job_fields | {"max_agent_tasks": 32, "max_model_calls": 100, "status": "RUNNING"})
    )
    assert record.status is JobStatus.RUNNING
    assert (record.max_agent_tasks, record.max_model_calls) == (32, 100)
    with pytest.raises(ValidationError, match="frozen"):
        record.status = JobStatus.COMPLETED


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("job_id", "bad"),
        ("project_id", "bad"),
        ("schema_version", "1.0.1"),
        ("job_kind", "Drawing.inspect"),
        ("job_kind", "drawing.inspect-now"),
        ("status", "UNKNOWN"),
        ("created_at", "2026-01-02T01:00:02"),
        ("created_at", datetime(2026, 1, 2)),
        ("max_agent_tasks", 0),
        ("max_agent_tasks", 33),
        ("max_agent_tasks", 2.0),
        ("max_agent_tasks", True),
        ("max_model_calls", -1),
        ("max_model_calls", 101),
        ("max_model_calls", "5"),
        ("max_model_calls", 2.5),
        ("unknown", "extra"),
    ],
)
def test_invalid_job_fields(job_fields, field, value):
    with pytest.raises(ValidationError, match=field):
        JobRecord(**(job_fields | {field: value}))
