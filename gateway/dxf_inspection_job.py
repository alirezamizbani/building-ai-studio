"""Inspect the verified DXF fixture and publish a report and its manifest."""

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from building_ai.contracts.artifacts import (
    ArtifactManifest,
    artifact_matches_content,
    sha256_bytes,
)
from building_ai.drawing.inspect_dxf import inspect_dxf_bytes
from building_ai.foundation.identifiers import new_uuid
from building_ai.foundation.time_utils import to_utc_iso, utc_now

from .dxf_input import read_verified_dxf_fixture

_REPORT_NAME = "dxf-analysis.json"
_MANIFEST_NAME = "dxf-analysis-manifest.json"


def run_dxf_inspection(output_dir: Path) -> None:
    """Write a geometric report from the same pinned bytes used by DXF intake."""
    data, source = read_verified_dxf_fixture()
    evaluated_at = utc_now()
    report = {
        "status": "DXF_ANALYSIS_OK",
        "source_artifact": source.model_dump(mode="json"),
        "schema_version": source.schema_version,
        "evaluated_at": to_utc_iso(evaluated_at),
        "analysis": inspect_dxf_bytes(data),
    }
    content = (
        json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    ).encode("utf-8")
    manifest = ArtifactManifest(
        artifact_id=new_uuid(),
        project_id=source.project_id,
        filename=_REPORT_NAME,
        media_type="application/json",
        storage_key=f"dxf-inspection/{_REPORT_NAME}",
        size_bytes=len(content),
        sha256_hex=sha256_bytes(content),
        created_at=evaluated_at,
        source_artifact_ids=(source.artifact_id,),
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / _REPORT_NAME
    manifest_path = output_dir / _MANIFEST_NAME
    with report_path.open("xb") as stream:
        stream.write(content)
    with manifest_path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(manifest.model_dump_json(indent=2) + "\n")
    persisted = ArtifactManifest.model_validate_json(manifest_path.read_bytes())
    if persisted != manifest or not artifact_matches_content(persisted, report_path.read_bytes()):
        raise RuntimeError("The analysis report does not match its manifest")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        run_dxf_inspection(args.output_dir)
    except (OSError, RuntimeError, ValueError) as error:
        print(f"DXF inspection failed: {error}", file=sys.stderr)
        return 1
    print(f"DXF_ANALYSIS_OK: report and manifest verified in {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
