import json
from datetime import UTC, datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from building_ai.contracts.agents import AgentResult, AgentTask
from building_ai.foundation.identifiers import derive_uuid, new_uuid
from building_ai.foundation.versioning import CONTRACT_SCHEMA_VERSION

_FIRST = "10000000-0000-4000-8000-000000000001"
_SECOND = "20000000-0000-4000-8000-000000000002"


@pytest.fixture
def task_fields():
    job_id = new_uuid()
    return {
        "task_id": derive_uuid(job_id, "task", "first"),
        "job_id": job_id,
        "agent_role": "future.reader_2",
        "instruction": " Read the supplied plan. ",
        "max_model_calls": 0,
    }


@pytest.fixture
def result_fields():
    return {
        "task_id": new_uuid(),
        "outcome": "SUCCEEDED",
        "summary": "Read the plan.",
        "completed_at": datetime(
            2026, 1, 2, 1, 0, 2, 123456, tzinfo=timezone(timedelta(hours=3, minutes=30))
        ),
    }


def test_task_round_trip_preserves_text_and_is_frozen(task_fields):
    task = AgentTask(**task_fields)
    assert task.schema_version == CONTRACT_SCHEMA_VERSION
    restored = AgentTask.model_validate_json(task.model_dump_json())
    assert restored == task
    assert restored.instruction == task_fields["instruction"]
    assert restored.task_id == task_fields["task_id"]
    assert restored.job_id == task_fields["job_id"]
    with pytest.raises(ValidationError, match="frozen"):
        restored.max_model_calls = 1


def test_task_accepts_inclusive_upper_limits(task_fields):
    task = AgentTask(**(task_fields | {"instruction": "x" * 10_000, "max_model_calls": 20}))
    assert len(task.instruction) == 10_000
    assert task.max_model_calls == 20


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("task_id", "bad"),
        ("job_id", "bad"),
        ("schema_version", "2.0.0"),
        ("agent_role", "reader"),
        ("agent_role", "drawing.Reader"),
        ("agent_role", "drawing.read-now"),
        ("instruction", ""),
        ("instruction", "   "),
        ("instruction", "x" * 10_001),
        ("max_model_calls", -1),
        ("max_model_calls", 21),
        ("max_model_calls", 1.5),
        ("max_model_calls", True),
        ("unknown", "extra"),
    ],
)
def test_invalid_task_fields(task_fields, field, value):
    with pytest.raises(ValidationError, match=field):
        AgentTask(**(task_fields | {field: value}))


@pytest.mark.parametrize("outcome", ["SUCCEEDED", "FAILED", "BLOCKED"])
def test_result_accepts_operational_outcomes_without_artifacts(result_fields, outcome):
    result = AgentResult(**(result_fields | {"outcome": outcome}))
    assert result.outcome == outcome
    assert result.output_artifact_ids == ()
    assert result.schema_version == CONTRACT_SCHEMA_VERSION


def test_result_round_trip_preserves_order_time_and_identity(result_fields):
    result = AgentResult(**result_fields, output_artifact_ids=[_SECOND, _FIRST])
    assert result.output_artifact_ids == (_FIRST, _SECOND)
    assert result.completed_at.tzinfo is UTC
    assert result.completed_at == datetime(2026, 1, 1, 21, 30, 2, 123456, tzinfo=UTC)
    payload = result.model_dump_json()
    serialized = json.loads(payload)
    assert serialized["output_artifact_ids"] == [_FIRST, _SECOND]
    assert serialized["completed_at"] == "2026-01-01T21:30:02.123456Z"
    restored = AgentResult.model_validate_json(payload)
    assert restored == result
    assert restored.task_id == result_fields["task_id"]
    assert restored.completed_at.tzinfo is UTC
    with pytest.raises(ValidationError, match="frozen"):
        restored.summary = "Changed"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("task_id", "bad"),
        ("schema_version", "1.0.1"),
        ("outcome", "PASS"),
        ("summary", ""),
        ("summary", "  "),
        ("summary", "x" * 10_001),
        ("output_artifact_ids", [_FIRST, _FIRST]),
        ("output_artifact_ids", ["bad"]),
        ("completed_at", "2026-01-02T01:00:02"),
        ("completed_at", datetime(2026, 1, 2)),
        ("unknown", "extra"),
    ],
)
def test_invalid_result_fields(result_fields, field, value):
    with pytest.raises(ValidationError, match=field):
        AgentResult(**(result_fields | {field: value}))
