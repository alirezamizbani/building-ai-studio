import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

import pytest

from building_ai.drawing.column_crosscheck import compare_column_boundaries

_ROOT = Path(__file__).resolve().parents[1]
_FIXTURES = _ROOT / "gateway/fixtures"
_ARCH = (_FIXTURES / "architecture-columns-r2000.dxf").read_bytes()
_STRUCT = (_FIXTURES / "structure-columns-r2000.dxf").read_bytes()
_SETTINGS = json.loads((_FIXTURES / "column-crosscheck-settings.json").read_text())


def test_fixture_matches_independent_expected_values():
    report = compare_column_boundaries(_ARCH, _STRUCT, _SETTINGS)
    assert report["comparison_limitation"] is None
    rows = report["findings"]
    assert [row["status"] for row in rows] == [
        "MATCH", "POSITION_DISCREPANCY", "SIZE_DISCREPANCY", "NO_MATCH",
    ]
    assert rows[3]["candidates"] == []
    for row, center, dimensions in zip(rows[:3], (0, 50, 0), (0, 0, 100), strict=True):
        candidate, = row["candidates"]
        assert candidate["center_distance"] == center
        assert candidate["width_difference"] == dimensions
        assert candidate["length_difference"] == dimensions
        assert candidate["boundaries_align"] == (row["status"] == "MATCH")
        assert row["architecture_boundary"]["handle"]
        assert candidate["boundary"]["handle"]
        assert candidate["boundary"]["artifact_id"] == report["sources"]["structure"]["artifact_id"]
    assert report["sources"]["architecture"]["sha256_hex"] == sha256(_ARCH).hexdigest()
    assert report["sources"]["structure"]["sha256_hex"] == sha256(_STRUCT).hexdigest()


@pytest.mark.parametrize(("units", "settings"), [
    (b"0", _SETTINGS), (b"6", _SETTINGS),
    (b"4", _SETTINGS | {"coordinate_confirmation": {}}),
    (b"4", _SETTINGS | {"confirmed_insunits_code": None}),
])
def test_unconfirmed_units_or_coordinates_prevent_comparison(units, settings):
    structure = _STRUCT.replace(b"$INSUNITS\n70\n4\n", b"$INSUNITS\n70\n" + units + b"\n")
    report = compare_column_boundaries(_ARCH, structure, settings)
    assert report["comparison_limitation"]
    assert all(row["status"] == "NOT_EVALUATED" and not row["candidates"] for row in report["findings"])


def test_ambiguity_is_reported_without_choosing_a_candidate():
    entity = _STRUCT.split(b"0\nLWPOLYLINE\n", 2)[1].replace(b"5\n20\n", b"5\n90\n")
    structure = _STRUCT.replace(b"0\nENDSEC\n0\nEOF", b"0\nLWPOLYLINE\n" + entity + b"0\nENDSEC\n0\nEOF")
    row = compare_column_boundaries(_ARCH, structure, _SETTINGS)["findings"][0]
    assert row["status"] == "MULTIPLE_CANDIDATES"
    assert {item["boundary"]["handle"] for item in row["candidates"]} == {"20", "90"}


def test_explicit_layers_and_closed_rectangles():
    architecture = _ARCH.replace(b"70\n1\n10\n", b"70\n0\n10\n", 1)
    report = compare_column_boundaries(architecture, _STRUCT, _SETTINGS)
    assert report["findings"][0]["status"] == "NOT_EVALUATED"
    settings = _SETTINGS | {"layers": {"architecture": ["OTHER"], "structure": ["STRUCT_COL"]}}
    assert compare_column_boundaries(_ARCH, _STRUCT, settings)["findings"] == []


def test_wrong_dxf_version_rejected():
    with pytest.raises(ValueError, match="R2000"):
        compare_column_boundaries(_ARCH.replace(b"AC1015", b"AC1018"), _STRUCT, _SETTINGS)


def test_cli_writes_report_and_preserves_existing_output(tmp_path):
    output = tmp_path / "report.json"
    command = [
        sys.executable, "-m", "gateway.dxf_column_job",
        "--architecture-dir", str(_FIXTURES), "--architecture-filename", "architecture-columns-r2000.dxf",
        "--structure-dir", str(_FIXTURES), "--structure-filename", "structure-columns-r2000.dxf",
        "--settings", str(_FIXTURES / "column-crosscheck-settings.json"), "--output", str(output),
    ]
    subprocess.run(command, cwd=_ROOT, check=True, timeout=30)
    before = output.read_bytes()
    assert json.loads(before) == compare_column_boundaries(_ARCH, _STRUCT, _SETTINGS)
    assert subprocess.run(command, cwd=_ROOT, check=False, timeout=30).returncode == 1
    assert output.read_bytes() == before
