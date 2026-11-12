import json
import subprocess
import sys
from pathlib import Path

import pytest

from building_ai.contracts.artifacts import (
    ArtifactManifest,
    artifact_matches_content,
    sha256_bytes,
)

_ROOT = Path(__file__).resolve().parents[1]
_FIXTURE = _ROOT / "gateway" / "fixtures" / "multi-line.dxf"


@pytest.fixture
def run_job(monkeypatch):
    monkeypatch.syspath_prepend(str(_ROOT))
    from gateway.dxf_file_job import run_dxf_file_job

    return run_dxf_file_job


@pytest.fixture
def selected_file(tmp_path):
    directory = tmp_path / "drawings"
    directory.mkdir()
    path = directory / "plan.dxf"
    path.write_bytes(_FIXTURE.read_bytes())
    return path


def test_cli_reads_selected_file_and_preserves_provenance(selected_file, tmp_path):
    output = tmp_path / "output"
    result = subprocess.run(
        [
            sys.executable, "-m", "gateway.dxf_file_job",
            "--input-dir", str(selected_file.parent), "--filename", selected_file.name,
            "--output-dir", str(output),
        ],
        cwd=_ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    source = ArtifactManifest.model_validate_json((output / "dxf-input-manifest.json").read_bytes())
    content = (output / "dxf-analysis.json").read_bytes()
    report = json.loads(content)
    manifest = ArtifactManifest.model_validate_json(
        (output / "dxf-analysis-manifest.json").read_bytes()
    )
    assert report["status"] == "DXF_ANALYSIS_OK"
    assert report["source_artifact"] == source.model_dump(mode="json")
    assert source.filename == "plan.dxf"
    assert manifest.source_artifact_ids == (source.artifact_id,)
    assert artifact_matches_content(source, selected_file.read_bytes())
    assert artifact_matches_content(manifest, content)
    assert not artifact_matches_content(manifest, content[:-1])
    analysis = report["analysis"]
    assert analysis["modelspace_entity_count"] == 3
    assert analysis["line_count"] == 2
    assert analysis["lines_by_layer"] == {"first": 1, "second": 1}
    assert [line["length"] for line in analysis["lines"]] == [5.0, 12.0]
    assert analysis["total_line_length"] == 17.0
    assert analysis["bounding_box"] == {"min": [0, 0, 0], "max": [3, 4, 12]}
    assert analysis["unsupported_entity_counts"] == {"CIRCLE": 1}
    assert analysis["drawing_units"]["status"] == "UNKNOWN"


def test_changed_dxf_is_accepted_and_has_a_different_hash(run_job, selected_file, tmp_path):
    original = selected_file.read_bytes()
    first_output = tmp_path / "first"
    run_job(
        selected_file.parent, selected_file.name, first_output, expected_sha256=sha256_bytes(original)
    )
    changed = original.replace(b"31\n12\n", b"31\n13\n")
    assert changed != original
    selected_file.write_bytes(changed)
    output = tmp_path / "changed"
    run_job(selected_file.parent, selected_file.name, output)
    source = json.loads((output / "dxf-input-manifest.json").read_bytes())
    report = json.loads((output / "dxf-analysis.json").read_bytes())
    assert source["sha256_hex"] == sha256_bytes(changed) != sha256_bytes(original)
    assert report["analysis"]["total_line_length"] == 18.0


@pytest.mark.parametrize(
    "name", ["../outside.dxf", "/outside.dxf", r"sub\plan.dxf", "a..b.dxf", "a\n.dxf", "a.dwg"]
)
def test_invalid_filename_is_rejected(run_job, selected_file, tmp_path, name):
    with pytest.raises(ValueError, match="filename"):
        run_job(selected_file.parent, name, tmp_path / "output")


@pytest.mark.parametrize(
    ("data", "message"), [(b"bad", "DXF"), (b"x" * 2_000_001, "exceeds")]
)
def test_bad_or_oversized_file_is_rejected(run_job, selected_file, tmp_path, data, message):
    selected_file.write_bytes(data)
    output = tmp_path / "output"
    with pytest.raises(ValueError, match=message):
        run_job(selected_file.parent, selected_file.name, output)
    assert not output.exists()


def test_expected_digest_mismatch_is_rejected(run_job, selected_file, tmp_path):
    with pytest.raises(ValueError, match="does not match"):
        run_job(
            selected_file.parent, selected_file.name, tmp_path / "output", expected_sha256="0" * 64
        )


@pytest.mark.parametrize("link_directory", [False, True])
def test_symlinks_are_rejected(run_job, selected_file, tmp_path, link_directory):
    target = selected_file.parent if link_directory else selected_file
    outside = tmp_path / "outside"
    target.rename(outside)
    try:
        target.symlink_to(outside, target_is_directory=link_directory)
    except OSError as error:
        pytest.skip(f"Symbolic links unavailable: {error}")
    with pytest.raises(ValueError, match="symbolic links"):
        run_job(selected_file.parent, selected_file.name, tmp_path / "output")


def test_existing_report_is_not_overwritten(run_job, selected_file, tmp_path):
    report = tmp_path / "dxf-analysis.json"
    report.write_bytes(b"previous report")
    with pytest.raises(FileExistsError):
        run_job(selected_file.parent, selected_file.name, tmp_path)
    assert report.read_bytes() == b"previous report"
    assert set(tmp_path.iterdir()) == {selected_file.parent, report}
