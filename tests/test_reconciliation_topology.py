"""Actual generated topology hypotheses, solver and independent acceptance."""

from pathlib import Path

import pytest

from building_ai.building_model.brief import PlanBrief
from building_ai.design.engines import catalog, select_engine
from building_ai.design.layout_strategy import select_layout_strategy
from building_ai.design.plan_solver import solve
from building_ai.design.topology_search import (
    access_edges,
    decode_family,
    generated_families,
)
from building_ai.verification.plan_check import verify_plan

ROOT = Path(__file__).resolve().parents[1]


def test_registry_and_hypothesis_search():
    assert len(catalog()) >= 20
    assert select_engine("constrained_plan", preferred="ortools") == "ortools"
    with pytest.raises(ValueError):
        select_engine("constrained_plan", preferred="not-installed")
    families, pool = generated_families()
    assert pool > 6 and len(set(families)) == 6
    assert any(name.startswith("search-v-") for name in families)
    assert any(name.endswith("-d") for name in families)
    for name in families:
        _, groups, _ = decode_family(name)
        assert len({role for group in groups for role in group}) == 5


def test_direct_access_is_real_geometry_not_just_a_label():
    pytest.importorskip("ortools")
    pytest.importorskip("shapely")
    raw = PlanBrief.model_validate_json((ROOT / "fixtures/plan_mvp/brief.json").read_bytes())
    brief = raw.model_copy(update={"layout_strategy": "EXPLORE"})
    decision = select_layout_strategy(brief)
    assert decision["engine"] == "ortools"
    a, first = solve(brief, "search-h-LK-ABT-c")
    b, second = solve(brief, "search-h-LK-ABT-d")
    assert first is not None and second is not None
    assert a["objective_policy"] == b["objective_policy"] == "COMPACTNESS_THEN_AREA"
    assert verify_plan(first, brief)["status"] == "GEOMETRY_PASS"
    assert verify_plan(second, brief)["status"] == "GEOMETRY_PASS"
    assert ["circulation", "kitchen"] in access_edges(first)
    assert ["kitchen", "living"] in access_edges(second)
    assert ["circulation", "kitchen"] not in access_edges(second)
