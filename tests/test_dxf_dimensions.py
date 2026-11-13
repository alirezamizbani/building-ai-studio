import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

import pytest

from building_ai.contracts.artifacts import ArtifactManifest, artifact_matches_content
from building_ai.drawing.extract_dimensions import extract_dxf_dimensions_bytes

_ROOT = Path(__file__).resolve().parents[1]
_FIXTURE = _ROOT / "gateway/fixtures/dimensions-r2000.dxf"


@pytest.fixture
def report():
    return extract_dxf_dimensions_bytes(_FIXTURE.read_bytes())


@pytest.mark.parametrize(("handle", "kind", "value"), [
    ("40", "ALIGNED", 5), ("41", "ROTATED", 4), ("43", "LINEAR", 3),
])
def test_definition_measurements(report, handle, kind, value):
    row = next(item for item in report["dimensions"] if item["source_handle"] == handle)
    assert row["dimension_type"] == kind
    assert row["geometry_measurement"] == pytest.approx(value)
    assert row["measurement_status"] == "MEASURED"
    assert row["measurement_unit_basis"] == "RAW_DRAWING_UNITS"
    assert row["definition_points"]["defpoint3"] == {"coordinate_system": "WCS", "xyz": [3, 4, 0]}
    assert row["definition_points"]["text_midpoint"]["coordinate_system"] == "OCS"
    assert row["dimension_flags"] == 32


@pytest.mark.parametrize(("handle", "raw", "mode", "status"), [
    ("40", "<>", "AUTOMATIC", "NOT_EVALUATED"),
    ("42", "999", "MANUAL_OVERRIDE", "TEXT_OVERRIDE_REVIEW_REQUIRED"),
    ("43", " ", "HIDDEN", "NOT_EVALUATED"),
])
def test_display_is_separate(report, handle, raw, mode, status):
    row = next(item for item in report["dimensions"] if item["source_handle"] == handle)
    assert row["raw_dimension_text"] == raw
    assert row["dimension_text_mode"] == mode
    assert row["display_value_status"] == status
    assert row["dimstyle_name"] == "Standard"
    assert "entity_overrides" in row["display_settings"]
    if handle == "42":
        assert row["geometry_measurement"] == 5
        assert row["review_reason"] == "explicit_dimension_text_override"


def test_coverage_and_provenance(report):
    rows = {row["source_handle"]: row for row in report["dimensions"]}
    assert set(rows) == {f"4{index}" for index in range(8)}
    assert rows["40"]["layout_type"] == "MODELSPACE"
    assert rows["45"]["layout_type"] == "PAPERSPACE"
    assert rows["40"]["layout"] != rows["45"]["layout"]
    assert rows["44"]["dimension_type"] == "RADIUS"
    assert rows["44"]["measurement_status"] == "UNSUPPORTED"
    assert rows["44"]["geometry_measurement"] is None
    assert rows["46"]["review_reason"] == "missing_definition_points"
    assert rows["47"]["review_reason"] == "dimensional_constraint"
    assert report["drawing_units"] == {"status": "UNKNOWN", "insunits_code": None}
    assert "dimensions_in_block_definitions_not_expanded" in report["coverage_limitations"]
    assert all(row["sha256_hex"] == sha256(_FIXTURE.read_bytes()).hexdigest() for row in rows.values())


def test_nonfinite_point_is_reported():
    data = _FIXTURE.read_bytes().replace(b"14\n3\n24\n4\n", b"14\nnan\n24\n4\n")
    report = extract_dxf_dimensions_bytes(data)
    row = next(item for item in report["dimensions"] if item["source_handle"] == "40")
    assert row["geometry_measurement"] is None
    assert row["review_reason"] == "nonfinite_geometry"
    json.dumps(report, allow_nan=False)


def test_invalid_file_rejected():
    with pytest.raises(ValueError):
        extract_dxf_dimensions_bytes(b"invalid")


def test_cli_manifests_and_no_overwrite(tmp_path):
    command = [
        sys.executable, "-m", "gateway.dxf_dimension_job", "--input-dir", str(_FIXTURE.parent),
        "--filename", _FIXTURE.name, "--output-dir", str(tmp_path),
    ]
    subprocess.run(command, cwd=_ROOT, check=True, timeout=30)
    source = ArtifactManifest.model_validate_json((tmp_path / "dxf-input-manifest.json").read_bytes())
    manifest = ArtifactManifest.model_validate_json((tmp_path / "dxf-dimensions-manifest.json").read_bytes())
    output = tmp_path / "dxf-dimensions.json"
    report_bytes = output.read_bytes()
    assert manifest.source_artifact_ids == (source.artifact_id,)
    assert artifact_matches_content(source, _FIXTURE.read_bytes())
    assert artifact_matches_content(manifest, report_bytes)
    assert not artifact_matches_content(manifest, report_bytes + b"x")
    assert subprocess.run(command, cwd=_ROOT, check=False, timeout=30).returncode != 0
    assert output.read_bytes() == report_bytes
