"""Accept the pinned synthetic DXF fixture and publish its metadata."""

import argparse
import json
import os
import stat
import sys
from collections.abc import Sequence
from hmac import compare_digest
from pathlib import Path

from building_ai.contracts.artifacts import (
    ArtifactManifest,
    artifact_matches_content,
    sha256_bytes,
)
from building_ai.foundation.identifiers import new_uuid
from building_ai.foundation.time_utils import to_utc_iso, utc_now

_REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
_FIXTURE_PATH = Path("gateway/fixtures/smoke.dxf")
_FIXTURE_SHA256 = "0e7cbf29e099d3a8f3ff93ca6d8be6f1259e9e70abb8a802e72a119480285b44"
_MAX_BYTES = 2_000_000


def _read_fixture(repository_root: Path) -> bytes:
    root = repository_root.resolve(strict=True)
    path = root / _FIXTURE_PATH
    if path.parent.resolve(strict=True) != path.parent:
        raise ValueError("The fixed DXF input directory must not use symbolic links")
    expected = path.lstat()
    if not stat.S_ISREG(expected.st_mode):
        raise ValueError("The DXF input must be a regular file without symbolic links")
    if expected.st_size > _MAX_BYTES:
        raise ValueError(f"The DXF input exceeds {_MAX_BYTES} bytes")

    flags = os.O_RDONLY
    flags |= getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    flags |= getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        opened = os.fstat(stream.fileno())
        if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(expected, opened):
            raise ValueError("The fixed DXF input changed before it could be read")
        content = stream.read(_MAX_BYTES + 1)
    if len(content) > _MAX_BYTES:
        raise ValueError(f"The DXF input exceeds {_MAX_BYTES} bytes")
    return content


def read_verified_dxf_fixture(
    *, repository_root: Path = _REPOSITORY_ROOT
) -> tuple[bytes, ArtifactManifest]:
    """Read the fixed fixture through the shared path, size, type, and hash checks."""
    content = _read_fixture(repository_root)
    # Check the envelope of this ASCII fixture only, without interpreting entities.
    if (
        not content.isascii()
        or not content.startswith(b"0\nSECTION\n2\nHEADER\n")
        or not content.endswith(b"0\nEOF\n")
    ):
        raise ValueError("The fixed input does not have the expected ASCII DXF envelope")
    digest = sha256_bytes(content)
    if not compare_digest(digest, _FIXTURE_SHA256):
        raise ValueError("The DXF input does not match the pinned SHA-256")

    manifest = ArtifactManifest(
        artifact_id=new_uuid(),
        project_id=new_uuid(),
        filename=_FIXTURE_PATH.name,
        media_type="image/vnd.dxf",
        storage_key=_FIXTURE_PATH.as_posix(),
        size_bytes=len(content),
        sha256_hex=digest,
        created_at=utc_now(),
    )
    return content, manifest


def run_dxf_input(output_dir: Path, *, repository_root: Path = _REPOSITORY_ROOT) -> None:
    """Validate the fixed fixture and write a report and an input manifest."""
    content, manifest = read_verified_dxf_fixture(repository_root=repository_root)
    report = {
        "status": "DXF_INPUT_ACCEPTED",
        "label": "synthetic_non_engineering",
        "artifact_id": manifest.artifact_id,
        "schema_version": manifest.schema_version,
        "filename": manifest.filename,
        "storage_key": manifest.storage_key,
        "media_type": manifest.media_type,
        "size_bytes": manifest.size_bytes,
        "sha256_hex": manifest.sha256_hex,
        "created_at": to_utc_iso(manifest.created_at),
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / "dxf-input-result.json"
    manifest_path = output_dir / "dxf-input-manifest.json"
    with report_path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
    with manifest_path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(manifest.model_dump_json(indent=2) + "\n")
    persisted = ArtifactManifest.model_validate_json(manifest_path.read_bytes())
    if persisted != manifest or not artifact_matches_content(persisted, content):
        raise RuntimeError("The input manifest does not match the verified bytes")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        run_dxf_input(args.output_dir)
    except (OSError, RuntimeError, ValueError) as error:
        print(f"DXF input rejected: {error}", file=sys.stderr)
        return 1
    print(f"DXF_INPUT_ACCEPTED: verified fixture metadata in {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
