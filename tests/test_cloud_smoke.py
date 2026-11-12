import json
import subprocess
import sys
from datetime import UTC
from pathlib import Path

import pytest

from building_ai.contracts.artifacts import (
    ArtifactManifest,
    artifact_matches_content,
    sha256_bytes,
)
from building_ai.foundation.identifiers import normalize_uuid
from building_ai.foundation.time_utils import from_utc_iso
from building_ai.foundation.versioning import CONTRACT_SCHEMA_VERSION


@pytest.fixture
def smoke_main(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    from gateway.smoke_job import main

    return main


def test_cli_creates_report_and_a_matching_manifest(tmp_path):
    output = tmp_path / "smoke-output"
    result = subprocess.run(
        [sys.executable, "-m", "gateway.smoke_job", "--output-dir", str(output)],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "SMOKE_OK" in result.stdout
    assert {path.name for path in output.iterdir()} == {
        "smoke-result.json",
        "smoke-manifest.json",
    }
    content = (output / "smoke-result.json").read_bytes()
    report = json.loads(content)
    assert report["status"] == "SMOKE_OK"
    assert report["label"] == "synthetic_non_engineering"
    assert normalize_uuid(report["job_id"]) == report["job_id"]
    assert report["schema_version"] == CONTRACT_SCHEMA_VERSION
    assert report["created_at"].endswith("Z")
    timestamp = from_utc_iso(report["created_at"])
    assert timestamp.tzinfo is UTC

    manifest = ArtifactManifest.model_validate_json((output / "smoke-manifest.json").read_bytes())
    assert manifest.job_id == report["job_id"]
    assert manifest.schema_version == report["schema_version"]
    assert manifest.created_at == timestamp
    assert manifest.filename == "smoke-result.json"
    assert manifest.media_type == "application/json"
    assert manifest.size_bytes == len(content)
    assert manifest.sha256_hex == sha256_bytes(content)
    assert artifact_matches_content(manifest, content)
    assert not artifact_matches_content(manifest, content[:-1])


def test_cli_fails_when_output_is_not_a_directory(tmp_path, capsys, smoke_main):
    occupied = tmp_path / "output"
    occupied.write_text("keep this file", encoding="utf-8")
    assert smoke_main(["--output-dir", str(occupied)]) == 1
    assert "Cloud smoke failed" in capsys.readouterr().err
    assert occupied.read_text(encoding="utf-8") == "keep this file"


def test_cli_fails_if_persisted_report_is_modified(tmp_path, capsys, monkeypatch, smoke_main):
    write_bytes = Path.write_bytes

    def write_modified_report(path, content):
        if path.name == "smoke-result.json":
            content = b"!" + content[1:]
        return write_bytes(path, content)

    monkeypatch.setattr(Path, "write_bytes", write_modified_report)
    assert smoke_main(["--output-dir", str(tmp_path)]) == 1
    assert "does not match the manifest" in capsys.readouterr().err
