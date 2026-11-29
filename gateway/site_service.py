"""Bounded ephemeral site-to-Brief workflow using the existing canonical model."""

import base64
import copy
import hashlib
import json
import threading
from decimal import Decimal
from html import escape
from uuid import uuid4

from building_ai.building_model.site_session import (
    REQUIRED_ANSWERS,
    dimension,
    prepare_brief,
)
from gateway.plan_service import PlanError, default_brief, validate

MAX_INPUT = 2 * 1024 * 1024
MAX_ENVELOPE = 56_000


def _inspect(data, filename, unit=None):
    from building_ai.drawing.site_boundary import inspect_rectangular_plot

    return inspect_rectangular_plot(data, filename=filename, unit_override=unit)


class SiteService:
    def __init__(self, plans):
        self.plans = plans
        self.lock = threading.RLock()
        self.sessions = {}
        self.raw = {}

    def _new(self, source, raw=None):
        if len(self.sessions) >= 8:
            raise PlanError(429, "The eight-session limit is reached")
        ident = uuid4().hex
        session = {
            "id": ident,
            "revision": 0,
            "source": source,
            "site_confirmed": False,
            "answers": {},
            "brief": None,
            "brief_confirmed": False,
            "feasibility": {"status": "UNKNOWN", "reason": "Brief is incomplete"},
            "history": [],
        }
        self._refresh(session)
        self._record(session, "create", {})
        self.sessions[ident] = session
        if raw is not None:
            self.raw[ident] = raw
        return copy.deepcopy(session)

    def create_dimensions(self, payload):
        with self.lock:
            width, length = (
                dimension(payload.get("width_m")),
                dimension(payload.get("length_m")),
            )
            source = {
                "kind": "dimensions",
                "width_m": width,
                "length_m": length,
                "unit": "m",
                "scale_to_m": "1",
                "origin_raw": ["0", "0"],
                "local_vertices": [
                    ["0", "0"],
                    [width, "0"],
                    [width, length],
                    ["0", length],
                ],
                "status": "READY_FOR_CONFIRMATION",
            }
            source["sha256"] = hashlib.sha256(
                json.dumps(source, sort_keys=True).encode()
            ).hexdigest()
            return self._new(source)

    def upload(self, data, filename="site.dxf"):
        if not isinstance(data, bytes) or not data or len(data) > MAX_INPUT:
            raise PlanError(400, "DXF input must be 1 byte to 2 MiB")
        from gateway.dxf_file_job import _validate_filename

        if not isinstance(filename, str) or not filename or len(filename) > 255:
            raise PlanError(400, "Filename is too long")
        _validate_filename(filename)
        with self.lock:
            inspection = _inspect(data, filename)
            inspection["kind"] = "dxf"
            return self._new(inspection, data)

    def _session(self, ident):
        if not isinstance(ident, str) or ident not in self.sessions:
            raise PlanError(404, "Site session not found")
        return self.sessions[ident]

    def get(self, ident):
        with self.lock:
            return copy.deepcopy(self._session(ident))

    def _refresh(self, s):
        unsupported = any(
            k in s["answers"]
            and s["answers"][k] != "unknown"
            and (type(s["answers"][k]) is not type(v) or s["answers"][k] != v)
            for k, v in REQUIRED_ANSWERS.items()
        )
        complete = all(k in s["answers"] and s["answers"][k] != "unknown" for k in (*REQUIRED_ANSWERS, "entry_x"))
        s["status"] = "UNSUPPORTED" if unsupported else "NEEDS_INPUT"
        if not s["source"].get("width_m") or s["source"].get("status") == "NEEDS_INPUT":
            s["brief"] = None
            return
        old = s.get("brief")
        brief = prepare_brief(
            default_brief(),
            s["id"],
            s["source"],
            s["answers"],
            old["spaces"] if old else None,
            footprint_policy=old.get("footprint_policy", "FULL_SITE") if old else "FULL_SITE",
        )
        validate(brief.model_dump(mode="json"))
        s["brief"] = brief.model_dump(mode="json")
        area = brief.project.site.width_m * brief.project.site.length_m
        impossible = sum(r.min_area_m2 for r in brief.spaces) > area
        s["feasibility"] = {
            "status": "INFEASIBLE_IN_TESTED_SCOPE" if impossible else "UNKNOWN",
            "reason": "Minimum clear-space areas exceed gross site area"
            if impossible
            else "Necessary area check passes; this is not a feasibility proof",
        }
        if not unsupported and complete and s["site_confirmed"]:
            s["status"] = (
                "READY_FOR_CONFIRMATION" if not s["brief_confirmed"] else "READY"
            )

    def _record(self, s, action, before):
        snapshot = {
            k: copy.deepcopy(s[k])
            for k in (
                "source",
                "answers",
                "brief",
                "site_confirmed",
                "brief_confirmed",
                "feasibility",
            )
        }
        s["history"].append(
            {
                "revision": s["revision"],
                "action": action,
                "changed": [k for k in snapshot if before.get(k) != snapshot[k]],
                "snapshot": snapshot,
            }
        )
        # Bound retained session history as well as session count and uploaded bytes.
        s["history"] = s["history"][-24:]

    def action(self, payload):
        with self.lock:
            if payload.get("action") == "reload":
                return self._reload(payload.get("envelope"))
            original = self._session(payload.get("session_id"))
            if (
                type(payload.get("revision")) is not int
                or payload["revision"] != original["revision"]
            ):
                raise PlanError(409, "Stale site session revision")
            s = copy.deepcopy(original)
            before = copy.deepcopy(s)
            action = payload.get("action")
            job = None
            if action == "confirm_site":
                if s["source"].get("status") != "READY_FOR_CONFIRMATION":
                    raise PlanError(409, "Site requires valid dimensions and units")
                s["site_confirmed"] = True
            elif action == "unit":
                if not isinstance(payload.get("value"), str) or payload["value"] not in {"mm", "cm", "m"}:
                    raise PlanError(400, "Unit must be mm, cm or m")
                if s["source"].get("kind") != "dxf" or s["id"] not in self.raw:
                    raise PlanError(400, "Unit override requires original DXF")
                s["source"] = _inspect(
                    self.raw[s["id"]],
                    s["source"].get("source", {}).get("filename", "site.dxf"),
                    payload.get("value"),
                )
                s["source"]["kind"] = "dxf"
                s["site_confirmed"] = False
                s["brief"] = None
            elif action == "answer":
                key = payload.get("key")
                if key not in (*REQUIRED_ANSWERS, "entry_x"):
                    raise PlanError(400, "Unknown answer key")
                value = payload.get("value")
                if key == "entry_x" and (not isinstance(value, str) or len(value) > 64):
                    raise PlanError(400, "Entry position requires a decimal string")
                if (
                    not isinstance(value, (str, int))
                    or isinstance(value, bool)
                    or len(str(value)) > 128
                ):
                    raise PlanError(400, "Invalid answer")
                s["answers"][key] = value
            elif action == "review":
                if s["brief"] is None:
                    raise PlanError(409, "Site dimensions are required")
                if "spaces" in payload or "footprint_policy" in payload:
                    data = copy.deepcopy(s["brief"])
                    if "spaces" in payload:
                        data["spaces"] = payload["spaces"]
                    if "footprint_policy" in payload:
                        data["footprint_policy"] = payload["footprint_policy"]
                    s["brief"] = validate(data).model_dump(mode="json")
            elif action == "confirm_brief":
                self._refresh(s)
                if s["status"] != "READY_FOR_CONFIRMATION":
                    raise PlanError(
                        409,
                        "Confirm the site and explicitly answer all five questions first",
                    )
                s["brief_confirmed"] = True
            elif action == "generate":
                self._refresh(s)
                if s["status"] != "READY" or s["feasibility"]["status"] != "UNKNOWN":
                    raise PlanError(
                        409,
                        "A supported confirmed Brief passing necessary checks is required",
                    )
                brief = validate(s["brief"])
                context = {
                    "session_id": s["id"],
                    "revision": s["revision"],
                    "source": copy.deepcopy(s["source"]),
                    "confirmed_site": {
                        k: s["source"][k] for k in ("width_m", "length_m")
                    },
                    "answers": copy.deepcopy(s["answers"]),
                    "brief_sha256": hashlib.sha256(
                        brief.model_dump_json().encode()
                    ).hexdigest(),
                }
                if len(json.dumps(context).encode()) > MAX_ENVELOPE:
                    raise PlanError(400, "Source context exceeds its size limit")
                job = self.plans.submit(
                    s["brief"],
                    source_context=context,
                    source_bytes=self.raw.get(s["id"]),
                )
                s["job_id"] = job["id"]
            else:
                raise PlanError(400, "Unknown site action")
            if action in {"unit", "answer", "review", "confirm_site"}:
                s["brief_confirmed"] = False
                s.pop("job_id", None)
            self._refresh(s)
            s["revision"] += 1
            self._record(s, action, before)
            self.sessions[s["id"]] = s
            result = copy.deepcopy(s)
            return {"session": result, "job": job} if job is not None else result

    def download(self, ident):
        with self.lock:
            s = self.get(ident)
            envelope = {
                "format": "building-ai-site-session",
                "version": 1,
                "session": s,
            }
            if ident in self.raw and len(self.raw[ident]) <= 32768:
                envelope["source_base64"] = base64.b64encode(self.raw[ident]).decode(
                    "ascii"
                )
            # Retain only the most recent snapshots that fit the private envelope cap.
            while len(json.dumps(envelope).encode()) > MAX_ENVELOPE and s["history"]:
                s["history"].pop(0)
            data = json.dumps(envelope, ensure_ascii=False).encode()
            if len(data) > MAX_ENVELOPE:
                raise PlanError(400, "Session envelope exceeds size limit")
            return data, "application/json", f"site-{ident}.json"

    def _reload(self, envelope):
        if (
            not isinstance(envelope, dict)
            or len(json.dumps(envelope).encode()) > MAX_ENVELOPE
        ):
            raise PlanError(400, "Invalid session envelope")
        if (
            envelope.get("format") != "building-ai-site-session"
            or envelope.get("version") != 1
        ):
            raise PlanError(400, "Unsupported session envelope version")
        saved = envelope.get("session", {})
        if not isinstance(saved, dict) or not isinstance(saved.get("source"), dict):
            raise PlanError(400, "Invalid saved session source")
        source = saved["source"]
        if source.get("kind") == "dxf" and not isinstance(source.get("source"), dict):
            raise PlanError(400, "Invalid saved DXF provenance")
        if source.get("kind") == "dimensions":
            result = self.create_dimensions(source)
        elif source.get("kind") == "dxf" and "source_base64" in envelope:
            try:
                raw = base64.b64decode(envelope["source_base64"], validate=True)
            except (ValueError, TypeError) as error:
                raise PlanError(400, "Invalid embedded DXF") from error
            if hashlib.sha256(raw).hexdigest() != source.get("source", {}).get(
                "sha256"
            ):
                raise PlanError(400, "Embedded DXF hash mismatch")
            result = self.upload(
                raw, source.get("source", {}).get("filename", "site.dxf")
            )
            if (
                source.get("unit") in {"mm", "cm", "m"}
                and self.sessions[result["id"]]["source"]["source"].get("insunits") == 0
            ):
                s = self.sessions[result["id"]]
                s["source"] = _inspect(
                    raw,
                    source.get("source", {}).get("filename", "site.dxf"),
                    source["unit"],
                )
                s["source"]["kind"] = "dxf"
        else:
            raise PlanError(
                409,
                "Original DXF must be uploaded again; source provenance cannot be verified",
            )
        s = self.sessions[result["id"]]
        try:
            answers = saved.get("answers", {})
            if not isinstance(answers, dict) or set(answers) - {
                *REQUIRED_ANSWERS,
                "entry_x",
            }:
                raise ValueError("Invalid saved answers")
            for value in answers.values():
                if type(value) not in (str, int) or len(str(value)) > 128:
                    raise ValueError("Invalid saved answer value")
            s["answers"] = copy.deepcopy(answers)
            if saved.get("brief"):
                data = copy.deepcopy(saved["brief"])
                s["brief"] = prepare_brief(
                    default_brief(), s["id"], s["source"], answers, data["spaces"],
                    footprint_policy=data.get("footprint_policy", "FULL_SITE"),
                ).model_dump(mode="json")
            self._refresh(s)
        except (ValueError, TypeError, KeyError, ArithmeticError) as error:
            self.sessions.pop(s["id"], None)
            self.raw.pop(s["id"], None)
            raise PlanError(400, "Invalid saved Brief or answers") from error
        s["history"] = []
        self._record(s, "reload_revalidated_requires_confirmation", {})
        return copy.deepcopy(s)

    def source_file(self, ident):
        with self.lock:
            self._session(ident)
            if ident not in self.raw:
                raise PlanError(404, "Original DXF is unavailable")
            return self.raw[ident]

    def svg(self, ident):
        s = self.get(ident)
        if not s["source"].get("width_m"):
            raise PlanError(409, "Site geometry requires units")
        width, length = s["source"]["width_m"], s["source"]["length_m"]
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1 -1 {Decimal(width) + 2} {Decimal(length) + 2}">'
            f'<rect width="{escape(width)}" height="{escape(length)}" fill="#edf3e8" stroke="#204b42" stroke-width="0.05"/>'
            "</svg>"
        ).encode()
