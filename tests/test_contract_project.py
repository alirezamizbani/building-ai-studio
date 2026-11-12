import json
from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from building_ai.contracts import DesignCodeReference, ProjectSpec
from building_ai.foundation.identifiers import new_uuid
from building_ai.foundation.versioning import CONTRACT_SCHEMA_VERSION


@pytest.fixture
def project_data():
    return {
        "project_id": new_uuid(),
        "name": "Test building",
        "created_at": "2026-01-02T01:00:02.123456+03:30",
        "site": {
            "site_id": new_uuid(),
            "frame_id": new_uuid(),
            "boundary_kind": "RECTANGLE",
            "width_m": "12.12345678901234567890123456789",
            "length_m": "20.00",
        },
    }


def test_project_defaults_to_current_schema_and_leaves_unknowns_open(project_data):
    project = ProjectSpec(**project_data)
    assert project.schema_version == CONTRACT_SCHEMA_VERSION
    assert project.name == "Test building"
    assert project.occupancy_description is None
    assert project.storey_count is None
    assert project.design_code_references == ()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("project_id", "bad"),
        ("name", ""),
        ("name", "   "),
        ("storey_count", 0),
        ("storey_count", -1),
        ("storey_count", True),
        ("storey_count", 3.0),
        ("storey_count", "3"),
        ("schema_version", "1.0.1"),
        ("schema_version", "2.0.0"),
        ("created_at", "2026-01-02T01:00:02"),
        ("created_at", datetime(2026, 1, 2)),
        ("created_at", 1767315602),
        ("soil_class", "assumed"),
    ],
)
def test_rejects_invalid_project_fields(project_data, field, value):
    with pytest.raises(ValidationError):
        ProjectSpec(**(project_data | {field: value}))


@pytest.mark.parametrize(
    "reference",
    [
        {"code_id": "example", "jurisdiction": "Example region"},
        {"code_id": "example", "jurisdiction": " ", "edition": "2024"},
        {"code_id": "example", "jurisdiction": "Example region", "edition": 2024},
    ],
)
def test_rejects_incomplete_design_code_references(project_data, reference):
    with pytest.raises(ValidationError):
        ProjectSpec(**project_data, design_code_references=[reference])


def test_aware_datetime_is_normalized_to_utc(project_data):
    offset = timezone(timedelta(hours=3, minutes=30))
    created = datetime(2026, 1, 2, 1, 0, 2, 123456, tzinfo=offset)
    project = ProjectSpec(**(project_data | {"created_at": created}))
    assert project.created_at.tzinfo is UTC
    assert project.created_at == datetime(2026, 1, 1, 21, 30, 2, 123456, tzinfo=UTC)


def test_json_round_trip_preserves_identifiers_dimensions_and_utc(project_data):
    reference = DesignCodeReference(code_id="example", jurisdiction="Example region", edition="2024")
    project = ProjectSpec(**project_data, storey_count=3, design_code_references=[reference])
    payload = project.model_dump_json()
    data = json.loads(payload)
    assert data["created_at"] == "2026-01-01T21:30:02.123456Z"
    assert data["site"]["length_m"] == "20.00"
    assert data["site"]["width_m"] == project_data["site"]["width_m"]
    assert data["occupancy_description"] is None
    restored = ProjectSpec.model_validate_json(payload)
    assert restored == project
    assert restored.created_at.tzinfo is UTC
    assert restored.site.width_m == Decimal(project_data["site"]["width_m"])


@pytest.mark.parametrize("payload", ['{"name":', '{"unexpected": 1}', '[]'])
def test_project_rejects_invalid_json(payload):
    with pytest.raises(ValidationError):
        ProjectSpec.model_validate_json(payload)


def test_project_and_nested_models_are_immutable(project_data):
    reference = DesignCodeReference(code_id="example", jurisdiction="Example region", edition="2024")
    project = ProjectSpec(**project_data, design_code_references=[reference])
    assert project.design_code_references == (reference,)
    with pytest.raises(ValidationError, match="frozen"):
        project.name = "Changed"
    with pytest.raises(ValidationError, match="frozen"):
        project.site.length_m = Decimal(1)
    with pytest.raises(ValidationError, match="frozen"):
        project.design_code_references[0].edition = "Changed"
