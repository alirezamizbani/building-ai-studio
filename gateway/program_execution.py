"""General study execution: short admission lock, bounded process, no unsafe fallback."""
import json
import os
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from threading import current_thread
from uuid import uuid4

from gateway.plan_process import ConfinementError, PlanProcess
from gateway.program_contract import REQUEST, check_publication, digest_request

ROOT = Path(__file__).resolve().parents[1]


class StudyExecutionError(ValueError):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


@contextmanager
def admit_study(service):
    with service.lock:
        if service.closed:
            raise StudyExecutionError(503, "سرویس در حال توقف است.")
        if service.active is not None:
            raise StudyExecutionError(409, "یک اجرای طراحی فعال است.")
        service.active = "study:" + uuid4().hex
        service.study_thread = current_thread()
    try:
        yield
    finally:
        with service.lock:
            service.active = None
            service.study_thread = None


def execute_study(service, kind, program, **parameters):
    """Worker owns compute; server owns admission, validation and publication."""
    with tempfile.TemporaryDirectory(prefix="study-", dir=service.root) as name:
        folder = Path(name)
        request = folder / "request.json"
        output = folder / "result.json"
        typed = REQUEST.validate_python({"kind": kind, "program": program, **parameters})
        request.write_text(typed.model_dump_json(), encoding="utf-8")
        env = {k: os.environ[k] for k in ("PATH", "LANG", "LC_ALL", "TMP", "TEMP", "TMPDIR",
                                         "SYSTEMROOT", "WINDIR") if k in os.environ}
        env.update(PYTHONUTF8="1", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1",
                   PYTHONPATH=str(ROOT / "src") + os.pathsep + str(ROOT),
                   USERPROFILE=str(folder / "profile"), HOME=str(folder / "profile"),
                   XDG_CONFIG_HOME=str(folder / "config"), XDG_CACHE_HOME=str(folder / "cache"))
        process = None
        try:
            with (folder / "stdout.log").open("wb") as out, (folder / "stderr.log").open("wb") as err:
                with service.lock:
                    if service.closed:
                        raise StudyExecutionError(503, "سرویس در حال توقف است.")
                    process = PlanProcess([sys.executable, "-m", "gateway.program_worker",
                                           "--request", str(request), "--result", str(output)],
                                          cwd=ROOT, env=env, stdout=out, stderr=err)
                    service.process = process
                try:
                    code = process.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    process.kill_tree()
                    raise StudyExecutionError(504, "بودجه زمانی مطالعه پایان یافت.") from None
            if code != 0 or not output.is_file() or output.stat().st_size > 2 * 1024**2:
                raise StudyExecutionError(500, "پردازش مطالعه ناموفق بود؛ خروجی پذیرفته نشد.")
            report = json.loads(output.read_text(encoding="utf-8"))
            if report["kind"] != kind or report["problem_hash"] != program.digest() or report["request_hash"] != digest_request(typed):
                raise StudyExecutionError(500, "هویت خروجی مطالعه معتبر نیست.")
            check_publication(typed, report["result"])
            return {**report["result"], "execution": {"kind": kind, "problem_hash": program.digest(),
                                                       "request_hash": digest_request(typed), "readback": "PASS",
                                                       "limits": report["limits"], "worker_pid": process.pid,
                                                       "process_usage": process.usage()}}
        except (KeyError, TypeError, ValueError, OSError) as error:
            if isinstance(error, StudyExecutionError):
                raise
            raise StudyExecutionError(500, "خروجی مطالعه یا قرارداد اجرا معتبر نیست.") from error
        except ConfinementError as error:
            raise StudyExecutionError(503, "محدودسازی پردازش برقرار نشد؛ اجرای نامحدود ممنوع است.") from error
        finally:
            with service.lock:
                try:
                    if process:
                        process.close()
                finally:
                    service.process = None
