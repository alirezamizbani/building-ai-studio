"""Run the synthetic cloud smoke job and verify its output files."""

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
from building_ai.contracts.jobs import JobRecord, JobStatus
from building_ai.foundation.identifiers import new_uuid
from building_ai.foundation.time_utils import to_utc_iso, utc_now

_REPORT_NAME = "smoke-result.json"
_MANIFEST_NAME = "smoke-manifest.json"


def run_smoke(output_dir: Path) -> None:
    """Write and verify a synthetic report and its manifest."""
    job = JobRecord(
        job_id=new_uuid(),
        project_id=new_uuid(),
        job_kind="infrastructure.smoke",
        status=JobStatus.COMPLETED,
        created_at=utc_now(),
        max_agent_tasks=1,
        max_model_calls=0,
    )
    report = {
        "job_id": job.job_id,
        "created_at": to_utc_iso(job.created_at),
        "schema_version": job.schema_version,
        "status": "SMOKE_OK",
        "label": "synthetic_non_engineering",
    }
    content = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode("utf-8")
    manifest = ArtifactManifest(
        artifact_id=new_uuid(),
        project_id=job.project_id,
        job_id=job.job_id,
        filename=_REPORT_NAME,
        media_type="application/json",
        storage_key=f"smoke/{_REPORT_NAME}",
        size_bytes=len(content),
        sha256_hex=sha256_bytes(content),
        created_at=job.created_at,
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / _REPORT_NAME
    manifest_path = output_dir / _MANIFEST_NAME
    report_path.write_bytes(content)
    manifest_path.write_bytes((manifest.model_dump_json(indent=2) + "\n").encode("utf-8"))

    persisted_manifest = ArtifactManifest.model_validate_json(manifest_path.read_bytes())
    if persisted_manifest != manifest or not artifact_matches_content(
        persisted_manifest, report_path.read_bytes()
    ):
        raise RuntimeError("Smoke output does not match the manifest")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        run_smoke(args.output_dir)
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Cloud smoke failed: {error}", file=sys.stderr)
        return 1
    print(f"SMOKE_OK: verified report and manifest in {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
