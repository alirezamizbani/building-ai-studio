"""Explicit sequential allowlisted engine probes for Studio; persistent wire evidence."""

import hashlib
import json
import os
import subprocess
import sys
import threading
from pathlib import Path
from uuid import uuid4

from building_ai.design.engine_protocol import request, validate_reply
from building_ai.design.engines import catalog
from gateway.plan_process import PlanProcess


class EngineService:
    def __init__(self, root: Path, runtimes: dict | None = None):
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.runtimes = {
            k: Path(v).resolve(strict=True) for k, v in (runtimes or {}).items()
        }
        if not set(self.runtimes) <= {"ifcopenshell", "aeclib"}:
            raise ValueError("Only the reviewed IFC runtime can be configured")
        self.enabled = {"ortools", "shapely", "ezdxf", "dxf_analyzer"} | set(
            self.runtimes
        )

    def inventory(self):
        results = []
        for entry in catalog():
            item = dict(entry)
            item["enabled"] = entry["id"] in self.enabled
            item["proof_level"] = "DISCOVERED" if item["enabled"] else "BLOCKED"
            records = sorted(
                self.root.glob(entry["id"] + "/*/exchange.json"),
                key=lambda p: p.stat().st_mtime_ns,
            )
            if records:
                try:
                    item["last_execution"] = json.loads(
                        records[-1].read_text(encoding="utf-8")
                    )
                    item["proof_level"] = item["last_execution"]["level"]
                except (OSError, ValueError):
                    item["proof_level"] = "FAILED"
            if not item["enabled"]:
                item["reason"] = entry.get(
                    "connection_blocker",
                    "No reviewed isolated executable adapter; catalog only",
                )
            results.append(item)
        return {"protocol_version": "1.0", "engines": results}

    def probe(self, engine):
        if engine not in self.enabled:
            raise ValueError("Engine is disabled; no executable adapter")
        if not self.lock.acquire(blocking=False):
            raise ValueError("Another engine is running; sequential execution only")
        try:
            return self._probe(engine)
        finally:
            self.lock.release()

    def _probe(self, engine):
        output = self.root / engine / uuid4().hex
        output.mkdir(parents=True)
        artifacts = output / "artifacts"
        messages = [
            request(engine, op)
            for op in ("hello", "status", "capabilities", "run_sample")
        ]
        (output / "requests.jsonl").write_text(
            "".join(m.model_dump_json() + "\n" for m in messages), encoding="utf-8"
        )
        # No credential variables, inherited PYTHONPATH, HOME or user site packages.
        env = {
            k: os.environ[k]
            for k in ("SystemRoot", "WINDIR", "COMSPEC", "PATH")
            if k in os.environ
        }
        env.update(
            PYTHONUTF8="1",
            PYTHONDONTWRITEBYTECODE="1",
            PYTHONNOUSERSITE="1",
            HOME=str(output),
            USERPROFILE=str(output),
            TMP=str(output),
            TEMP=str(output),
            OMP_NUM_THREADS="1",
            OPENBLAS_NUM_THREADS="1",
        )
        env["PYTHONPATH"] = os.pathsep.join(
            (
                str(Path(__file__).resolve().parents[1]),
                str(Path(__file__).resolve().parents[1] / "src"),
            )
        )
        record = {
            "engine_id": engine,
            "run_id": output.name,
            "level": "FAILED",
            "milestones": ["DISCOVERED"],
            "evidence": str(output),
            "requests": [m.model_dump() for m in messages],
            "responses": [],
            "worker_sha256": hashlib.sha256(
                Path(__file__).with_name("engine_worker.py").read_bytes()
            ).hexdigest(),
            "python": str(self.runtimes.get(engine, sys.executable)),
            "security": "Reviewed product dependencies only; resource limits are NOT filesystem sandboxing",
        }
        with (
            (output / "requests.jsonl").open("rb") as stdin,
            (output / "responses.jsonl").open("wb") as stdout,
            (output / "stderr.log").open("wb") as stderr,
        ):
            worker = None
            try:
                worker = PlanProcess(
                    [
                        str(self.runtimes.get(engine, sys.executable)),
                        "-B",
                        "-m",
                        "gateway.engine_worker",
                        "--engine",
                        engine,
                        "--output",
                        str(artifacts),
                    ],
                    cwd=Path(__file__).resolve().parents[1],
                    env=env,
                    stdin=stdin,
                    stdout=stdout,
                    stderr=stderr,
                    memory_bytes=2 * 1024**3,
                    cpu_seconds=25,
                )
                code = worker.wait(timeout=40)
                record["exit_code"] = code
                record["resource_usage"] = worker.usage()
                lines = (output / "responses.jsonl").read_bytes().splitlines()
                if code or len(lines) != len(messages):
                    raise ValueError("Worker exit/response count mismatch")
                replies = [
                    validate_reply(m, line)
                    for m, line in zip(messages, lines, strict=True)
                ]
                if len({r.execution_metadata.get("pid") for r in replies}) != 1 or any(
                    not r.execution_metadata.get("windows_job_membership_verified")
                    if os.name == "nt"
                    else r.execution_metadata.get("pid") != worker.pid
                    for r in replies
                ):
                    raise ValueError("Unexpected worker identity")
                for reply in replies:
                    for item in reply.artifact_manifest:
                        target = (artifacts / item["path"]).resolve(strict=True)
                        if (
                            not target.is_relative_to(artifacts.resolve())
                            or target.is_symlink()
                        ):
                            raise ValueError("Artifact escapes execution directory")
                        if (
                            target.stat().st_size != item["size_bytes"]
                            or hashlib.sha256(target.read_bytes()).hexdigest()
                            != item["sha256"]
                        ):
                            raise ValueError("Artifact manifest does not match disk")
                record["responses"] = [m.model_dump() for m in replies]
                if replies[0].status == "OK":
                    record["level"] = "HANDSHAKE_OK"
                    record["milestones"] += ["INSTALLED", "BOOTABLE", "HANDSHAKE_OK"]
                if all(m.status == "OK" for m in replies):
                    record["level"] = "SAMPLE_OK"
                    record["milestones"].append("SAMPLE_OK")
            except (
                OSError,
                ValueError,
                RuntimeError,
                subprocess.TimeoutExpired,
            ) as error:
                record["error"] = {
                    "type": type(error).__name__,
                    "message": str(error)[:1000],
                }
            finally:
                if worker:
                    worker.close()
        (output / "exchange.json").write_text(
            json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return record
