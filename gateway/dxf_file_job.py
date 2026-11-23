"""Inspect a user-selected local DXF and write verifiable JSON outputs."""

import argparse
import json
import os
import stat
import sys
from collections.abc import Sequence
from contextlib import contextmanager
from hmac import compare_digest
from pathlib import Path
from unicodedata import category

from building_ai.contracts.artifacts import (
    ArtifactManifest,
    artifact_matches_content,
    sha256_bytes,
)
from building_ai.drawing.inspect_dxf import inspect_dxf_bytes
from building_ai.foundation.identifiers import new_uuid
from building_ai.foundation.time_utils import to_utc_iso, utc_now

MAX_INPUT_BYTES = 2_000_000
_REPORT_NAME = "dxf-analysis.json"


def _validate_filename(filename: str) -> None:
    if (
        not filename.lower().endswith(".dxf")
        or filename.lower() == ".dxf"
        or ".." in filename
        or any(c in '/\\:<>\"|?*' or category(c).startswith("C") for c in filename)
        or Path(filename).is_reserved()
    ):
        raise ValueError("Expected a standalone DXF filename")


def _snapshot(info: os.stat_result, *, cross_api: bool = False) -> tuple[int, ...]:
    identity = (
        info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns,
        getattr(info, "st_reparse_tag", 0),
    )
    if sys.platform == "win32":
        # Windows path and handle queries can expose different values as ctime.
        # Compare creation time across APIs and check ctime within each API.
        times = (info.st_birthtime_ns,)
        return identity + times if cross_api else identity + times + (info.st_ctime_ns,)
    return identity + (info.st_ctime_ns,)


@contextmanager
def _windows_read_guard(path: Path):
    """Deny concurrent writes/deletes before taking the first path snapshot.

    Windows sharing checks also reject an already-open writer or writable mapping.
    Keep this handle alive through verification; never fall back to an unlocked read.
    """
    if sys.platform != "win32":
        yield None
        return
    import ctypes
    import msvcrt
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                       wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    create.restype = wintypes.HANDLE
    close = kernel.CloseHandle
    close.argtypes = [wintypes.HANDLE]
    close.restype = wintypes.BOOL
    # GENERIC_READ, FILE_SHARE_READ, OPEN_EXISTING, OPEN_REPARSE_POINT.
    handle = create(str(path), 0x80000000, 1, None, 3, 0x00200000, None)
    if handle == wintypes.HANDLE(-1).value:
        raise ValueError("Input cannot be secured for reading") from ctypes.WinError(
            ctypes.get_last_error()
        )
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        close(handle)
        raise
    try:
        yield os.fstat(fd)
    except OSError as error:
        raise ValueError("Input changed during reading") from error
    finally:
        os.close(fd)


def _read_input(input_dir: Path, filename: str) -> bytes:
    _validate_filename(filename)
    root = Path(os.path.abspath(input_dir))
    if root.resolve(strict=True) != root or not root.is_dir():
        raise ValueError("Input directory must be a real directory without symbolic links")
    with _windows_read_guard(root / filename) as guarded:
        return _read_checked_input(root, filename, guarded)


def _read_checked_input(root: Path, filename: str, guarded: os.stat_result | None) -> bytes:
    path = root / filename
    original_directory = root.stat()
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or getattr(before, "st_reparse_tag", 0):
        raise ValueError("Input must be a regular file without symbolic links")
    if guarded is not None and _snapshot(guarded, cross_api=True) != _snapshot(
        before, cross_api=True
    ):
        raise ValueError("Input changed before reading")
    if before.st_size > MAX_INPUT_BYTES:
        raise ValueError(f"Input exceeds {MAX_INPUT_BYTES} bytes")

    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    if os.open in os.supports_dir_fd:
        directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            if not os.path.samestat(original_directory, os.fstat(directory)):
                raise ValueError("Input directory changed before reading")
            fd = os.open(filename, flags, dir_fd=directory)
        finally:
            os.close(directory)
    else:
        try:
            fd = os.open(path, flags)
        except OSError as error:
            raise ValueError("Input changed before reading") from error

    with os.fdopen(fd, "rb") as stream:
        opened = os.fstat(fd)
        if _snapshot(opened, cross_api=True) != _snapshot(before, cross_api=True):
            raise ValueError("Input changed before reading")
        data = stream.read(MAX_INPUT_BYTES + 1)
        if len(data) > MAX_INPUT_BYTES:
            raise ValueError(f"Input exceeds {MAX_INPUT_BYTES} bytes")
        if sys.platform == "win32":
            # Windows stat results can retain the original timestamps after an
            # in-place rewrite. Verify the bounded bytes on the same handle too.
            stream.seek(0)
            if stream.read(MAX_INPUT_BYTES + 1) != data:
                raise ValueError("Input changed during reading")
        if (
            len(data) != before.st_size
            or _snapshot(os.fstat(fd)) != _snapshot(opened)
            or _snapshot(path.lstat()) != _snapshot(before)
            or not os.path.samestat(original_directory, root.stat())
            or root.resolve(strict=True) != root
        ):
            raise ValueError("Input changed during reading")
    return data


def build_dxf_outputs(
    data: bytes, filename: str, *, expected_sha256: str | None = None
) -> dict[str, bytes]:
    """Inspect in-memory DXF bytes and serialize the three linked records."""
    _validate_filename(filename)
    if len(data) > MAX_INPUT_BYTES:
        raise ValueError(f"Input exceeds {MAX_INPUT_BYTES} bytes")
    if expected_sha256 is not None and (
        len(expected_sha256) != 64 or any(c not in "0123456789abcdef" for c in expected_sha256)
    ):
        raise ValueError("Expected SHA-256 must be 64 lowercase hexadecimal characters")
    digest = sha256_bytes(data)
    if expected_sha256 is not None and not compare_digest(digest, expected_sha256):
        raise ValueError("Input SHA-256 does not match the expected digest")
    analysis = inspect_dxf_bytes(data)
    timestamp = utc_now()
    source = ArtifactManifest(
        artifact_id=new_uuid(),
        project_id=new_uuid(),
        filename=filename,
        media_type="image/vnd.dxf",
        storage_key="dxf-input/source.dxf",
        size_bytes=len(data),
        sha256_hex=digest,
        created_at=timestamp,
    )
    report = {
        "status": "DXF_ANALYSIS_OK",
        "source_artifact": source.model_dump(mode="json"),
        "schema_version": source.schema_version,
        "evaluated_at": to_utc_iso(timestamp),
        "analysis": analysis,
    }
    content = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    manifest = ArtifactManifest(
        artifact_id=new_uuid(),
        project_id=source.project_id,
        filename=_REPORT_NAME,
        media_type="application/json",
        storage_key=f"dxf-file-job/{_REPORT_NAME}",
        size_bytes=len(content),
        sha256_hex=sha256_bytes(content),
        created_at=timestamp,
        source_artifact_ids=(source.artifact_id,),
    )

    return {
        "dxf-input-manifest.json": (source.model_dump_json(indent=2) + "\n").encode(),
        "dxf-analysis-manifest.json": (manifest.model_dump_json(indent=2) + "\n").encode(),
        _REPORT_NAME: content,
    }


def run_dxf_file_job(
    input_dir: Path, filename: str, output_dir: Path, *, expected_sha256: str | None = None
) -> None:
    """Read a bounded snapshot, inspect it, and publish three linked JSON files."""
    data = _read_input(input_dir, filename)
    outputs = build_dxf_outputs(data, filename, expected_sha256=expected_sha256)
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = {output_dir / name: payload for name, payload in outputs.items()}
    for path in paths:
        if os.path.lexists(path):
            raise FileExistsError(f"Output already exists: {path}")

    created = []
    try:
        for path, payload in paths.items():
            with path.open("xb") as stream:
                created.append(path)
                stream.write(payload)
            actual = path.read_bytes()
            if len(actual) != len(payload) or not compare_digest(
                sha256_bytes(actual), sha256_bytes(payload)
            ):
                raise RuntimeError(f"Output failed verification: {path.name}")

        persisted = ArtifactManifest.model_validate_json(
            (output_dir / "dxf-analysis-manifest.json").read_bytes()
        )
        if not artifact_matches_content(
            persisted, (output_dir / _REPORT_NAME).read_bytes()
        ):
            raise RuntimeError("Analysis report does not match its manifest")
    except (OSError, RuntimeError, ValueError):
        for path in reversed(created):
            path.unlink(missing_ok=True)
        raise


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", required=True, type=Path)
    parser.add_argument("--filename", required=True)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--expected-sha256")
    args = parser.parse_args(argv)
    try:
        run_dxf_file_job(
            args.input_dir, args.filename, args.output_dir, expected_sha256=args.expected_sha256
        )
    except (OSError, RuntimeError, ValueError) as error:
        print(f"DXF analysis failed: {error}", file=sys.stderr)
        return 1
    print("DXF_ANALYSIS_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
