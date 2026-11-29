"""Ephemeral bounded plan Jobs and allowlisted downloads for the existing gateway."""

import copy
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from datetime import UTC, datetime
from decimal import Decimal, DecimalException
from pathlib import Path
from uuid import uuid4

from building_ai.building_model.brief import PlanBrief
from building_ai.building_model.plan import BuildingPlan
from building_ai.contracts.jobs import JobRecord, JobStatus, can_transition
from gateway.plan_process import ConfinementError, PlanProcess

ROOT = Path(__file__).resolve().parents[1]
MAX_BODY = 65536
MAX_JOBS = 8
WALL_SECONDS = 60
MAX_OUTPUT = 16 * 1024**2
FILES = (
    "model.json",
    "plan.svg",
    "plan.dxf",
    "validation.json",
    "dxf-validation.json",
    "areas-access.json",
)
JOB_ROUTE = re.compile(r"/plan/jobs/([0-9a-f]{32})(?:/files/([a-zA-Z0-9_./-]+))?")


class PlanError(ValueError):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def default_brief():
    return json.loads(
        (ROOT / "fixtures/plan_mvp/brief.json").read_text(encoding="utf-8")
    )


def validate(data):
    try:
        brief = PlanBrief.model_validate(data)
    except (ValueError, TypeError, DecimalException, OverflowError) as error:
        raise PlanError(
            400,
            "مشخصات Brief معتبر نیست؛ ترتیب حداقل، هدف، حداکثر و واحدها را بررسی کنید.",
        ) from error
    site = brief.project.site
    if not (4 <= site.width_m <= 20 and 4 <= site.length_m <= 20):
        raise PlanError(400, "ابعاد این مسیر محدود باید بین ۴ و ۲۰ متر باشند.")
    if brief.grid_m != Decimal("0.1"):
        raise PlanError(400, "این مسیر فقط شبکهٔ ۰٫۱ متر را پشتیبانی می‌کند.")
    if brief.solve_seconds_per_family > 5:
        raise PlanError(400, "بودجه حل هر خانواده حداکثر ۵ ثانیه است.")
    if any(s.max_area_m2 > 400 or s.max_aspect > 10 for s in brief.spaces):
        raise PlanError(400, "محدودهٔ مساحت یا نسبت ابعاد از سقف این مسیر بیشتر است.")
    if any(
        v > 20
        for v in (
            brief.exterior_wall_m,
            brief.partition_m,
            brief.corridor_clear_width_m,
            brief.door_clear_width_m,
            brief.entry_clear_width_m,
            brief.outside_approach_depth_m,
        )
    ):
        raise PlanError(400, "ابعاد داخلی از سقف ۲۰ متر بیشتر است.")
    return brief


def explain_failure(brief, result):
    reasons = []
    site = brief.project.site
    inner = (site.width_m - 2 * brief.exterior_wall_m) * (
        site.length_m - 2 * brief.exterior_wall_m
    )
    minimum = sum(rule.min_area_m2 for rule in brief.spaces)
    if minimum > inner:
        reasons.append(
            f"مجموع حداقل مساحت فضاها {minimum} مترمربع است؛ سطح داخل دیوار بیرونی فقط {inner} مترمربع است. ابعاد یا حداقل مساحت‌ها را خودتان بازبینی کنید."
        )
    left = brief.entry_center.x - brief.entry_clear_width_m / 2
    right = brief.entry_center.x + brief.entry_clear_width_m / 2
    if left < brief.exterior_wall_m or right > site.width_m - brief.exterior_wall_m:
        reasons.append(
            "دهانه ورودی از محدوده داخلی دیوار بیرون می‌زند؛ مرکز ورودی را با توجه به عرض دهانه و دیوار بازبینی کنید."
        )
    if brief.footprint_policy == "FULL_SITE" and inner > sum(
        rule.max_area_m2 for rule in brief.spaces
    ):
        reasons.append(
            "سقف مساحت فضاها از سطح داخلی زمین کمتر است؛ این نشانه احتمال تعارض پوشش کامل است. "
            "در مرور نیازها می‌توانید اجازه انتخاب سطح ساخت کوچک‌تر را بدهید. هیچ قیدی خودکار تغییر نمی‌کند."
        )
    if any(o["solver"]["status"] == "UNKNOWN" for o in result["options"]):
        reasons.append(
            "حل‌گر در بودجه تعیین‌شده به نتیجه قطعی نرسید؛ این وضعیت اثبات ناممکن بودن نیست."
        )
    if not reasons:
        reasons.append(
            "در سه خانواده محدود این موتور پلان پذیرفته‌شده پیدا نشد؛ این نتیجه به همه طرح‌های معماری تعمیم ندارد."
        )
    return {
        "reasons": reasons,
        "families": [
            {"family": o["family"], "status": o["solver"]["status"]}
            for o in result["options"]
        ],
    }


class PlanService:
    def __init__(self):
        self.temp = tempfile.TemporaryDirectory(prefix="building-ai-plan-")
        self.root = Path(self.temp.name)
        self.lock = threading.RLock()
        self.jobs = {}
        self.process = None
        self.active = None
        self.thread = None
        self.closed = False

    def submit(self, data, *, source_context=None, source_bytes=None):
        brief = validate(data)
        if any(importlib.util.find_spec(m) is None for m in ("ortools", "shapely")):
            raise PlanError(
                503,
                "وابستگی plan نصب نیست؛ uv sync --locked --extra plan را اجرا کنید.",
            )
        with self.lock:
            if self.closed:
                raise PlanError(503, "سرویس در حال توقف است.")
            if self.active is not None:
                raise PlanError(
                    409, "یک Job در حال اجراست؛ پس از پایان دوباره تلاش کنید."
                )
            if len(self.jobs) >= MAX_JOBS:
                raise PlanError(
                    429,
                    "سقف ۸ Job این نشست پر شده؛ خروجی‌ها را دانلود و برنامه را دوباره اجرا کنید.",
                )
            job_uuid = uuid4()
            ident = job_uuid.hex
            folder = self.root / ident
            folder.mkdir()
            (folder / "brief.json").write_text(
                brief.model_dump_json(), encoding="utf-8"
            )
            if source_context is not None:
                (folder / "source.json").write_text(
                    json.dumps(source_context, ensure_ascii=False), encoding="utf-8"
                )
            if source_bytes is not None:
                (folder / "source.dxf").write_bytes(source_bytes)
            job = {
                "id": ident,
                "job_record": JobRecord(
                    job_id=str(job_uuid),
                    project_id=brief.project.project_id,
                    job_kind="design.plan",
                    created_at=datetime.now(UTC),
                    max_agent_tasks=1,
                    max_model_calls=0,
                ).model_dump(mode="json"),
                "state": "QUEUED",
                "transitions": ["QUEUED"],
                "options": [],
                "history": {"status": "DEFERRED"},
                "interactive_undo": "DEFERRED",
                "error": None,
            }
            self.jobs[ident] = job
            self.active = ident
            reply = copy.deepcopy(job)
            self.thread = threading.Thread(
                target=self._execute, args=(ident,), daemon=True
            )
            self.thread.start()
            return reply

    def _state(self, job, value):
        record = JobRecord.model_validate(job["job_record"])
        target = {
            "RUNNING": JobStatus.RUNNING,
            "COMPLETED": JobStatus.COMPLETED,
            "NO_SOLUTION": JobStatus.COMPLETED,
            "FAILED": JobStatus.FAILED,
            "CANCELLED": JobStatus.CANCELLED,
        }[value]
        if record.status == JobStatus.PENDING and target == JobStatus.FAILED:
            target = JobStatus.CANCELLED
        if not can_transition(record.status, target):
            raise ValueError("Invalid operational Job transition")
        job["job_record"] = record.model_copy(update={"status": target}).model_dump(
            mode="json"
        )
        job["state"] = value
        job["transitions"].append(value)

    def _execute(self, ident):
        folder = self.root / ident
        env = {
            k: os.environ[k]
            for k in (
                "PATH",
                "LANG",
                "LC_ALL",
                "TMPDIR",
                "TMP",
                "TEMP",
                "SYSTEMROOT",
                "WINDIR",
            )
            if k in os.environ
        }
        env.update(
            PYTHONUTF8="1",
            OMP_NUM_THREADS="1",
            OPENBLAS_NUM_THREADS="1",
            PYTHONPATH=str(ROOT / "src") + os.pathsep + str(ROOT),
        )
        if os.name == "nt":
            # ezdxf also expands ~ for fonts/cache. Use a job-local profile,
            # not the real user's configuration or private font directories.
            env.update(
                USERPROFILE=str(folder / "profile"),
                XDG_CONFIG_HOME=str(folder / "config"),
                XDG_CACHE_HOME=str(folder / "cache"),
            )
        process = None
        started = time.monotonic()
        try:
            with (
                (folder / "stdout.log").open("wb") as out,
                (folder / "stderr.log").open("wb") as err,
            ):
                with self.lock:
                    job = self.jobs[ident]
                    if self.closed:
                        self._state(job, "CANCELLED")
                        return
                    self._state(job, "RUNNING")
                    process = PlanProcess(
                        [
                            sys.executable,
                            "-m",
                            "gateway.plan_worker",
                            "--brief",
                            str(folder / "brief.json"),
                            "--output",
                            str(folder / "product"),
                        ],
                        cwd=ROOT,
                        env=env,
                        stdout=out,
                        stderr=err,
                    )
                    self.process = process
                try:
                    code = process.wait(timeout=WALL_SECONDS)
                except subprocess.TimeoutExpired:
                    process.kill_tree()
                    process.wait()
                    raise PlanError(
                        504, "زمان اجرای Job از ۶۰ ثانیه بیشتر شد و پردازش متوقف شد."
                    ) from None
            if (
                sum(p.stat().st_size for p in folder.rglob("*") if p.is_file())
                > MAX_OUTPUT
            ):
                raise PlanError(500, "خروجی Job از سقف نگهداری عبور کرد.")
            result_path = folder / "product/run.json"
            if code not in (0, 2) or not result_path.is_file():
                raise PlanError(
                    500,
                    "اجرای موتور ناموفق یا با محدودیت منابع متوقف شد؛ هیچ پلان پذیرفته‌شده‌ای نمایش داده نمی‌شود.",
                )
            result = json.loads(result_path.read_text(encoding="utf-8"))
            if (folder / "source.json").is_file():
                binding = json.loads(
                    (folder / "product/site-validation.json").read_text(
                        encoding="utf-8"
                    )
                )
                if binding["status"] != "PASS":
                    raise PlanError(
                        500, "هندسه با زمین تأییدشده تطبیق ندارد؛ خروجی پذیرفته نشد."
                    )
            summary = self._summary(folder / "product", result)
            with self.lock:
                job.update(
                    summary,
                    limits=json.loads(
                        (folder / "limits.json").read_text(encoding="utf-8")
                    ),
                    elapsed_seconds=time.monotonic() - started,
                    process_usage=process.usage(),
                )
                self._state(
                    job, "COMPLETED" if result["accepted_plan_count"] else "NO_SOLUTION"
                )
        except Exception as error:  # noqa: BLE001 - every child/IO failure must leave a terminal Job state
            with self.lock:
                job = self.jobs[ident]
                job["error"] = (
                    str(error)
                    if isinstance(error, PlanError)
                    else "محدودسازی ایمن پردازش برقرار نشد؛ اجرای بدون محدودیت ممنوع است."
                    if isinstance(error, ConfinementError)
                    else "خطای داخلی اجرای Job؛ خروجی پذیرفته نشده است."
                )
                job["options"] = []
                self._state(job, "FAILED")
        finally:
            with self.lock:
                try:
                    if process:
                        process.close()
                finally:
                    self.process = None
                    self.active = None

    def _summary(self, root, result):
        options = []
        for record in result["options"]:
            if not record["accepted"]:
                continue
            name = f"option-{record['option']}"
            model = BuildingPlan.model_validate_json(
                (root / name / "model.json").read_text(encoding="utf-8")
            )
            rooms = []
            for s in model.floor.spaces:
                points = s.boundary.polygon.vertices
                rooms.append(
                    {
                        "label": s.label,
                        "role": s.role,
                        "area_m2": str(s.area_m2()),
                        "width_m": str(
                            max(p.x for p in points) - min(p.x for p in points)
                        ),
                        "length_m": str(
                            max(p.y for p in points) - min(p.y for p in points)
                        ),
                    }
                )
            options.append(
                {
                    "option": record["option"],
                    "family": record["family"],
                    "rooms": rooms,
                    "files": [f"{name}/{f}" for f in FILES],
                    "version_id": model.design_version.version_id,
                }
            )
        history = {"status": "DEFERRED", "interactive_edit": "DEFERRED"}
        if (root / "diff.json").is_file() and (root / "version-2/model.json").is_file():
            model = BuildingPlan.model_validate_json(
                (root / "version-2/model.json").read_text(encoding="utf-8")
            )
            history.update(
                status="AVAILABLE",
                version_id=model.design_version.version_id,
                parent_version_id=model.design_version.parent_version_id,
                diff=json.loads((root / "diff.json").read_text(encoding="utf-8")),
                note="نمونه تغییر واقعی Backend: حداقل/هدف خواب A به ۱۴ مترمربع؛ ویرایش تعاملی و Undo تعاملی DEFERRED هستند.",
            )
        return {
            "result": result,
            "diagnosis": explain_failure(
                PlanBrief.model_validate_json((root / "brief.json").read_bytes()),
                result,
            )
            if not options
            else None,
            "options": options,
            "history": history,
            "architecture_quality": "NEEDS_DESIGN_REVIEW",
            "daylight_furniture": "UNVERIFIED",
        }

    def get(self, ident):
        with self.lock:
            if ident not in self.jobs:
                raise PlanError(404, "Job پیدا نشد.")
            return copy.deepcopy(self.jobs[ident])

    def file(self, ident, name):
        job = self.get(ident)
        if job["state"] not in {"COMPLETED", "NO_SOLUTION"}:
            raise PlanError(409, "خروجی Job هنوز آماده نیست.")
        allowed = {"brief.json", "run.json", "comparison.json", "undo.json"}
        if (self.root / ident / "product/site-validation.json").is_file():
            allowed.update({"source.json", "site-validation.json"})
        allowed.update(f for o in job["options"] for f in o["files"])
        if job["history"]["status"] == "AVAILABLE":
            allowed.update({"diff.json", "changeset.json", "edited-brief.json"})
            for version in ("version-2", "undo-restored"):
                allowed.update(f"{version}/{f}" for f in FILES)
        if name not in allowed:
            raise PlanError(404, "فایل مجاز پیدا نشد.")
        path = self.root / ident / "product" / name
        if not path.is_file() or not path.resolve().is_relative_to(
            (self.root / ident / "product").resolve()
        ):
            raise PlanError(404, "فایل پیدا نشد.")
        media = {
            ".json": "application/json",
            ".svg": "image/svg+xml",
            ".dxf": "application/octet-stream",
        }[path.suffix]
        return path.read_bytes(), media

    def close(self):
        with self.lock:
            self.closed = True
            process, worker = self.process, self.thread
            if process and process.poll() is None:
                try:
                    process.kill_tree()
                except ProcessLookupError:
                    pass
        if worker:
            worker.join(timeout=5)
        self.temp.cleanup()
