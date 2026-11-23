import json
import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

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


@pytest.mark.skipif(sys.platform != "win32", reason="Windows stat APIs")
@pytest.mark.parametrize("same_birthtime", [True, False])
def test_windows_compares_birthtime_across_stat_apis(
    run_job, selected_file, tmp_path, monkeypatch, same_birthtime
):
    original_fstat = os.fstat

    def fstat_with_other_ctime(fd):
        info = original_fstat(fd)
        return SimpleNamespace(
            **{
                name: getattr(info, name)
                for name in (
                    "st_dev", "st_ino", "st_mode", "st_size", "st_mtime_ns",
                    "st_reparse_tag",
                )
            },
            st_ctime_ns=selected_file.lstat().st_ctime_ns + 1,
            st_birthtime_ns=info.st_birthtime_ns + (0 if same_birthtime else 100),
        )

    monkeypatch.setattr(os, "fstat", fstat_with_other_ctime)
    output = tmp_path / "output"
    if same_birthtime:
        run_job(selected_file.parent, selected_file.name, output)
        assert (output / "dxf-analysis.json").is_file()
    else:
        with pytest.raises(ValueError, match="Input changed before reading"):
            run_job(selected_file.parent, selected_file.name, output)
        assert not output.exists()


def test_same_size_content_change_during_read_is_rejected(
    run_job, selected_file, tmp_path, monkeypatch
):
    original = selected_file.read_bytes()
    modified = original.replace(b"31\n12\n", b"31\n13\n")
    assert len(original) == len(modified) and original != modified
    os.utime(selected_file, ns=(1_700_000_000_000_000_000,) * 2)
    before = selected_file.stat()
    original_fdopen = os.fdopen

    @contextmanager
    def mutate_during_read(fd, *args, **kwargs):
        with original_fdopen(fd, *args, **kwargs) as stream:
            changed = False

            def read(size):
                nonlocal changed
                data = stream.read(size)
                if not changed:
                    selected_file.write_bytes(modified)
                    os.utime(selected_file, ns=(before.st_atime_ns, before.st_mtime_ns))
                    changed = True
                return data

            yield SimpleNamespace(read=read, seek=stream.seek)

    monkeypatch.setattr(os, "fdopen", mutate_during_read)
    output = tmp_path / "output"
    with pytest.raises(ValueError, match="Input changed during reading"):
        run_job(selected_file.parent, selected_file.name, output)
    assert selected_file.read_bytes() == (original if sys.platform == "win32" else modified)
    assert selected_file.stat().st_mtime_ns == before.st_mtime_ns
    assert not output.exists()


@pytest.mark.parametrize("same_size_and_mtime", [False, True])
def test_file_replaced_before_open_is_rejected(
    run_job, selected_file, tmp_path, monkeypatch, same_size_and_mtime
):
    replacement = selected_file.with_name("replacement.dxf")
    original = selected_file.read_bytes()
    modified = original.replace(b"31\n12\n", b"31\n13\n")
    assert len(original) == len(modified) and original != modified
    replacement.write_bytes(modified if same_size_and_mtime else b"other")
    if same_size_and_mtime:
        info = selected_file.stat()
        os.utime(replacement, ns=(info.st_atime_ns, info.st_mtime_ns))
        assert replacement.stat().st_mtime_ns == info.st_mtime_ns
        assert replacement.stat().st_size == info.st_size
    assert not os.path.samestat(replacement.stat(), selected_file.stat())
    original_open = os.open

    def replace_before_open(path, flags, *args, **kwargs):
        if Path(path).name == selected_file.name:
            replacement.replace(selected_file)
        return original_open(path, flags, *args, **kwargs)

    if original_open in os.supports_dir_fd:
        monkeypatch.setattr(os, "supports_dir_fd", os.supports_dir_fd | {replace_before_open})
    monkeypatch.setattr(os, "open", replace_before_open)
    output = tmp_path / "output"
    with pytest.raises(ValueError, match="Input changed before reading"):
        run_job(selected_file.parent, selected_file.name, output)
    assert replacement.exists() == (sys.platform == "win32")
    expected = original if sys.platform == "win32" else modified if same_size_and_mtime else b"other"
    assert selected_file.read_bytes() == expected
    assert not output.exists()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows directory reparse point")
def test_directory_junction_is_rejected(run_job, selected_file, tmp_path):
    junction = tmp_path / "junction"
    result = subprocess.run(
        ["cmd.exe", "/d", "/c", "mklink", "/J", str(junction), str(selected_file.parent)],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    try:
        assert junction.lstat().st_reparse_tag != 0
        with pytest.raises(ValueError, match="symbolic links"):
            run_job(junction, selected_file.name, tmp_path / "output")
        assert not (tmp_path / "output").exists()
    finally:
        junction.rmdir()


@pytest.mark.parametrize("restore_mtime", [False, True])
def test_in_place_write_between_snapshot_and_open_is_rejected(
    run_job, selected_file, tmp_path, monkeypatch, restore_mtime
):
    original = selected_file.read_bytes()
    modified = original.replace(b"31\n12\n", b"31\n13\n")
    assert original != modified and len(original) == len(modified)
    before = selected_file.stat()
    original_open = os.open
    attempted = False

    def mutate_before_open(path, flags, *args, **kwargs):
        nonlocal attempted
        if Path(path).name == selected_file.name:
            attempted = True
            selected_file.write_bytes(modified)
            if restore_mtime:
                os.utime(selected_file, ns=(before.st_atime_ns, before.st_mtime_ns))
        return original_open(path, flags, *args, **kwargs)

    if original_open in os.supports_dir_fd:
        monkeypatch.setattr(os, "supports_dir_fd", os.supports_dir_fd | {mutate_before_open})
    monkeypatch.setattr(os, "open", mutate_before_open)
    output = tmp_path / "output"
    with pytest.raises(ValueError, match="Input changed"):
        run_job(selected_file.parent, selected_file.name, output)
    assert attempted
    assert not output.exists()
    assert selected_file.read_bytes() == (original if sys.platform == "win32" else modified)
    # Failure must release every guard/descriptor.
    selected_file.write_bytes(original)


@pytest.mark.skipif(sys.platform != "win32", reason="Windows mandatory sharing")
def test_existing_writer_rejected_and_guard_released(run_job, selected_file, tmp_path):
    with selected_file.open("r+b"), pytest.raises(ValueError, match="cannot be secured"):
        run_job(selected_file.parent, selected_file.name, tmp_path / "blocked")
    assert not (tmp_path / "blocked").exists()
    run_job(selected_file.parent, selected_file.name, tmp_path / "accepted")
    selected_file.write_bytes(_FIXTURE.read_bytes())


@pytest.mark.skipif(sys.platform != "win32", reason="Windows mandatory sharing")
def test_guard_blocks_separate_process_and_allows_readers(selected_file):
    from gateway.dxf_file_job import _windows_read_guard

    original = selected_file.read_bytes()
    code = "from pathlib import Path; import sys; Path(sys.argv[1]).write_bytes(b'bad')"
    with _windows_read_guard(selected_file):
        assert selected_file.read_bytes() == original
        result = subprocess.run([sys.executable, "-c", code, str(selected_file)],
                                capture_output=True, text=True, timeout=10, check=False)
        assert result.returncode != 0
        assert "PermissionError" in result.stderr
        assert selected_file.read_bytes() == original
    selected_file.write_bytes(original)
