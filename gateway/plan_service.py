"""Ephemeral bounded plan Jobs and allowlisted downloads for the existing gateway."""

import copy
import importlib.util
import json
import logging
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import nullcontext
from datetime import UTC, datetime
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal, DecimalException
from logging.handlers import RotatingFileHandler
from pathlib import Path
from uuid import uuid4

from building_ai.building_model.brief import PlanBrief, SiteBinding
from building_ai.building_model.plan import BuildingPlan
from building_ai.building_model.spatial_snapshot import (
    bind_child_placement,
    project_plan,
    project_zoning,
)
from building_ai.contracts.jobs import JobRecord, JobStatus, can_transition
from building_ai.design.bevel_plan import generate as generate_bevel
from building_ai.design.bevel_plan import profile as bevel_profile
from building_ai.design.edit_sequence import EditSequence
from building_ai.design.room_swap import RoomSwap, swappable_rooms
from building_ai.design.wall_edit import DividerMove, editable_dividers
from building_ai.design.wall_edit_job import run_divider_edit
from building_ai.drawing.universal_input import witness_matches_source
from building_ai.exporters.bevel_dxf import export as export_bevel
from building_ai.exporters.plan_files import render_share_svg, render_source_frame_dxf
from building_ai.verification.bevel_check import verify as verify_bevel
from gateway.plan_archive import pack, unpack
from gateway.plan_process import ConfinementError, PlanProcess
from gateway.plan_publication import check_plan_publication
from gateway.program_execution import StudyExecutionError, admit_study, execute_study
from gateway.study_archive import ArchiveError, StudyArchive

LOGGER = logging.getLogger(__name__)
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


def study_errors(method):
    from functools import wraps

    @wraps(method)
    def wrapped(self, data):
        try:
            return method(self, data)
        except StudyExecutionError as error:
            raise PlanError(error.status, str(error)) from error

    return wrapped


def default_brief():
    return json.loads((ROOT / "fixtures/plan_mvp/brief.json").read_text(encoding="utf-8"))


def site_defaults(candidate):
    """Suggest editable starting values for the built-in six-room example only."""
    width, length = (Decimal(candidate[k]) for k in ("width_m", "length_m"))
    if max(width, length) > 20:
        return None
    grid = Decimal("0.1")
    entry = (width / 2).quantize(grid, rounding=ROUND_HALF_UP)
    proposal = {"entry_m": str(entry)}
    example = default_brief()
    example_site = example["project"]["site"]
    ratio = width * length / (Decimal(example_site["width_m"]) * Decimal(example_site["length_m"]))
    if ratio <= 1:
        return proposal
    # A full-span corridor must respect the same aspect ceiling as the rooms.
    clear_span = max(width, length) - 2 * Decimal(example["exterior_wall_m"])
    corridor = max(Decimal(example["corridor_clear_width_m"]),
                   (clear_span / 10).quantize(grid, rounding=ROUND_CEILING))
    for rule in example["spaces"]:
        target = Decimal(rule["target_area_m2"]) * ratio
        limit = Decimal(rule["max_area_m2"]) * ratio * Decimal("1.5")
        rule.update(target_area_m2=str(target.quantize(grid)),
                    max_area_m2=str(limit.to_integral_value(rounding=ROUND_CEILING)),
                    max_aspect="10" if rule["role"] == "circulation" else "4")
    proposal.update(spaces=example["spaces"], corridor_clear_width_m=str(corridor))
    return proposal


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


class PlanService:
    def __init__(self, project_store=None, diagnostics_dir=None):
        # Detailed worker diagnostics are opt-in and never exposed by the HTTP API.
        self.diagnostic_logger = None
        self.diagnostic_handler = None
        if diagnostics_dir is not None:
            directory = Path(diagnostics_dir)
            directory.mkdir(parents=True, exist_ok=True, mode=0o700)
            handler = RotatingFileHandler(directory / "plan-errors.log", maxBytes=1024**2,
                                          backupCount=2, encoding="utf-8")
            handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
            self.diagnostic_logger = logging.getLogger(f"building_ai.local_diagnostics.{id(self)}")
            self.diagnostic_logger.propagate = False
            self.diagnostic_logger.addHandler(handler)
            self.diagnostic_handler = handler
        self.archive = StudyArchive(project_store) if project_store is not None else None
        self.temp = tempfile.TemporaryDirectory(prefix="building-ai-plan-")
        self.root = Path(self.temp.name)
        self.lock = threading.RLock()
        self.jobs = {}
        self.tool_proposals = {}
        self.site_refs = {}
        self.bevel_slot = threading.Lock()
        self.program_studies = {}
        self.zoning_studies = {}
        self.process = None
        self.active = None
        self.thread = None
        self.study_thread = None
        self.closed = False

    def register_site(self, report):
        candidate = report.get("site_candidate")
        witness = report.get("evidence", {}).get("site_scale_witness", {})
        if candidate is not None and witness_matches_source(witness, report["source"]["sha256"]):
            with self.lock:
                ref = uuid4().hex
                binding = {k: copy.deepcopy(v) for k, v in candidate.items() if k != "status"}
                binding.update(source_sha256=report["source"]["sha256"], filename=report["source"]["filename"])
                self.site_refs[ref] = (binding, copy.deepcopy(witness))
                candidate["site_ref"] = ref
                report["site_defaults"] = site_defaults(candidate)
                if site := bevel_profile(witness):
                    report["bevel_site"] = site
                while len(self.site_refs) > 128:
                    del self.site_refs[next(iter(self.site_refs))]
        return report

    def bevel_concept(self, data):
        """A separate bounded concept. Never pass it off as an accepted rectangle job."""
        if (not isinstance(data, dict)
                or not {"site_ref", "entry_m"} <= data.keys()
                or set(data) - {"site_ref", "entry_m", "request"}
                or not isinstance(data["site_ref"], str)
                or type(data["entry_m"]) not in (int, float)
                or not isinstance(data.get("request", ""), str)
                or len(data.get("request", "")) > 1000):
            raise PlanError(400, "شناسه زمین، محل ورود و درخواست معماری اختیاری معتبر لازم است.")
        with self.lock:
            stored = self.site_refs.get(data["site_ref"])
        if not stored:
            raise PlanError(400, "زمین پیدا نشد. دوباره نقشه را انتخاب کنید.")
        binding, witness = stored
        site = bevel_profile(witness)
        if not site or not witness_matches_source(witness, binding["source_sha256"]):
            raise PlanError(400, "این زمین دو پخ شمالی معتبر ندارد.")
        if not self.bevel_slot.acquire(blocking=False):
            raise PlanError(409, "طرح قبلی هنوز در حال بررسی است.")
        try:
            if not 0.8 <= data["entry_m"] <= site["width_m"] - 0.8:
                raise PlanError(422, "محل ورودی خارج از محدوده است.")
            preferences = {"targets_m2": {}, "kitchen_side": None}
            request = data.get("request", "").strip()
            if request:
                from gateway.bevel_assistant import interpret

                preferences = interpret(request, site, float(witness["parcel_area_m2"]))
            options, accepted_sides = [], set()
            checked, rejected = 0, 0
            for option in generate_bevel(site, data["entry_m"],
                                         **preferences, all_candidates=True):
                side = option["kitchen_side"]
                if side in accepted_sides:
                    continue
                checked += 1
                try:
                    content = export_bevel(site, option, witness["insunits"])
                    areas = verify_bevel(witness, site, option, data["entry_m"], content)
                except (ValueError, ArithmeticError):
                    rejected += 1
                    continue
                accepted_sides.add(side)
                options.append({**option, "areas": areas, "dxf": content})
            if not options:
                raise PlanError(422, "هیچ گزینه شش‌ضلعی از بررسی مستقل هندسه و DXF عبور نکرد.")
            return {"scope": "SIX_EDGE_CONCEPT", "source_sha256": binding["source_sha256"],
                    "site_ref": data["site_ref"], "options": options,
                    "preferences": preferences, "model_calls": int(bool(request)),
                    "review": {"checked": checked, "rejected": rejected,
                               "accepted": len(options)}}
        except PlanError:
            raise
        except (ValueError, ArithmeticError, OverflowError) as error:
            raise PlanError(422, "طرح شش‌ضلعی یا فایل آن تأیید نشد. محل ورودی را بررسی کنید.") from error
        finally:
            self.bevel_slot.release()

    def _archive_study(self, kind, result, provenance):
        if self.archive is None:
            return {**result, "archive": {"status": "DISABLED"}}
        try:
            stored = self.archive.append(kind, {"result": result, "provenance": provenance})
        except (ArchiveError, sqlite3.Error, ValueError, OSError) as error:
            raise PlanError(500, "ذخیره مطالعه ناموفق بود؛ نتیجه جدید منتشر نشد.") from error
        return {**result, "archive": {"status": "SAVED", **stored}}

    def archive_list(self):
        if self.archive is None:
            return {"status": "DISABLED", "studies": []}
        try:
            return {"status": "READY", "studies": self.archive.recent()}
        except (sqlite3.Error, OSError) as error:
            raise PlanError(500, "خواندن تاریخچه ناموفق بود.") from error

    def archive_read(self, ident):
        if self.archive is None:
            raise PlanError(404, "ذخیره‌سازی دائمی فعال نیست.")
        try:
            value = self.archive.read(ident)
        except (ArchiveError, sqlite3.Error, ValueError, OSError) as error:
            raise PlanError(500, "یکپارچگی یا نسخه مطالعه ذخیره‌شده معتبر نیست.") from error
        if value is None:
            raise PlanError(404, "مطالعه ذخیره‌شده پیدا نشد.")
        return value

    @study_errors
    def propose_design_tool(self, data):
        from gateway.design_tool_assistant import (
            JointIntent,
            SequenceIntent,
            experience_key,
            interpret,
            reuse_experience,
            select_operation,
        )

        if (not isinstance(data, dict) or set(data) != {
            "message", "history", "job_id", "option", "parent_digest", "selected_space_id"
        } or not isinstance(data["message"], str) or not 1 <= len(data["message"].strip()) <= 2000
                or not isinstance(data["history"], list) or len(data["history"]) > 6
                or any(not isinstance(item, str) or len(item) > 2000 for item in data["history"])
                or not isinstance(data["job_id"], str) or type(data["option"]) is not int
                or not isinstance(data["parent_digest"], str)
                or data["selected_space_id"] is not None and not isinstance(data["selected_space_id"], str)):
            raise PlanError(400, "مشخصات درخواست ابزار معتبر نیست.")
        with admit_study(self):
            job = self.get(data["job_id"])
            if job["state"] != "COMPLETED" or job.get("publication", {}).get("status") != "PASS":
                raise PlanError(409, "نسخه فعال پذیرفته نشده است.")
            if data["option"] not in {o["option"] for o in job["options"]}:
                raise PlanError(400, "گزینه فعال معتبر نیست.")
            root = self.root / job["id"] / "product"
            brief = PlanBrief.model_validate_json((root / "brief.json").read_bytes())
            check_plan_publication(root, job["result"], brief)
            parent = BuildingPlan.model_validate_json(
                (root / f"option-{data['option']}/model.json").read_bytes())
            if parent.digest() != data["parent_digest"]:
                raise PlanError(409, "نسخه فعال تغییر کرده است.")
            if data["selected_space_id"] is not None and data["selected_space_id"] not in {
                s.element.element_id for s in parent.floor.spaces
            }:
                raise PlanError(400, "فضای منتخب متعلق به مدل فعال نیست.")
        # Language interpretation has its own admission lock; do not hold the
        # shared design compute slot while waiting for the local model.
        intent, origin, questions = interpret(data["message"], data["history"], parent, data["selected_space_id"])
        if intent is None:
            return {"status": "CLARIFY", "origin": origin, "questions": questions, "proposal": None}
        with admit_study(self):
            current = self.get(data["job_id"])
            if current.get("result") != job["result"] or current.get("publication") != job["publication"]:
                raise PlanError(409, "نسخه فعال هنگام تحلیل تغییر کرده است.")
            reread = BuildingPlan.model_validate_json(
                (root / f"option-{data['option']}/model.json").read_bytes())
            if reread.digest() != parent.digest():
                raise PlanError(409, "هندسه مدل هنگام تحلیل تغییر کرده است.")
            operation = None
            key = None
            if isinstance(intent, (SequenceIntent, JointIntent)) and self.archive is not None:
                key = experience_key(parent, intent)
                try:
                    record = self.archive.read_experience(key)
                    if record:
                        operation = reuse_experience(parent, brief, intent, record)
                except (ArchiveError, sqlite3.Error, ValueError, KeyError, TypeError, ArithmeticError):
                    operation = None  # Corrupt or obsolete cases cannot bypass fresh planning.
            if operation is None:
                operation = select_operation(parent, brief, intent)
            if operation is None:
                return {"status": "NO_SCOPED_PROPOSAL", "origin": origin, "questions": [
                    "در محدوده عملگرهای فعلی تغییر معتبر پیدا نشد؛ این نتیجه اثبات ناممکن بودن طراحی نیست."
                ], "proposal": None}
            tool, command, child, evidence = operation
            before = {s.role: s.area_m2() for s in parent.floor.spaces}
            affected = [s for s in child.floor.spaces if s.element.element_id in evidence["affected_spaces"]]
            changes = [{"role": s.role, "before_area_m2": str(before[s.role]),
                        "after_area_m2": str(s.area_m2()),
                        "delta_area_m2": str(s.area_m2() - before[s.role])} for s in affected]
            proposal_id = uuid4().hex
            proposal = {"id": proposal_id, "tool": tool, "intent": intent.model_dump(mode="json"),
                        "job_id": job["id"], "option": data["option"], "parent_digest": parent.digest(),
                        "preview_child_digest": child.digest(), "changes": changes,
                        "command": command.model_dump(mode="json"),
                        "preview_scope": "GEOMETRY_PASS_NOT_PUBLISHED",
                        "preview_snapshot": project_plan(child).model_dump(mode="json"),
                        "ranking": evidence.get("ranking"), "planning": evidence.get("planning"), "origin": origin,
                        "search": evidence.get("search"), "experience_key": key,
                        "experience": evidence.get("experience", "NEW_SEARCH" if key else "NOT_ENABLED")}
            with self.lock:
                now = time.monotonic()
                self.tool_proposals = {
                    k: v for k, v in self.tool_proposals.items()
                    if v["state"] != "PROPOSED" or v["expires"] > now
                }
                if len(self.tool_proposals) >= 32:
                    # Only forget settled records, never an approved in-flight action.
                    settled = next((k for k, v in self.tool_proposals.items()
                                    if v["state"] in {"COMMITTED", "REJECTED", "FAILED"}), None)
                    if settled is None:
                        raise PlanError(429, "سقف پیشنهادهای فعال پر شده است.")
                    del self.tool_proposals[settled]
                self.tool_proposals[proposal_id] = {
                    "expires": now + 300, "proposal": copy.deepcopy(proposal),
                    "state": "PROPOSED", "transitions": ["PROPOSED"],
                }
            return {"status": "TOOL_PROPOSED", "origin": origin, "questions": [], "proposal": proposal}

    @study_errors
    def apply_design_tool(self, data):
        if (not isinstance(data, dict) or set(data) != {"proposal_id", "job_id", "option", "parent_digest"}
                or not isinstance(data["proposal_id"], str)
                or not isinstance(data["job_id"], str) or type(data["option"]) is not int
                or not isinstance(data["parent_digest"], str)):
            raise PlanError(400, "درخواست تأیید ابزار معتبر نیست.")
        def lookup():
            record = self.tool_proposals.get(data["proposal_id"])
            if record is None:
                raise PlanError(409, "پیشنهاد پیدا نشد؛ پیشنهاد جدید بگیرید.")
            proposal = record["proposal"]
            if any(proposal[key] != data[key] for key in ("job_id", "option", "parent_digest")):
                raise PlanError(409, "پیشنهاد متعلق به نسخه یا گزینه فعال نیست.")
            return record

        def settled(record):
            if record["state"] in {"COMMITTED", "REJECTED"}:
                outcome = record["outcome"]
                if record["state"] == "COMMITTED" and outcome["job"]["id"] not in self.jobs:
                    raise PlanError(410, "نتیجه قبلاً ثبت و از نشست آزاد شده است؛ نسخه ذخیره‌شده را باز کنید.")
                return copy.deepcopy(outcome)
            if record["state"] == "FAILED":
                raise PlanError(record["error_status"], record["error"])
            return None

        # A retry of a settled confirmation is a read, not another edit.
        with self.lock:
            record = lookup()
            outcome = settled(record)
            if outcome is not None:
                return outcome
        with admit_study(self):
            with self.lock:
                record = lookup()
                outcome = settled(record)
                if outcome is not None:
                    return outcome
                if record["state"] != "PROPOSED" or record["expires"] <= time.monotonic():
                    raise PlanError(409, "پیشنهاد منقضی یا در حال اجرا است.")
                if len(self.jobs) >= MAX_JOBS:
                    raise PlanError(429, "ظرفیت نشست پر است؛ ابتدا یک اجرای ذخیره‌شده را آزاد کنید.")
                proposal = record["proposal"]
                record["state"] = "EXECUTING"
                record["transitions"].extend(["APPROVED", "EXECUTING"])
            payload = {"job_id": proposal["job_id"], "option": proposal["option"], "command": proposal["command"]}
            trace = {k: copy.deepcopy(proposal[k]) for k in (
                "id", "origin", "intent", "tool", "parent_digest", "preview_child_digest", "ranking", "planning",
                "search", "experience"
            )}
            try:
                result = self._edit_plan(
                    payload, room_swap=proposal["tool"] == "ROOM_SWAP",
                    sequence=proposal["tool"] == "EDIT_SEQUENCE",
                    expected_child_digest=proposal["preview_child_digest"],
                    admitted=True, tool_trace=trace,
                )
            except Exception as error:
                # Terminal errors are retained; do not silently repeat an uncertain edit.
                with self.lock:
                    record["state"] = "FAILED"
                    record["transitions"].append("FAILED")
                    record["error_status"] = error.status if isinstance(error, PlanError) else 500
                    record["error"] = str(error) if isinstance(error, PlanError) else "اجرای ابزار ناموفق بود."
                if isinstance(error, PlanError):
                    raise
                raise PlanError(500, "اجرای ابزار ناموفق بود.") from error
            if result["status"] == "EDIT_ACCEPTED" and proposal.get("experience_key") and self.archive is not None:
                key = proposal["experience_key"]
                try:
                    self.archive.record_experience(key, {
                        "key": key, "tool": proposal["tool"], "command": proposal["command"],
                        "child_digest": proposal["preview_child_digest"],
                        "search": proposal["search"], "planning": proposal["planning"],
                    })
                    result["experience_storage"] = "STORED"
                except (ArchiveError, sqlite3.Error, ValueError, TypeError, OSError):
                    result["experience_storage"] = "NOT_STORED"
            with self.lock:
                if result["status"] == "EDIT_ACCEPTED":
                    record["transitions"].extend(["VERIFIED", "COMMITTED"])
                    record["state"] = "COMMITTED"
                else:
                    record["transitions"].append("REJECTED")
                    record["state"] = "REJECTED"
                result["operation"] = {"id": proposal["id"], "state": record["state"],
                                       "transitions": list(record["transitions"])}
                record["outcome"] = copy.deepcopy(result)
                return result

    @study_errors
    def edit_divider(self, data):
        return self._edit_plan(data, room_swap=False)

    @study_errors
    def edit_room_swap(self, data):
        return self._edit_plan(data, room_swap=True)

    def _edit_plan(self, data, *, room_swap, sequence=False, expected_child_digest=None, admitted=False, tool_trace=None):
        if (not isinstance(data, dict) or set(data) != {"job_id", "option", "command"}
                or not isinstance(data["job_id"], str) or type(data["option"]) is not int):
            raise PlanError(400, "مشخصات ویرایش معتبر نیست.")
        with (nullcontext() if admitted else admit_study(self)):
            parent_job = self.get(data["job_id"])
            if parent_job["state"] != "COMPLETED" or parent_job.get("publication", {}).get("status") != "PASS":
                raise PlanError(409, "نسخه والد پذیرفته نشده است.")
            if data["option"] not in {o["option"] for o in parent_job["options"]}:
                raise PlanError(400, "گزینه والد معتبر نیست.")
            with self.lock:
                if len(self.jobs) >= MAX_JOBS:
                    raise PlanError(429, "سقف اجرای نشست پر شده است؛ یک نسخه ذخیره‌شده غیرفعال را از تاریخچه آزاد کنید.")
            base = self.root / parent_job["id"] / "product"
            try:
                brief = PlanBrief.model_validate_json((base / "brief.json").read_bytes())
                check_plan_publication(base, parent_job["result"], brief)
                parent = BuildingPlan.model_validate_json(
                    (base / f"option-{data['option']}/model.json").read_bytes())
                command_type = EditSequence if sequence else RoomSwap if room_swap else DividerMove
                command = command_type.model_validate(data["command"])
                if parent.digest() != command.parent_digest:
                    raise PlanError(409, "نسخه والد تغییر کرده است؛ گزینه را دوباره انتخاب کنید.")
            except PlanError:
                raise
            except (ValueError, KeyError, TypeError, OSError) as error:
                raise PlanError(400, "درخواست یا شواهد والد معتبر نیست.") from error
            with tempfile.TemporaryDirectory(prefix="edit-", dir=self.root) as temporary:
                root = Path(temporary) / "product"
                try:
                    result, evidence = run_divider_edit(parent, brief, command, root)
                    if result is None:
                        return {"status": "EDIT_REJECTED", "evidence": evidence}
                    if expected_child_digest is not None and evidence["child_digest"] != expected_child_digest:
                        raise ValueError("Applied operation differs from approved preview")
                    publication = check_plan_publication(root, result, brief)
                    summary = self._summary(root, result)
                except (ValueError, KeyError, TypeError, OSError, ArithmeticError) as error:
                    raise PlanError(400, "ویرایش خارج از دامنه مجاز یا شواهد آن نامعتبر است.") from error
                with self.lock:
                    if self.closed:
                        raise PlanError(503, "سرویس در حال توقف است.")
                    ident = uuid4()
                    job = {
                        "id": ident.hex,
                        "job_record": JobRecord(job_id=str(ident), project_id=brief.project.project_id,
                                                job_kind="design.edit_sequence" if sequence else "design.room_swap" if room_swap else "design.divider_edit", created_at=datetime.now(UTC),
                                                max_agent_tasks=len(command.steps) if sequence else 1, max_model_calls=0).model_dump(mode="json"),
                        "state": "QUEUED", "transitions": ["QUEUED"],
                        "site_binding": parent_job["site_binding"],
                        "site_scale_witness": parent_job["site_scale_witness"],
                        "interactive_undo": "DEFERRED", "error": None,
                        "parent_job_id": parent_job["id"], "parent_option": data["option"],
                        **summary, "publication": publication,
                    }
                    if tool_trace is not None:
                        job["assistant_tool_trace"] = tool_trace
                    self._state(job, "RUNNING")
                    destination = self.root / ident.hex
                    destination.mkdir()
                    try:
                        shutil.move(str(root), str(destination / "product"))
                        (destination / "brief.json").write_text(brief.model_dump_json(), encoding="utf-8")
                    except OSError:
                        shutil.rmtree(destination, ignore_errors=True)
                        raise
                    self._state(job, "COMPLETED")
                    self.jobs[ident.hex] = job
                    return {"status": "EDIT_ACCEPTED", "job": copy.deepcopy(job), "evidence": evidence}

    @study_errors
    def save_plan(self, data):
        if self.archive is None:
            raise PlanError(409, "ذخیره دائمی فعال نیست؛ Studio را با --project-store اجرا کنید.")
        if (not isinstance(data, dict) or not {"job_id", "option"} <= data.keys() or set(data) - {"job_id", "option", "parent_id"}
                or not isinstance(data["job_id"], str) or type(data["option"]) is not int):
            raise PlanError(400, "شناسه اجرا یا گزینه معتبر نیست.")
        with admit_study(self):
            job = self.get(data["job_id"])
            if job["state"] != "COMPLETED" or job.get("publication", {}).get("status") != "PASS":
                raise PlanError(409, "فقط اجرای پذیرفته‌شده قابل ذخیره است.")
            root = self.root / job["id"] / "product"
            try:
                brief = PlanBrief.model_validate_json((root / "brief.json").read_bytes())
                snapshot = pack(root, job, brief, data["option"])
                parent_id = data.get("parent_id")
                if parent_id is not None:
                    if not isinstance(parent_id, str) or not re.fullmatch(r"[0-9a-f]{32}", parent_id):
                        raise ValueError("Invalid parent revision")
                    parent = self.archive.read(parent_id)
                    if parent is None or parent["kind"] != "plan_revision":
                        raise ValueError("Parent revision not found")
                    parent_job = parent["snapshot"]["job"]
                    if (parent_job["job_record"]["project_id"] != job["job_record"]["project_id"]
                            or parent_job.get("site_binding") != job.get("site_binding")):
                        raise ValueError("Parent belongs to another project or site")
                saved = self.archive.append("plan_revision", snapshot, parent_id=parent_id)
            except (ArchiveError, sqlite3.Error, ValueError, OSError, KeyError, TypeError) as error:
                raise PlanError(400, "نسخه انتخابی یا شواهد ذخیره‌سازی معتبر نیست.") from error
            return {"status": "SAVED", **saved, **self.archive.revision_links(saved["id"])}

    @study_errors
    def release_saved_plan(self, data):
        """Reclaim a live slot only when the exact accepted result is durable."""
        if (not isinstance(data, dict) or set(data) != {"id"}
                or not isinstance(data["id"], str) or not re.fullmatch(r"[0-9a-f]{32}", data["id"])):
            raise PlanError(400, "شناسه نسخه ذخیره‌شده معتبر نیست.")
        with admit_study(self):
            saved = self.archive_read(data["id"])
            if saved["kind"] != "plan_revision":
                raise PlanError(400, "فقط نسخه ذخیره‌شده پلان قابل آزادسازی است.")
            snapshot = saved["snapshot"]
            ident = snapshot["job"]["id"]
            with self.lock:
                if ident not in self.jobs:
                    return {"status": "ALREADY_RELEASED", "job_id": ident, "archive_id": saved["id"]}
                job = self.jobs[ident]
                root = self.root / ident / "product"
                try:
                    brief = PlanBrief.model_validate_json((root / "brief.json").read_bytes())
                    current = pack(root, job, brief, snapshot["selected"])
                    if current["files"] != snapshot["files"] or current["job"]["result"] != snapshot["job"]["result"]:
                        raise ValueError("Archived model or deliverables differ")
                except (ValueError, KeyError, TypeError, OSError) as error:
                    raise PlanError(409, "نسخه ذخیره‌شده با اجرای فعال منطبق نیست؛ هیچ داده‌ای حذف نشد.") from error
                tombstone = self.root / ("released-" + uuid4().hex)
                (self.root / ident).rename(tombstone)
                del self.jobs[ident]
                for key in list(self.tool_proposals):
                    record = self.tool_proposals[key]
                    if record["state"] == "PROPOSED" and record["proposal"]["job_id"] == ident:
                        del self.tool_proposals[key]
                shutil.rmtree(tombstone, ignore_errors=True)
                return {"status": "RELEASED", "job_id": ident, "archive_id": saved["id"],
                        "live_jobs": len(self.jobs), "capacity": MAX_JOBS}

    @study_errors
    def restore_plan(self, data):
        if (not isinstance(data, dict) or set(data) != {"id"}
                or not isinstance(data["id"], str) or not re.fullmatch(r"[0-9a-f]{32}", data["id"])):
            raise PlanError(400, "شناسه نسخه ذخیره‌شده معتبر نیست.")
        with admit_study(self):
            saved = self.archive_read(data["id"])
            if saved["kind"] != "plan_revision":
                raise PlanError(400, "این مطالعه نسخه پلان تفصیلی نیست.")
            with tempfile.TemporaryDirectory(prefix="restore-", dir=self.root) as temporary:
                root = Path(temporary) / "product"
                try:
                    job, brief, publication, selected = unpack(saved["snapshot"], root)
                    if JobRecord.model_validate(job["job_record"]).job_id.replace("-", "") != job["id"]:
                        raise ValueError("Saved job identity mismatch")
                    binding = brief.site_binding.model_dump(mode="json") if brief.site_binding else None
                    witness = job.get("site_scale_witness")
                    if job.get("site_binding") != binding or (
                        binding and (not witness_matches_source(witness, binding["source_sha256"]))
                    ):
                        raise ValueError("Saved site binding mismatch")
                    summary = self._summary(root, job["result"])
                except (ValueError, KeyError, TypeError, OSError) as error:
                    raise PlanError(500, "بازخوانی مستقل نسخه ذخیره‌شده ناموفق بود.") from error
                with self.lock:
                    ident = job["id"]
                    existing = self.jobs.get(ident)
                    if existing is None:
                        if len(self.jobs) >= MAX_JOBS:
                            raise PlanError(429, "سقف اجرای نشست پر شده؛ یک نسخه ذخیره‌شده غیرفعال را آزاد کنید.")
                        destination = self.root / ident
                        if destination.exists():
                            raise PlanError(409, "مسیر نسخه در نشست اشغال شده است.")
                        destination.mkdir()
                        try:
                            shutil.move(str(root), str(destination / "product"))
                            (destination / "brief.json").write_text(brief.model_dump_json(), encoding="utf-8")
                        except OSError:
                            shutil.rmtree(destination, ignore_errors=True)
                            raise
                        self.jobs[ident] = {**job, **summary, "publication": publication}
                    else:
                        # Keep a live result immutable; verify exact archived files before reuse.
                        live = self.root / ident / "product"
                        if existing.get("result") != job["result"] or any(
                            not (live / name).is_file()
                            or (live / name).read_bytes() != (root / name).read_bytes()
                            for name in saved["snapshot"]["files"]
                        ):
                            raise PlanError(409, "نسخه موجود با نسخه ذخیره‌شده متفاوت است.")
                    ref = None
                    if binding:
                        ref = uuid4().hex
                        self.site_refs[ref] = (copy.deepcopy(binding), copy.deepcopy(witness))
                        while len(self.site_refs) > 128:
                            del self.site_refs[next(iter(self.site_refs))]
                    return {"job": copy.deepcopy(self.jobs[ident]), "brief": brief.model_dump(mode="json"),
                            "site_ref": ref, "selected": selected, "archive_id": saved["id"],
                            "source_file_restored": False, **self.archive.revision_links(saved["id"])}

    @study_errors
    def allocate_program(self, data):
        """Bounded first hierarchical slice, sharing the Studio admission lock."""
        from building_ai.building_model.spatial_program import SpatialProgram
        if not isinstance(data, dict) or set(data) != {"program", "site_ref"} or not isinstance(data["program"], dict):
            raise PlanError(400, "برنامه فضایی معتبر نیست.")
        draft = copy.deepcopy(data["program"])
        if draft.get("source_sha256") is not None:
            raise PlanError(400, "شاهد زمین باید از سرور تأیید شود.")
        with admit_study(self):
            ref = data["site_ref"]
            if ref is not None:
                stored = self.site_refs.get(ref) if isinstance(ref, str) else None
                if stored is None:
                    raise PlanError(400, "زمین تأییدشده پیدا نشد.")
                binding, witness = stored
                if witness.get("status") != "PASS":
                    raise PlanError(400, "مقیاس زمین تأیید نشده است.")
                if witness.get("scope") == "INTERIOR_RECTANGLE_ONLY":
                    raise PlanError(400, "این محدوده تنها برای پلان یک‌طبقه تأیید شده است؛ مساحت قطعه نامنظم برای مطالعه ظرفیت پشتیبانی نمی‌شود.")
                area = Decimal(binding["width_m"]) * Decimal(binding["length_m"])
                if Decimal(str(draft.get("site_area_m2"))) != area:
                    raise PlanError(400, "مساحت با زمین تأییدشده متفاوت است.")
                draft["source_sha256"] = binding["source_sha256"]
            try:
                program = SpatialProgram.model_validate(draft)
            except (ValueError, TypeError, DecimalException, OverflowError) as error:
                raise PlanError(400, "قیود برنامه فضایی یا ظرفیت طبقات معتبر نیست.") from error
            if importlib.util.find_spec("ortools") is None:
                raise PlanError(503, "موتور محلی CP-SAT در دسترس نیست.")
            execution = execute_study(self, "allocation", program)
            results = execution["results"]
            study_ref = uuid4().hex
            result = self._archive_study("allocation", {
                "program": program.model_dump(mode="json"), "problem_hash": program.digest(),
                "study_ref": study_ref, "results": results, "status": "AREA_STUDY_ONLY",
                "geometry_status": "NOT_RUN", "execution": execution["execution"],
            }, {"site": {"binding": binding, "witness": witness} if ref is not None else None})
            self.program_studies[study_ref] = (program, copy.deepcopy(results), ref)
            while len(self.program_studies) > 16:
                del self.program_studies[next(iter(self.program_studies))]
            return result

    @study_errors
    def zone_program(self, data):
        """Realize one previously verified allocation; never accept client geometry."""
        from building_ai.building_model.zoning import ZoningEnvelope

        if (not isinstance(data, dict) or not {"study_ref", "strategy", "envelope"} <= data.keys()
                or set(data) - {"study_ref", "strategy", "envelope", "allow_reallocation"}
                or type(data.get("allow_reallocation", False)) is not bool):
            raise PlanError(400, "درخواست جانمایی معتبر نیست.")
        if not isinstance(data["study_ref"], str) or data["strategy"] not in ("BALANCED", "GROUPED"):
            raise PlanError(400, "شناسه مطالعه یا راهبرد معتبر نیست.")
        try:
            envelope = ZoningEnvelope.model_validate(data["envelope"])
        except (ValueError, TypeError, DecimalException, OverflowError) as error:
            raise PlanError(400, "ابعاد محدوده جانمایی معتبر نیست؛ شبکه ۰٫۵ متر و ضلع ۱ تا ۱۰۰ متر.") from error
        with admit_study(self):
            study = self.program_studies.get(data["study_ref"])
            if study is None:
                raise PlanError(400, "مطالعه پیدا نشد؛ تخصیص را دوباره اجرا کنید.")
            program, results, ref = study
            allocation = next((r for r in results if r["strategy"] == data["strategy"] and r["status"] == "ALLOCATION_PASS"), None)
            if allocation is None:
                raise PlanError(400, "تخصیص پذیرفته‌شده برای این راهبرد وجود ندارد.")
            if ref is not None:
                stored = self.site_refs.get(ref)
                if stored is None or stored[0]["source_sha256"] != program.source_sha256:
                    raise PlanError(400, "شاهد زمین دیگر موجود نیست؛ فایل را دوباره تأیید کنید.")
                binding = stored[0]
                if envelope.width_m > Decimal(binding["width_m"]) or envelope.length_m > Decimal(binding["length_m"]):
                    raise PlanError(400, "محدوده از ابعاد زمین تأییدشده بزرگ‌تر است.")
            alternatives = [r for r in results if r["status"] == "ALLOCATION_PASS" and r is not allocation]
            result = execute_study(self, "zoning", program, allocation=allocation, alternatives=alternatives,
                                   envelope=envelope.model_dump(mode="json"),
                                   allow_reallocation=data.get("allow_reallocation", False))
            zoning_ref = None
            if result["status"] == "ZONING_PASS":
                zoning_ref = uuid4().hex
                result["spatial_snapshot"] = project_zoning(program, result, identity_scope=data["study_ref"]).model_dump(mode="json")
                for candidate in result.get("alternatives", []):
                    candidate["spatial_snapshot"] = project_zoning(program, candidate, identity_scope=data["study_ref"]).model_dump(mode="json")
            response = self._archive_study("zoning", {**result, "study_ref": data["study_ref"],
                    "strategy": data["strategy"], "zoning_ref": zoning_ref,
                    "site_scope": "LOCAL_RECTANGLE_SIZE_ONLY" if ref else "MANUAL_ENVELOPE_ONLY"},
                    {"program": program.model_dump(mode="json"), "selected_allocation": allocation,
                     "site": {"binding": binding, "witness": stored[1]} if ref is not None else None})
            if zoning_ref is not None:
                self.zoning_studies[zoning_ref] = (data["study_ref"], copy.deepcopy(result))
                while len(self.zoning_studies) > 16:
                    del self.zoning_studies[next(iter(self.zoning_studies))]
            return response

    @study_errors
    def subdivide_zone(self, data):
        """Derive a child program from one accepted parent rectangle."""
        from building_ai.building_model.spatial_program import SpatialProgram
        from building_ai.building_model.zoning import ZoningEnvelope

        keys = {"zoning_ref", "alternative", "level", "zone_id", "groups", "relations", "reserved_m2"}
        if not isinstance(data, dict) or set(data) != keys or not isinstance(data["zoning_ref"], str):
            raise PlanError(400, "درخواست تقسیم فضای داخلی معتبر نیست.")
        if type(data["alternative"]) is not int or type(data["level"]) is not int:
            raise PlanError(400, "شناسه گزینه یا طبقه معتبر نیست.")
        with admit_study(self):
            stored = self.zoning_studies.get(data["zoning_ref"])
            if stored is None or stored[0] not in self.program_studies:
                raise PlanError(400, "جانمایی والد موجود نیست؛ دوباره اجرا کنید.")
            result = stored[1]
            alternatives = result.get("alternatives") or [result]
            if not 0 <= data["alternative"] < len(alternatives):
                raise PlanError(400, "گزینه والد معتبر نیست.")
            candidate = alternatives[data["alternative"]]
            floor = next((f for f in candidate["floors"] if f["level"] == data["level"]), None)
            zone = next((z for z in floor["zones"] if z["id"] == data["zone_id"] and not z["group_id"].startswith("@")), None) if floor else None
            if zone is None:
                raise PlanError(400, "فضای قابل تقسیم در گزینه و طبقه انتخاب‌شده پیدا نشد.")
            width, length = Decimal(zone["w"]) / 2, Decimal(zone["h"]) / 2
            area = width * length
            try:
                program = SpatialProgram.model_validate({
                    "site_area_m2": str(area), "floors": [{"level": 1, "gross_limit_m2": str(area),
                    "reserved_m2": data["reserved_m2"]}], "groups": data["groups"], "relations": data["relations"],
                })
                envelope = ZoningEnvelope(width_m=width, length_m=length)
            except (ValueError, TypeError, DecimalException, OverflowError) as error:
                raise PlanError(400, "برنامه داخلی با ابعاد فضای والد سازگار نیست.") from error
            # Reconstruct the parent from the accepted server study, not from
            # any caller-supplied placement or a detached snapshot.
            parent_program = self.program_studies[stored[0]][0]
            parent_snapshot = project_zoning(parent_program, candidate, identity_scope=stored[0])
            if parent_snapshot.model_dump(mode="json") != candidate["spatial_snapshot"]:
                raise PlanError(500, "هویت یا هندسه مدل والد با مطالعه پذیرفته‌شده منطبق نیست.")
            parent_floor = next(f for f in parent_snapshot.levels if f.level == data["level"])
            parent_node = next(n for n in parent_floor.spaces if n.source_key == zone["id"])
            placement = bind_child_placement(
                parent_snapshot, level=data["level"], zone_id=parent_node.node_id,
                child_envelope=envelope,
            )
            child = execute_study(self, "child", program, envelope=envelope.model_dump(mode="json"))
            parent = {"zoning_ref": data["zoning_ref"], "alternative": data["alternative"],
                      "level": data["level"], "zone": zone, "problem_hash": candidate["problem_hash"],
                      "placement": placement.model_dump(mode="json")}
            if child["status"] == "ZONING_PASS":
                child["spatial_snapshot"] = project_zoning(
                    program, child, parent_zone_id=parent_node.node_id,
                    parent_placement=placement,
                ).model_dump(mode="json")
            return self._archive_study("child", {**child, "parent": parent,
                    "program": program.model_dump(mode="json"), "scope": "child_rectangular_zones_only",
                    "architectural_plan": False}, {"parent_candidate": candidate})

    def submit(self, data):
        if not isinstance(data, dict):
            raise PlanError(400, "Brief باید یک شیء باشد.")
        data = copy.deepcopy(data)
        ref = data.pop("site_ref", None)
        if data.get("site_binding") is not None:
            raise PlanError(400, "اتصال زمین فقط از شاهد معتبر سرور پذیرفته می‌شود.")
        site_witness = None
        if ref is not None:
            if not isinstance(ref, str):
                raise PlanError(400, "شناسه زمین معتبر نیست.")
            with self.lock:
                stored = self.site_refs.get(ref)
                if stored is None:
                    raise PlanError(400, "زمین پیدا نشد؛ فایل را دوباره بررسی کنید.")
                binding, site_witness = copy.deepcopy(stored)
                data["site_binding"] = binding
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
            (folder / "brief.json").write_text(brief.model_dump_json(), encoding="utf-8")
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
                "site_binding": brief.site_binding.model_dump(mode="json") if brief.site_binding else None,
                "site_scale_witness": site_witness,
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

    def _record_job_failure(self, ident, folder):
        LOGGER.exception("Plan Job %s failed", ident)
        if self.diagnostic_logger is None:
            return
        # Keep a bounded tail, not the uploaded drawing, brief or stdout.
        tail = ""
        try:
            with (folder / "stderr.log").open("rb") as stream:
                stream.seek(0, os.SEEK_END)
                stream.seek(max(0, stream.tell() - 65536))
                tail = stream.read(65536).decode("utf-8", errors="replace")
        except OSError:
            pass
        self.diagnostic_logger.exception("Plan Job %s failed; worker stderr tail: %r", ident, tail)

    def _execute(self, ident):
        folder = self.root / ident
        env = {
            k: os.environ[k]
            for k in ("PATH", "LANG", "LC_ALL", "TMPDIR", "TMP", "TEMP", "SYSTEMROOT", "WINDIR")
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
            original_brief = PlanBrief.model_validate_json((folder / "brief.json").read_bytes())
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
            try:
                publication = check_plan_publication(folder / "product", result, original_brief)
            except (ValueError, KeyError, TypeError, OSError) as error:
                raise PlanError(500, "بازخوانی مستقل خروجی ناموفق بود؛ هیچ گزینه‌ای منتشر نشد.") from error
            summary = self._summary(folder / "product", result)
            summary["publication"] = publication
            with self.lock:
                job.update(
                    summary,
                    limits=json.loads((folder / "limits.json").read_text(encoding="utf-8")),
                    elapsed_seconds=time.monotonic() - started,
                    process_usage=process.usage(),
                )
                self._state(
                    job, "COMPLETED" if result["accepted_plan_count"] else "NO_SOLUTION"
                )
        except Exception as error:  # noqa: BLE001 - every child/IO failure must leave a terminal Job state
            # Diagnostic IO must not prevent the terminal-state transition.
            try:
                self._record_job_failure(ident, folder)
            except Exception:  # noqa: BLE001
                LOGGER.warning("Diagnostic capture failed for Job %s", ident)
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
                    "spatial_snapshot": project_plan(model).model_dump(mode="json"),
                    "editable_dividers": editable_dividers(model),
                    "swappable_rooms": swappable_rooms(model),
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
        with self.lock:
            job = self.get(ident)
            if job["state"] not in {"COMPLETED", "NO_SOLUTION"}:
                raise PlanError(409, "خروجی Job هنوز آماده نیست.")
            if derived := re.fullmatch(r"(option-[1-6])/(plan-share\.svg|plan-source-xy\.dxf)", name):
                folder, artifact = derived.groups()
                canonical = "plan.svg" if artifact.endswith(".svg") else "plan.dxf"
                option = next((o for o in job["options"]
                               if f"option-{o['option']}" == folder
                               and {f"{folder}/model.json", f"{folder}/{canonical}"} <= set(o["files"])), None)
                if job.get("publication", {}).get("status") != "PASS" or option is None:
                    raise PlanError(404, "پلان پذیرفته‌شده پیدا نشد.")
                # Derived downloads do not change the canonical replay artifacts.
                self.file(ident, f"{folder}/{canonical}")
                raw, _ = self.file(ident, f"{folder}/model.json")
                try:
                    model = BuildingPlan.model_validate_json(raw)
                except ValueError as error:
                    raise PlanError(409, "مدل پلان با نسخهٔ پذیرفته‌شده تطابق ندارد.") from error
                if model.digest() != option["spatial_snapshot"]["source_digest"]:
                    raise PlanError(409, "مدل پلان با نسخهٔ پذیرفته‌شده تطابق ندارد.")
                if canonical == "plan.svg":
                    return render_share_svg(model), "image/svg+xml"
                witness = job.get("site_scale_witness")
                if not job.get("site_binding") or not isinstance(witness, dict) or witness.get("status") != "PASS":
                    raise PlanError(404, "شاهد معتبر مختصات فایل ورودی موجود نیست.")
                try:
                    binding = SiteBinding.model_validate(job["site_binding"])
                    units = witness["insunits"]
                    if (
                        type(units) is not int
                        or not witness_matches_source(witness, binding.source_sha256)
                        or tuple(map(Decimal, witness["origin_raw"])) != binding.origin_raw
                        or Decimal(witness["scale_to_m"]) != binding.scale_to_m
                        or Decimal(witness["width_m"]) != binding.width_m
                        or Decimal(witness["length_m"]) != binding.length_m
                        or witness["layer"] != binding.layer
                        or model.project.site.width_m != binding.width_m
                        or model.project.site.length_m != binding.length_m
                    ):
                        raise ValueError("Source DXF witness and accepted binding disagree")
                    return render_source_frame_dxf(model, binding, units), "application/octet-stream"
                except (ValueError, KeyError, TypeError, ArithmeticError) as error:
                    raise PlanError(409, "مختصات فایل ورودی برای خروجی معتبر نیست.") from error
            allowed = {"brief.json", "run.json", "comparison.json", "undo.json"}
            allowed.update(f for o in job["options"] for f in o["files"])
            if job.get("result", {}).get("mission") in {"DIVIDER-EDIT-01", "ROOM-SWAP-01", "EDIT-SEQUENCE-01"}:
                allowed.update({"edit-parent.json", "edit-evidence.json"})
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
            process, worker = self.process, self.study_thread or self.thread
            if process and process.poll() is None:
                try:
                    process.kill_tree()
                except ProcessLookupError:
                    pass
        if worker:
            worker.join(timeout=5)
            if worker.is_alive():
                return  # Do not delete files while a worker still owns them.
        self.temp.cleanup()
        if self.diagnostic_handler is not None:
            self.diagnostic_logger.removeHandler(self.diagnostic_handler)
            self.diagnostic_handler.close()
            self.diagnostic_handler = None

