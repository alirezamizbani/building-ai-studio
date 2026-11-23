"""Persistent, bounded CAD jobs. HTTP clients choose accepted options, never paths/code."""

import copy
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

from building_ai.building_model.brief import PlanBrief
from building_ai.building_model.plan import BuildingPlan
from building_ai.verification.plan_check import verify_plan
from gateway.plan_process import PlanProcess
from gateway.plan_service import ROOT, PlanError

CAD_ROUTE = re.compile(r"/plan/cad/jobs/([0-9a-f]{32})(?:/files/([a-z.-]+))?")
BUILD_ROUTE = re.compile(r"/plan/jobs/([0-9a-f]{32})/autocad")
FILES = {
    "model.json",
    "brief.json",
    "plan.dxf",
    "plan.dwg",
    "readback.dxf",
    "readback.json",
    "verification.json",
    "job.json",
    "error.json",
}
WALL_SECONDS = 90


def write_json(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    temporary.replace(path)


class CadService:
    def __init__(self, root: Path):
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        # One Studio owns this output directory at a time, including across processes.
        self.lease = (self.root / ".studio.lock").open("a+b")
        self.lease.seek(0)
        self.lease.write(b"0")
        self.lease.flush()
        self.lease.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(self.lease.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self.lease.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.lease.close()
            raise PlanError(409, "پوشه خروجی CAD در اختیار Studio دیگری است.") from None
        self.lock = threading.RLock()
        self.jobs = {}
        self.active = None
        self.thread = None
        self.closed = False
        self.uncertain = False
        for path in self.root.glob("*/job.json"):
            if not re.fullmatch("[0-9a-f]{32}", path.parent.name):
                continue
            job = json.loads(path.read_text(encoding="utf-8"))
            if job["state"] in {"QUEUED", "RUNNING"}:
                job.update(
                    state="UNKNOWN",
                    error="Studio پیش از ثبت نتیجه متوقف شد؛ خروجی را بررسی کنید.",
                )
                write_json(path, job)
            self.uncertain |= job["state"] == "UNKNOWN"
            self.jobs[path.parent.name] = job

    def list(self):
        with self.lock:
            return {
                "enabled": True,
                "jobs": copy.deepcopy(list(self.jobs.values())),
                "output_root": str(self.root),
                "blocked": self.uncertain,
            }

    def submit(self, plans, ident, option):
        if type(option) is not int:
            raise PlanError(400, "شماره گزینه باید عدد صحیح باشد.")
        job = plans.get(ident)
        if job["state"] != "COMPLETED" or not any(
            o["option"] == option for o in job["options"]
        ):
            raise PlanError(409, "فقط گزینه پذیرفته‌شده یک Job کامل مجاز است.")
        model_bytes = plans.file(ident, f"option-{option}/model.json")[0]
        brief_bytes = plans.file(ident, "brief.json")[0]
        model = BuildingPlan.model_validate_json(model_bytes)
        brief = PlanBrief.model_validate_json(brief_bytes)
        if verify_plan(model, brief)["status"] != "GEOMETRY_PASS":
            raise PlanError(409, "مدل در کنترل مستقل پذیرفته نشد.")
        key = hashlib.sha256(
            ident.encode("ascii") + model_bytes + b"\0" + brief_bytes
        ).hexdigest()[:32]
        with self.lock:
            if key in self.jobs:
                return copy.deepcopy(self.jobs[key])
            if self.closed or self.uncertain:
                raise PlanError(
                    409,
                    "CAD متوقف یا نتیجه قبلی نامشخص است؛ گزارش خروجی را بررسی کنید.",
                )
            if self.active is not None:
                raise PlanError(409, "یک عملیات AutoCAD در حال اجراست.")
            if len(self.jobs) >= 32:
                raise PlanError(429, "سقف ۳۲ خروجی CAD این پوشه پر شده است.")
            if os.name != "nt" or importlib.util.find_spec("win32com") is None:
                raise PlanError(
                    503, "AutoCAD به Windows و extra اختیاری cad نیاز دارد."
                )
            folder = self.root / key
            folder.mkdir(exist_ok=False)
            (folder / "model.json").write_bytes(model_bytes)
            (folder / "brief.json").write_bytes(brief_bytes)
            result = {
                "id": key,
                "plan_job": ident,
                "option": option,
                "state": "QUEUED",
                "error": None,
                "output_dir": str(folder),
                "dwg": str(folder / "plan.dwg"),
            }
            self.jobs[key] = result
            write_json(folder / "job.json", result)
            self.active = key
            self.thread = threading.Thread(
                target=self._execute, args=(key,), daemon=True
            )
            self.thread.start()
            return copy.deepcopy(result)

    def _execute(self, key):
        folder = self.root / key
        started = time.monotonic()
        process = None
        with self.lock:
            job = self.jobs[key]
            job["state"] = "RUNNING"
            write_json(folder / "job.json", job)
        try:
            env = os.environ.copy()
            env.update(
                PYTHONUTF8="1", PYTHONPATH=str(ROOT / "src") + os.pathsep + str(ROOT)
            )
            with (folder / "worker.log").open("wb") as log:
                process = PlanProcess(
                    [
                        sys.executable,
                        "-m",
                        "gateway.cad_worker",
                        "--folder",
                        str(folder),
                    ],
                    cwd=ROOT,
                    env=env,
                    stdout=log,
                    stderr=log,
                )
                try:
                    code = process.wait(timeout=WALL_SECONDS)
                except subprocess.TimeoutExpired:
                    process.kill_tree()
                    process.wait()
                    raise TimeoutError from None
            if code:
                detail = json.loads((folder / "error.json").read_text(encoding="utf-8"))
                raise RuntimeError(f"{detail['type']}: {detail['message']}")
            result = json.loads(
                (folder / "verification.json").read_text(encoding="utf-8")
            )
            if result["status"] != "PASS":
                raise ValueError("DWG verification did not pass")
            with self.lock:
                job.update(
                    state="PASS",
                    verification=result,
                    exit_code=code,
                    process_usage=process.usage(),
                )
        except Exception as error:  # noqa: BLE001 - every worker/IO failure must persist a terminal state
            with self.lock:
                if isinstance(error, TimeoutError):
                    self.uncertain = True
                    job.update(
                        state="UNKNOWN",
                        error="مهلت COM تمام شد؛ AutoCAD ممکن است عملیات را ادامه دهد. اجرای مجدد مسدود است.",
                    )
                else:
                    job.update(state="FAIL", error=str(error)[:2000])
        finally:
            if process:
                try:
                    process.close()
                except OSError:
                    with self.lock:
                        self.uncertain = True
                        job.update(
                            state="UNKNOWN",
                            error="پاک‌سازی پردازش CAD تأیید نشد؛ اجرای جدید مسدود است.",
                        )
            with self.lock:
                job["elapsed_seconds"] = time.monotonic() - started
                write_json(folder / "job.json", job)
                self.active = None

    def get(self, key):
        with self.lock:
            if key not in self.jobs:
                raise PlanError(404, "Job CAD پیدا نشد.")
            return copy.deepcopy(self.jobs[key])

    def file(self, key, name):
        self.get(key)
        path = self.root / key / name
        if (
            name not in FILES
            or not path.is_file()
            or path.is_symlink()
            or path.resolve().parent != (self.root / key)
        ):
            raise PlanError(404, "فایل CAD مجاز پیدا نشد.")
        return path.read_bytes(), "application/json" if name.endswith(
            ".json"
        ) else "application/octet-stream"

    def close(self):
        with self.lock:
            self.closed = True
        # Do not interrupt a save. Worker already has a hard wall-time bound.
        if self.thread:
            self.thread.join(timeout=WALL_SECONDS + 5)
        self.lease.close()
