from datetime import UTC, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from building_ai.contracts.agents import AgentResult, AgentTask
from building_ai.contracts.artifacts import (
    ArtifactManifest,
    artifact_matches_content,
    sha256_bytes,
)
from building_ai.contracts.evidence import EvidenceReference
from building_ai.contracts.jobs import JobRecord
from building_ai.contracts.project import ProjectSpec
from building_ai.contracts.site import SiteSpec
from building_ai.contracts.verification import VerificationResult, VerificationStatus
from building_ai.foundation.identifiers import new_uuid
from building_ai.foundation.versioning import CONTRACT_SCHEMA_VERSION

_TIME = "2026-01-02T01:00:02.123456+03:30"
_UTC_TIME = datetime(2026, 1, 1, 21, 30, 2, 123456, tzinfo=UTC)
_WIDTH = "12.123456789012345678901234567890"
_CONTENT = b"synthetic check fixture"


@pytest.fixture
def records():
    project = ProjectSpec(
        project_id=new_uuid(),
        name="Synthetic contract fixture",
        created_at=_TIME,
        site=SiteSpec(
            site_id=new_uuid(),
            frame_id=new_uuid(),
            boundary_kind="RECTANGLE",
            width_m=_WIDTH,
            length_m="20.00",
        ),
    )
    job = JobRecord(
        job_id=new_uuid(),
        project_id=project.project_id,
        job_kind="drawing.inspect",
        status="COMPLETED",
        created_at=_TIME,
        max_agent_tasks=1,
        max_model_calls=0,
    )
    task = AgentTask(
        task_id=new_uuid(),
        job_id=job.job_id,
        agent_role="drawing.reader",
        instruction="Read a synthetic fixture.",
        max_model_calls=0,
    )
    artifact = ArtifactManifest(
        artifact_id=new_uuid(),
        project_id=project.project_id,
        job_id=job.job_id,
        producer_task_id=task.task_id,
        filename="fixture.txt",
        media_type="text/plain",
        storage_key="checks/fixture.txt",
        size_bytes=len(_CONTENT),
        sha256_hex=sha256_bytes(_CONTENT),
        created_at=_TIME,
        source_artifact_ids=[new_uuid(), new_uuid()],
    )
    result = AgentResult(
        task_id=task.task_id,
        outcome="SUCCEEDED",
        summary="Synthetic work finished.",
        output_artifact_ids=[artifact.artifact_id],
        completed_at=_TIME,
    )
    verification = VerificationResult(
        verification_id=new_uuid(),
        subject_id=project.project_id,
        subject_kind="building.project",
        check_id="geometry.fixture",
        check_version="2.0.1",
        status=VerificationStatus.FAIL,
        summary="Synthetic independent check outcome.",
        evidence_refs=[
            EvidenceReference(
                artifact_id=artifact.artifact_id,
                sha256_hex=artifact.sha256_hex,
                evidence_kind="calculation.report",
                description="Synthetic evidence fixture.",
            )
        ],
        evaluated_at=_TIME,
    )
    return project, job, task, artifact, result, verification


def test_foundation_round_trip_preserves_provenance_time_and_decimal(records):
    restored = tuple(type(record).model_validate_json(record.model_dump_json()) for record in records)
    assert restored == records
    assert {record.schema_version for record in restored} == {CONTRACT_SCHEMA_VERSION}
    project, job, task, artifact, result, verification = restored
    assert project.site.width_m.as_tuple() == Decimal(_WIDTH).as_tuple()
    assert project.site.length_m.as_tuple() == Decimal("20.00").as_tuple()
    for timestamp in (
        project.created_at, job.created_at, artifact.created_at, result.completed_at,
        verification.evaluated_at,
    ):
        assert timestamp == _UTC_TIME
        assert timestamp.tzinfo is UTC
    assert job.project_id == artifact.project_id == verification.subject_id == project.project_id
    assert task.job_id == artifact.job_id == job.job_id
    assert result.task_id == artifact.producer_task_id == task.task_id
    assert result.output_artifact_ids == (artifact.artifact_id,)
    assert artifact.source_artifact_ids == records[3].source_artifact_ids
    assert len(artifact.source_artifact_ids) == 2
    evidence = verification.evidence_refs[0]
    assert evidence.artifact_id == artifact.artifact_id
    assert evidence.sha256_hex == artifact.sha256_hex
    assert artifact_matches_content(artifact, _CONTENT)


def test_operational_success_does_not_determine_verification(records):
    result, verification = records[-2:]
    assert result.outcome == "SUCCEEDED"
    assert verification.status is VerificationStatus.FAIL
    with pytest.raises(ValidationError, match="status"):
        data = verification.model_dump(exclude={"status"})
        VerificationResult.model_validate(data)


def test_all_versioned_records_reject_incompatible_schema_versions(records):
    for record in records:
        with pytest.raises(ValidationError, match="schema_version"):
            type(record).model_validate(record.model_dump() | {"schema_version": "2.0.0"})


@pytest.mark.parametrize(
    ("index", "field", "value"),
    [
        (0, "site", {"boundary_kind": "RECTANGLE", "width_m": 12.0}),
        (1, "max_agent_tasks", 0),
        (2, "agent_role", "unknown"),
        (3, "storage_key", "../fixture.txt"),
        (4, "output_artifact_ids", ["bad"]),
        (5, "evidence_refs", ()),
    ],
)
def test_main_contracts_reject_invalid_data(records, index, field, value):
    record = records[index]
    with pytest.raises(ValidationError):
        type(record).model_validate(record.model_dump() | {field: value})
