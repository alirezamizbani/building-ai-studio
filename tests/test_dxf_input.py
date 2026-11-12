import json
import subprocess
import sys
from pathlib import Path

import pytest

from building_ai.contracts.artifacts import ArtifactManifest, artifact_matches_content

_ROOT = Path(__file__).resolve().parents[1]
_FIXTURE = Path("gateway/fixtures/smoke.dxf")


@pytest.fixture
def validate_input(monkeypatch):
    monkeypatch.syspath_prepend(str(_ROOT))
    from gateway.dxf_input import run_dxf_input

    return run_dxf_input


@pytest.fixture
def repository(tmp_path):
    root = tmp_path / "checkout"
    fixture = root / _FIXTURE
    fixture.parent.mkdir(parents=True)
    fixture.write_bytes((_ROOT / _FIXTURE).read_bytes())
    return root


def test_cli_accepts_fixture_and_records_actual_content(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "gateway.dxf_input", "--output-dir", str(tmp_path)],
        cwd=_ROOT,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "DXF_INPUT_ACCEPTED" in result.stdout
    assert {path.name for path in tmp_path.iterdir()} == {
        "dxf-input-result.json",
        "dxf-input-manifest.json",
    }
    manifest = ArtifactManifest.model_validate_json(
        (tmp_path / "dxf-input-manifest.json").read_bytes()
    )
    report = json.loads((tmp_path / "dxf-input-result.json").read_bytes())
    assert report["status"] == "DXF_INPUT_ACCEPTED"
    assert report["label"] == "synthetic_non_engineering"
    manifest_json = manifest.model_dump(mode="json")
    for field in (
        "artifact_id", "filename", "storage_key", "media_type", "size_bytes",
        "sha256_hex", "schema_version", "created_at",
    ):
        assert report[field] == manifest_json[field]
    assert manifest.filename == _FIXTURE.name
    assert manifest.storage_key == _FIXTURE.as_posix()
    assert artifact_matches_content(manifest, (_ROOT / _FIXTURE).read_bytes())


@pytest.mark.parametrize(
    ("contents", "message"),
    [
        (b"", "ASCII DXF"),
        (b"plain text", "ASCII DXF"),
        (b"0\nSECTION\n2\nHEADER\n\xff\n0\nEOF\n", "ASCII DXF"),
        (b"x" * 2_000_001, "exceeds 2000000 bytes"),
    ],
)
def test_rejects_invalid_type_and_oversized_input(validate_input, repository, tmp_path, contents, message):
    (repository / _FIXTURE).write_bytes(contents)
    output = tmp_path / "output"
    with pytest.raises(ValueError, match=message):
        validate_input(output, repository_root=repository)
    assert not output.exists()


def test_rejects_a_modified_dxf_even_if_envelope_is_valid(validate_input, repository, tmp_path):
    path = repository / _FIXTURE
    original = path.read_bytes()
    changed = original.replace(b"AC1009", b"AC1006", 1)
    assert changed != original
    path.write_bytes(changed)
    with pytest.raises(ValueError, match="pinned SHA-256"):
        validate_input(tmp_path / "output", repository_root=repository)


def test_rejects_different_filename_and_does_not_search_for_input(validate_input, repository, tmp_path):
    fixture = repository / _FIXTURE
    fixture.rename(fixture.with_name("other.dxf"))
    with pytest.raises(FileNotFoundError):
        validate_input(tmp_path / "output", repository_root=repository)


def test_cli_has_no_input_path_override(tmp_path):
    result = subprocess.run(
        [
            sys.executable, "-m", "gateway.dxf_input", "--output-dir", str(tmp_path),
            "--input", "../other.dxf",
        ],
        cwd=_ROOT,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert result.returncode == 2
    assert "unrecognized arguments" in result.stderr
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("is_directory", [False, True])
def test_rejects_symbolic_links_even_when_bytes_match(
    validate_input, repository, tmp_path, is_directory
):
    fixture = repository / _FIXTURE
    link = fixture.parent if is_directory else fixture
    outside = tmp_path / ("outside-directory" if is_directory else "outside.dxf")
    link.rename(outside)
    try:
        link.symlink_to(outside, target_is_directory=is_directory)
    except OSError as error:
        pytest.skip(f"Symbolic links are unavailable: {error}")
    with pytest.raises(ValueError, match="symbolic links"):
        validate_input(tmp_path / "output", repository_root=repository)


def test_does_not_overwrite_an_existing_report(validate_input, repository, tmp_path):
    report = tmp_path / "dxf-input-result.json"
    report.write_bytes(b"existing")
    with pytest.raises(FileExistsError):
        validate_input(tmp_path, repository_root=repository)
    assert report.read_bytes() == b"existing"
