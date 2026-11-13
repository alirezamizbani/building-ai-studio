import subprocess
import sys
from pathlib import Path

import pytest

from building_ai.contracts.artifacts import ArtifactManifest, artifact_matches_content
from building_ai.drawing.crosscheck_dimensions import crosscheck_dimension_lines_bytes

_ROOT = Path(__file__).resolve().parents[1]
_FIXTURE = _ROOT / "gateway/fixtures/dimension-line-crosscheck-r2000.dxf"


def _check(data=None, **kwargs):
    tolerances = {"association_tolerance": 0.05, "measurement_tolerance": 0.005}
    return crosscheck_dimension_lines_bytes(
        _FIXTURE.read_bytes() if data is None else data, **(tolerances | kwargs),
    )


@pytest.mark.parametrize(("layer", "status", "count"), [
    ("match", "CANDIDATE_CONSISTENT", 1),
    ("manual", "CANDIDATE_CONSISTENT", 1),
    ("discrepancy", "CANDIDATE_DISCREPANCY", 1),
    ("ambiguous", "MULTIPLE_CANDIDATES", 2),
    ("unmatched", "NO_CANDIDATE", 0),
    ("rotated", "NOT_EVALUATED", 0),
    ("paper_dimension", "NOT_EVALUATED", 0),
])
def test_fixture_cases(layer, status, count):
    report = _check()
    row = next(item for item in report["findings"] if item["dimension"]["layer"] == layer)
    assert row["status"] == status
    assert len(row["candidates"]) == count
    assert report["drawing_units"]["status"] == "UNKNOWN"
    if layer == "manual":
        assert row["dimension"]["raw_dimension_text"] == "999"
        assert row["dimension"]["display_value_status"] == "TEXT_OVERRIDE_REVIEW_REQUIRED"
    if layer == "discrepancy":
        candidate, = row["candidates"]
        assert candidate["line"]["length"] == 5
        assert row["dimension"]["geometry_measurement"] == pytest.approx(5.04)
        assert candidate["absolute_length_difference"] == pytest.approx(0.04)
        assert candidate["endpoint_distances"] == pytest.approx([0, 0.04])


@pytest.mark.parametrize("name", ["association_tolerance", "measurement_tolerance"])
@pytest.mark.parametrize("value", [-1, float("nan"), float("inf"), True])
def test_invalid_tolerances(name, value):
    with pytest.raises(TypeError if isinstance(value, bool) else ValueError, match=name):
        _check(**{name: value})


def test_bad_file():
    with pytest.raises(ValueError):
        _check(b"invalid")


def test_comparison_budget():
    data = _FIXTURE.read_bytes()
    line = b"0\nLINE\n10\n100\n20\n100\n30\n0\n11\n101\n21\n100\n31\n0\n"
    data = data.removesuffix(b"0\nENDSEC\n0\nEOF\n") + line * 20_000 + b"0\nENDSEC\n0\nEOF\n"
    report = _check(data)
    assert report["comparison_limit"] == 100_000
    assert report["comparisons"] == 4 * 20_007
    finding = next(row for row in report["findings"] if row["dimension"]["layer"] == "unmatched")
    assert finding["status"] == "LIMIT_EXCEEDED"
    assert finding["candidates"] == []


def test_cli_manifests_and_no_overwrite(tmp_path):
    command = [
        sys.executable, "-m", "gateway.dxf_crosscheck_job", "--input-dir", str(_FIXTURE.parent),
        "--filename", _FIXTURE.name, "--output-dir", str(tmp_path),
        "--association-tolerance", "0.05", "--measurement-tolerance", "0.005",
    ]
    subprocess.run(command, cwd=_ROOT, check=True, timeout=30)
    source = ArtifactManifest.model_validate_json((tmp_path / "dxf-input-manifest.json").read_bytes())
    manifest = ArtifactManifest.model_validate_json((tmp_path / "dxf-crosscheck-manifest.json").read_bytes())
    report = tmp_path / "dxf-crosscheck.json"
    data = report.read_bytes()
    assert artifact_matches_content(source, _FIXTURE.read_bytes())
    assert artifact_matches_content(manifest, data)
    assert manifest.source_artifact_ids == (source.artifact_id,)
    assert not artifact_matches_content(manifest, data + b"x")
    assert subprocess.run(command, cwd=_ROOT, check=False, timeout=30).returncode != 0
    assert report.read_bytes() == data
