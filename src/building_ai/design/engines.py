"""Small deterministic domain registry; no model discovery, download or agents."""

import json
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path
from typing import Protocol

from building_ai.building_model.brief import PlanBrief
from building_ai.building_model.proposal import ArchitecturalProposal


@dataclass(frozen=True)
class EngineResult:
    engine: str
    status: str
    artifacts: Path
    proposal: ArchitecturalProposal | None = None


class ArchitecturalEngine(Protocol):
    engine_id: str

    def run(self, request: PlanBrief | str, output: Path) -> EngineResult: ...


def catalog() -> list[dict]:
    return json.loads(
        files("building_ai.design")
        .joinpath("engine_catalog.json")
        .read_text(encoding="utf-8")
    )


def select_engine(task: str, *, preferred: str | None = None) -> str:
    candidates = [e for e in catalog() if task in e["tasks"] and e["adapter"]]
    if preferred is not None:
        candidates = [e for e in candidates if e["id"] == preferred]
    if not candidates:
        raise ValueError(
            "No supported adapter for this task; do not silently substitute an engine"
        )
    return min(candidates, key=lambda e: (e["priority"], e["id"]))["id"]


class OrToolsEngine:
    engine_id = "ortools"

    def run(self, request: PlanBrief | str, output: Path) -> EngineResult:
        from .plan_job import run_job

        if not isinstance(request, PlanBrief):
            raise TypeError("OR-Tools requires a validated PlanBrief")
        result = run_job(request, output)
        return EngineResult(
            self.engine_id,
            "VALIDATED" if result["accepted_plan_count"] else result["status"],
            output,
        )


class FlooraEngine:
    engine_id = "floora"

    def run(self, request: PlanBrief | str, output: Path) -> EngineResult:
        raise RuntimeError(
            "FLOORA is catalogued only: reviewed local weights/runtime and DSL mapping required; no download performed"
        )
