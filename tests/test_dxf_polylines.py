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
_FIXTURE = _ROOT / "gateway/fixtures/rectangle-r2000.dxf"


def _drawing(points, *, closed=True, **attrs):
    drawing = ezdxf.new("R2000", units=0)
    drawing.modelspace().add_lwpolyline(points, format="xyb", close=closed, dxfattribs=attrs)
    stream = StringIO()
    drawing.write(stream)
    return stream.getvalue().encode()


def test_fixture_closed_and_open_geometry():
    assert ezdxf.read(StringIO(_FIXTURE.read_text())).dxfversion == "AC1015"
    result = inspect_dxf_bytes(_FIXTURE.read_bytes())
    assert result["line_count"] == 0
    assert result["bounding_box"] is None
    assert result["drawing_units"]["status"] == "UNKNOWN"
    assert result["unsupported_entity_counts"] == {}
    assert result["preview_bounding_box"] == {"min": [-2, -1], "max": [4, 3]}
    closed, opened = result["polylines"]
    assert closed["status"] == "VALID_CLOSED"
    assert closed["handle"] == "20"
    assert closed["layer"] == "0"
    assert closed["vertex_count"] == 4
    assert closed["area"] == 12
    assert closed["perimeter"] == 14
    assert closed["segment_lengths"] == [4, 3, 4, 3]
    assert opened["status"] == "VALID_OPEN"
    assert opened["length"] == 7
    assert opened["area"] is opened["perimeter"] is None


@pytest.mark.parametrize("reverse", [False, True])
def test_concave_area_in_both_directions(reverse):
    points = [(0, 0), (4, 0), (4, 3), (2, 1), (0, 3)]
    if reverse:
        points.reverse()
    record = inspect_dxf_bytes(_drawing(points))["polylines"][0]
    assert record["status"] == "VALID_CLOSED"
    assert record["area"] == 8


@pytest.mark.parametrize("points", [
    [(0, 0), (2, 2), (0, 2), (2, 0)],
    [(0, 0), (1, 0), (2, 0)],
    [(0, 0), (1, 0), (1, 0), (0, 1)],
])
def test_invalid_closed_rings(points):
    record = inspect_dxf_bytes(_drawing(points))["polylines"][0]
    assert record["status"] == "INVALID"
    assert record["reason"]
    assert record["area"] is record["perimeter"] is None


@pytest.mark.parametrize(("points", "attributes", "reason"), [
    ([(0, 0, 1), (2, 0), (0, 1)], {}, "arc_bulge"),
    ([(0, 0), (2, 0), (0, 1)], {"elevation": 2}, "nonstandard_plane"),
    ([(0, 0), (2, 0), (0, 1)], {"extrusion": (0, 1, 0)}, "nonstandard_plane"),
])
def test_unsupported_geometry_has_no_chord_measurement(points, attributes, reason):
    record = inspect_dxf_bytes(_drawing(points, **attributes))["polylines"][0]
    assert record["status"] == "UNSUPPORTED"
    assert record["reason"] == reason
    assert not record["previewable"]
    assert record["segment_lengths"] is record["length"] is record["area"] is None


def test_ring_computation_limit():
    points = [(x, x * x) for x in range(257)]
    record = inspect_dxf_bytes(_drawing(points))["polylines"][0]
    assert record["reason"] == "intersection_check_limit"
    assert record["area"] is record["perimeter"] is None


@pytest.mark.parametrize("value", [b"nan", b"inf"])
def test_nonfinite_vertices_are_rejected(value):
    data = _FIXTURE.read_bytes().replace(b"10\n4\n", b"10\n" + value + b"\n", 1)
    with pytest.raises(ValueError):
        inspect_dxf_bytes(data)


def test_broken_dxf_is_rejected():
    with pytest.raises(ValueError, match="DXF"):
        inspect_dxf_bytes(b"broken")


def test_existing_line_report_and_linked_manifest(tmp_path):
    old = inspect_dxf_bytes((_FIXTURE.parent / "multi-line.dxf").read_bytes())
    assert old["line_count"] == 2
    assert old["total_line_length"] == 17
    assert old["bounding_box"] == {"min": [0, 0, 0], "max": [3, 4, 12]}
    assert old["polylines"] == []
    result = subprocess.run(
        [
            sys.executable, "-m", "gateway.dxf_file_job", "--input-dir", str(_FIXTURE.parent),
            "--filename", _FIXTURE.name, "--output-dir", str(tmp_path),
        ],
        cwd=_ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    report = (tmp_path / "dxf-analysis.json").read_bytes()
    source = ArtifactManifest.model_validate_json((tmp_path / "dxf-input-manifest.json").read_bytes())
    output = ArtifactManifest.model_validate_json(
        (tmp_path / "dxf-analysis-manifest.json").read_bytes()
    )
    assert artifact_matches_content(source, _FIXTURE.read_bytes())
    assert artifact_matches_content(output, report)
    assert json.loads(report)["source_artifact"] == source.model_dump(mode="json")
    assert output.source_artifact_ids == (source.artifact_id,)
