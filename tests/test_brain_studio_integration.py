"""Real solver strategy and independent rejected-parent repair checks."""

from decimal import Decimal
from pathlib import Path

import pytest

from building_ai.building_model.brief import PlanBrief
from building_ai.design.layout_strategy import select_layout_strategy
from building_ai.design.plan_solver import EXPLORATION_FAMILY, FAMILIES, solve
from building_ai.design.portal_repair import repair_portal_defect
from building_ai.verification.plan_check import verify_plan

ROOT = Path(__file__).resolve().parents[1]


def sample():
    pytest.importorskip("ortools")
    pytest.importorskip("shapely")
    return PlanBrief.model_validate_json((ROOT / "fixtures/plan_mvp/brief.json").read_bytes())


def test_strategy_changes_actual_verified_geometry():
    brief = sample()
    payload = brief.model_dump(mode="json")
    payload["layout_strategy"] = "SPLIT_BEDROOMS"
    alternate = PlanBrief.model_validate(payload)
    assert select_layout_strategy(brief)["families"] == list(FAMILIES)
    decision = select_layout_strategy(alternate)
    assert decision["families"][-1] == EXPLORATION_FAMILY
    _, baseline = solve(brief, FAMILIES[-1])
    _, model = solve(alternate, decision["families"][-1])
    assert baseline is not None and model is not None
    assert verify_plan(model, alternate)["status"] == "GEOMETRY_PASS"
    assert model.brief_sha256 == decision["problem_hash"]
    assert model.family == EXPLORATION_FAMILY
    assert {s.role: s.boundary.polygon for s in baseline.floor.spaces} != {
        s.role: s.boundary.polygon for s in model.floor.spaces
    }
    spaces = {s.role: s for s in model.floor.spaces}
    left = max(p.x for p in spaces["bedroom_a"].boundary.polygon.vertices)
    mid = min(p.x for p in spaces["bathroom"].boundary.polygon.vertices)
    right = min(p.x for p in spaces["bedroom_b"].boundary.polygon.vertices)
    assert left < mid < right


def test_scoped_repair_rejected_parent_independently_accepted_child():
    brief = sample()
    _, model = solve(brief, FAMILIES[0])
    assert model is not None
    assert verify_plan(model, brief)["status"] == "GEOMETRY_PASS"
    accesses = list(model.floor.accesses)
    accesses[0] = accesses[0].model_copy(update={"clear_width_m": Decimal("0.5")})
    rejected = model.model_copy(update={"floor": model.floor.model_copy(update={"accesses": tuple(accesses)})})
    report = verify_plan(rejected, brief)
    assert report["status"] == "INVALID"
    assert report["issues"] == [{
        "code": "ACCESS_CLEAR_WIDTH_INVALID",
        "relation_id": accesses[0].relation.relation_id,
        "opening_id": accesses[0].opening.element.element_id,
    }]
    child, evidence = repair_portal_defect(rejected, brief)
    assert child is not None
    assert evidence["status"] == "SCOPED_REPAIR_PASS"
    assert child.design_version.parent_version_id == rejected.design_version.version_id
    assert child.brief_sha256 == rejected.brief_sha256
    assert child.floor.spaces == rejected.floor.spaces
    assert child.floor.accesses[1:] == rejected.floor.accesses[1:]
    assert evidence["changed_openings"] == [accesses[0].opening.element.element_id]
    assert verify_plan(child, brief)["status"] == "GEOMETRY_PASS"
