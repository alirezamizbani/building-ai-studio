import json
import subprocess
import sys
from io import StringIO
from pathlib import Path

import ezdxf
import pytest

from building_ai.contracts.artifacts import ArtifactManifest, artifact_matches_content
from building_ai.drawing.inspect_dxf import inspect_dxf_bytes

_ROOT = Path(__file__).resolve().parents[1]
_FIXTURE = _ROOT / "gateway" / "fixtures" / "smoke.dxf"


def _drawing_bytes(drawing):
    stream = StringIO()
    drawing.write(stream)
    return stream.getvalue().encode("utf-8")


def test_pinned_fixture_geometry_and_unknown_units():
    result = inspect_dxf_bytes(_FIXTURE.read_bytes())
    assert result["modelspace_entity_count"] == result["line_count"] == 1
    assert result["lines_by_layer"] == {"0": 1}
    assert result["lines"] == [{
        "handle": None, "layer": "0", "start": [0.0, 0.0, 0.0],
        "end": [1.0, 0.0, 0.0], "length": 1.0,
    }]
    assert result["total_line_length"] == 1.0
    assert result["bounding_box"] == {"min": [0.0, 0.0, 0.0], "max": [1.0, 0.0, 0.0]}
    assert result["unsupported_entity_counts"] == {}
    assert result["drawing_units"] == {
        "status": "UNKNOWN", "insunits_code": None, "length_basis": "RAW_DRAWING_UNITS",
    }
    assert "meter" not in json.dumps(result).lower()
    assert result["numeric_precision"] == "binary64_float"


def test_multiple_layers_diagonal_unsupported_and_paperspace():
    drawing = ezdxf.new("R2010", units=4)
    drawing.layers.new("A")
    drawing.layers.new("B")
    modelspace = drawing.modelspace()
    diagonal = modelspace.add_line((0, 0, 0), (2, 3, 6), dxfattribs={"layer": "A"})
    modelspace.add_line((-1, -2, -3), (0, -2, -3), dxfattribs={"layer": "B"})
    modelspace.add_line((4, 1, 0), (4, 1, 2), dxfattribs={"layer": "A"})
    modelspace.add_circle((100, 100, 0), 100)
    modelspace.add_point((50, 50, 50))
    drawing.paperspace().add_line((0, 0, 0), (500, 500, 0))

    result = inspect_dxf_bytes(_drawing_bytes(drawing))
    assert result["modelspace_entity_count"] == 5
    assert result["line_count"] == 3
    assert result["lines_by_layer"] == {"A": 2, "B": 1}
    assert result["lines"][0]["handle"] == diagonal.dxf.handle
    assert [line["length"] for line in result["lines"]] == [7.0, 1.0, 2.0]
    assert result["total_line_length"] == 10.0
    assert result["bounding_box"] == {"min": [-1.0, -2.0, -3.0], "max": [4.0, 3.0, 6.0]}
    assert result["unsupported_entity_counts"] == {"CIRCLE": 1, "POINT": 1}
    assert result["drawing_units"] == {
        "status": "DECLARED", "insunits_code": 4, "length_basis": "RAW_DRAWING_UNITS",
    }


def test_drawing_without_lines_has_no_bounding_box():
    drawing = ezdxf.new("R2010", units=0)
    drawing.modelspace().add_point((1, 2, 3))
    result = inspect_dxf_bytes(_drawing_bytes(drawing))
    assert result["modelspace_entity_count"] == 1
    assert result["line_count"] == 0
    assert result["lines"] == []
    assert result["total_line_length"] == 0
    assert result["bounding_box"] is None
    assert result["unsupported_entity_counts"] == {"POINT": 1}


@pytest.mark.parametrize("data", [b"", b"not a drawing", b"0\nSECTION\n2\nENTITIES\n0\nEOF\n"])
def test_rejects_broken_dxf(data):
    with pytest.raises(ValueError, match="DXF"):
        inspect_dxf_bytes(data)


def test_rejects_truncated_fixture():
    with pytest.raises(ValueError, match="DXF"):
        inspect_dxf_bytes(_FIXTURE.read_bytes().removesuffix(b"0\nEOF\n"))


@pytest.mark.parametrize("coordinate", [b"nan", b"inf", b"-inf", b"garbage"])
def test_rejects_nonfinite_or_invalid_line_coordinate(coordinate):
    data = _FIXTURE.read_bytes().replace(b"11\n1.0\n", b"11\n" + coordinate + b"\n")
    with pytest.raises(ValueError, match="finite|DXF"):
        inspect_dxf_bytes(data)


def test_cli_writes_report_and_manifest_and_tampering_fails(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "gateway.dxf_inspection_job", "--output-dir", str(tmp_path)],
        cwd=_ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    report = (tmp_path / "dxf-analysis.json").read_bytes()
    manifest = ArtifactManifest.model_validate_json(
        (tmp_path / "dxf-analysis-manifest.json").read_bytes()
    )
    payload = json.loads(report)
    source = ArtifactManifest.model_validate(payload["source_artifact"])
    assert payload["status"] == "DXF_ANALYSIS_OK"
    assert payload["analysis"] == inspect_dxf_bytes(_FIXTURE.read_bytes())
    assert manifest.filename == "dxf-analysis.json"
    assert manifest.source_artifact_ids == (source.artifact_id,)
    assert artifact_matches_content(source, _FIXTURE.read_bytes())
    assert artifact_matches_content(manifest, report)
    changed = report.replace(b"DXF_ANALYSIS_OK", b"DXF_ANALYSIS_NO", 1)
    assert changed != report and len(changed) == len(report)
    assert not artifact_matches_content(manifest, changed)
