import json
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from building_ai.contracts.artifacts import ArtifactManifest, sha256_bytes
from building_ai.foundation.identifiers import derive_uuid, new_uuid
from building_ai.foundation.versioning import CONTRACT_SCHEMA_VERSION

_FIRST = "10000000-0000-4000-8000-000000000001"
_SECOND = "20000000-0000-4000-8000-000000000002"


@pytest.fixture
def manifest_fields():
    project_id = new_uuid()
    data = b"0\nSECTION\n2\nENTITIES\n0\nENDSEC\n0\nEOF\n"
    return {
        "artifact_id": derive_uuid(project_id, "drawing", "floor-plan"),
        "project_id": project_id,
        "filename": "floor-plan.dxf",
        "media_type": "image/vnd.dxf",
        "storage_key": "project/input/floor-plan.dxf",
        "size_bytes": len(data),
        "sha256_hex": sha256_bytes(data),
        "created_at": "2026-01-02T01:00:02.123456+03:30",
    }


def test_manifest_defaults_and_utc(manifest_fields):
    manifest = ArtifactManifest(**manifest_fields)
    assert manifest.schema_version == CONTRACT_SCHEMA_VERSION
    assert manifest.job_id is manifest.producer_task_id is None
    assert manifest.source_artifact_ids == ()
    assert manifest.created_at.tzinfo is UTC
    assert manifest.created_at == datetime(2026, 1, 1, 21, 30, 2, 123456, tzinfo=UTC)


def test_json_round_trip_preserves_identity_hash_time_and_order(manifest_fields):
    provenance = {"job_id": new_uuid(), "producer_task_id": new_uuid()}
    manifest = ArtifactManifest(
        **manifest_fields, **provenance, source_artifact_ids=[_SECOND, _FIRST]
    )
    reversed_manifest = ArtifactManifest(
        **manifest_fields, **provenance, source_artifact_ids=[_FIRST, _SECOND]
    )
    payload = manifest.model_dump_json()
    assert payload == reversed_manifest.model_dump_json()
    fields = json.loads(payload)
    assert fields["source_artifact_ids"] == [_FIRST, _SECOND]
    assert fields["sha256_hex"] == manifest_fields["sha256_hex"]
    assert fields["created_at"] == "2026-01-01T21:30:02.123456Z"
    restored = ArtifactManifest.model_validate_json(payload)
    assert restored == manifest
    assert restored.created_at.tzinfo is UTC
    with pytest.raises(ValidationError, match="frozen"):
        restored.filename = "replacement.dxf"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("artifact_id", "bad"),
        ("project_id", "bad"),
        ("job_id", "bad"),
        ("producer_task_id", "bad"),
        ("source_artifact_ids", ["bad"]),
        ("schema_version", "1.0.1"),
        ("size_bytes", -1),
        ("size_bytes", 1.0),
        ("size_bytes", True),
        ("size_bytes", "1"),
        ("sha256_hex", "0" * 63),
        ("sha256_hex", "A" * 64),
        ("sha256_hex", "g" * 64),
        ("sha256_hex", "0" * 64 + "\n"),
        ("created_at", datetime(2026, 1, 2)),
        ("created_at", "2026-01-02T01:00:02"),
        ("media_type", "image"),
        ("media_type", "image/*"),
        ("media_type", "text/plain; charset=utf-8"),
        ("media_type", "image/vnd dxf"),
        ("access_token", "unexpected-field"),
    ],
)
def test_invalid_metadata_is_rejected(manifest_fields, field, value):
    with pytest.raises(ValidationError, match=field):
        ArtifactManifest(**(manifest_fields | {field: value}))


@pytest.mark.parametrize("filename", ["", "  ", ".", "..", "a/b", "a\\b", "C:plan", "a\nb", "a\x7fb"])
def test_invalid_filename_is_rejected(manifest_fields, filename):
    with pytest.raises(ValidationError, match="filename"):
        ArtifactManifest(**(manifest_fields | {"filename": filename}))


@pytest.mark.parametrize(
    "storage_key",
    [
        "",
        "/plans/a.dxf",
        "plans/../a.dxf",
        "./a.dxf",
        "plans//a.dxf",
        "plans/a.dxf/",
        "C:/plans/a.dxf",
        "plans\\a.dxf",
        "https://example.test/a.dxf",
        "plans/a.dxf?signature=value",
        "plans/%2e%2e/a.dxf",
    ],
)
def test_invalid_storage_key_is_rejected(manifest_fields, storage_key):
    with pytest.raises(ValidationError, match="storage_key"):
        ArtifactManifest(**(manifest_fields | {"storage_key": storage_key}))


def test_provenance_rejects_duplicates_self_reference_and_missing_job(manifest_fields):
    with pytest.raises(ValidationError, match="Duplicate"):
        ArtifactManifest(**manifest_fields, source_artifact_ids=[_FIRST, _FIRST])
    with pytest.raises(ValidationError, match="itself"):
        ArtifactManifest(**manifest_fields, source_artifact_ids=[manifest_fields["artifact_id"]])
    with pytest.raises(ValidationError, match="producer_task_id requires job_id"):
        ArtifactManifest(**manifest_fields, producer_task_id=new_uuid())
