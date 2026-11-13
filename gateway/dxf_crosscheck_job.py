"""Write an independently verifiable report of DXF dimension and LINE crosschecks."""

import argparse
import json
import sys
from hmac import compare_digest
from pathlib import Path

from building_ai.contracts.artifacts import (
    ArtifactManifest,
    artifact_matches_content,
    sha256_bytes,
)
from building_ai.drawing.crosscheck_dimensions import crosscheck_dimension_lines_bytes
from building_ai.foundation.identifiers import new_uuid
from building_ai.foundation.time_utils import utc_now

from .dxf_file_job import _read_input, _validate_filename

_REPORT = "dxf-crosscheck.json"


def build_crosscheck_outputs(
    data: bytes, filename: str, *, association_tolerance: float, measurement_tolerance: float,
    expected_sha256: str | None = None,
) -> dict[str, bytes]:
    _validate_filename(filename)
    digest = sha256_bytes(data)
    if expected_sha256 is not None and not compare_digest(digest, expected_sha256):
        raise ValueError("DXF differs from the geometry analysis input")
    findings = crosscheck_dimension_lines_bytes(
        data, association_tolerance=association_tolerance, measurement_tolerance=measurement_tolerance,
    )
    now = utc_now()
    source = ArtifactManifest(
        artifact_id=findings["artifact_id"],
        project_id=new_uuid(),
        filename=filename,
        media_type="image/vnd.dxf",
        storage_key="dxf-input/source.dxf",
        size_bytes=len(data),
        sha256_hex=digest,
        created_at=now,
    )
    findings["source_artifact"] = source.model_dump(mode="json")
    report = (json.dumps(findings, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode()
    manifest = ArtifactManifest(
        artifact_id=new_uuid(),
        project_id=source.project_id,
        filename=_REPORT,
        media_type="application/json",
        storage_key=f"dxf-crosscheck/{_REPORT}",
        size_bytes=len(report),
        sha256_hex=sha256_bytes(report),
        created_at=now,
        source_artifact_ids=(source.artifact_id,),
    )
    return {
        "dxf-input-manifest.json": source.model_dump_json(indent=2).encode() + b"\n",
        "dxf-crosscheck-manifest.json": manifest.model_dump_json(indent=2).encode() + b"\n",
        _REPORT: report,
    }


def run_crosscheck_job(
    input_dir: Path, filename: str, output_dir: Path, *,
    association_tolerance: float, measurement_tolerance: float,
) -> None:
    outputs = build_crosscheck_outputs(
        _read_input(input_dir, filename), filename,
        association_tolerance=association_tolerance, measurement_tolerance=measurement_tolerance,
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = {output_dir / name: content for name, content in outputs.items()}
    for path in paths:
        if path.exists() or path.is_symlink():
            raise FileExistsError(f"Output already exists: {path.name}")

    created = []
    try:
        for path, content in paths.items():
            with path.open("xb") as stream:
                created.append(path)
                stream.write(content)
            actual = path.read_bytes()
            if len(actual) != len(content) or sha256_bytes(actual) != sha256_bytes(content):
                raise RuntimeError(f"Output integrity check failed: {path.name}")
        persisted = ArtifactManifest.model_validate_json(
            (output_dir / "dxf-crosscheck-manifest.json").read_bytes()
        )
        if not artifact_matches_content(persisted, (output_dir / _REPORT).read_bytes()):
            raise RuntimeError("Report does not match its manifest")
    except (OSError, RuntimeError, ValueError):
        for path in reversed(created):
            path.unlink(missing_ok=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--filename", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument('--association-tolerance', type=float, required=True)
    parser.add_argument('--measurement-tolerance', type=float, required=True)
    args = parser.parse_args()
    try:
        run_crosscheck_job(
            args.input_dir, args.filename, args.output_dir,
            association_tolerance=args.association_tolerance,
            measurement_tolerance=args.measurement_tolerance,
        )
    except (ValueError, OSError, RuntimeError) as error:
        print(f"DXF crosscheck failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
