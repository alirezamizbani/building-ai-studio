"""Local, opt-in LibreDWG process adapter; never execute the uploaded filename."""

import os
import re
import subprocess
import tempfile
import threading
from pathlib import Path

from building_ai.drawing.universal_input import MAX_BYTES

from .plan_process import PlanProcess

_TOOL_ROOT = Path(__file__).resolve().parents[1] / ".local-tools" / "libredwg-0.15"
_lock = threading.Lock()


def converter():
    configured = os.environ.get("BUILDING_AI_DWG_CONVERTER")
    if configured:
        path = Path(configured)
        return path.resolve() if path.is_absolute() and path.is_file() else None
    if os.name == "nt" and _TOOL_ROOT.is_dir():
        matches = list(_TOOL_ROOT.rglob("dwg2dxf.exe"))
        if len(matches) == 1 and matches[0].is_file():
            return matches[0].resolve()
    return None


def read_dwg(data, executable):
    if not re.fullmatch(rb"AC10[0-9]{2}", data[:6]) or not 6 < len(data) <= MAX_BYTES:
        raise ValueError("Invalid DWG signature or size")
    if not _lock.acquire(blocking=False):
        raise ValueError("DWG reader is busy")
    try:
        with tempfile.TemporaryDirectory(prefix="studio-dwg-") as directory:
            root = Path(directory)
            source, output = root / "input.dwg", root / "output.dxf"
            source.write_bytes(data)
            # Fixed filenames and arguments; no shell, user path, uploads to a
            # remote service, repair flags or guessed units.
            env = dict(os.environ)
            env.update(TEMP=str(root), TMP=str(root), TMPDIR=str(root))
            proc = PlanProcess(
                [str(executable), "-o", str(output), str(source)],
                cwd=root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                memory_bytes=512 * 1024**2, cpu_seconds=20,
            )
            try:
                if proc.wait(timeout=25) != 0:
                    raise ValueError("DWG conversion failed")
            except subprocess.TimeoutExpired as error:
                raise ValueError("DWG reader timed out") from error
            finally:
                proc.close()
            if output.is_symlink() or not output.is_file() or output.stat().st_size > MAX_BYTES:
                raise ValueError("Missing or oversized decoded DXF")
            with output.open("rb") as stream:
                decoded = stream.read(MAX_BYTES + 1)
            if not decoded or len(decoded) > MAX_BYTES:
                raise ValueError("Invalid decoded DXF")
            return decoded
    except (OSError, RuntimeError) as error:
        raise ValueError("DWG reader unavailable or failed") from error
    finally:
        _lock.release()
