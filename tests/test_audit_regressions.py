"""Development regression controls without CP-SAT or the official H25 corpus."""
from decimal import Decimal as D
from pathlib import Path

import pytest

from building_ai.building_model.brief import PlanBrief
from building_ai.building_model.plan import rectangle, stable_id
from building_ai.design.plan_solver import _assemble, FAMILIES
from building_ai.verification.plan_check import verify_plan


def rect(*coords):
    return tuple(map(D, coords))


@pytest.fixture
def reference():
    pytest.importorskip("shapely")
    brief = PlanBrief.model_validate_json((Path(__file__).resolve().parents[1] / "fixtures/plan_mvp/brief.json").read_text())
    spaces = {
        "living": rect(".2", ".2", "7", "3.3"),
        "kitchen": rect("7.1", ".2", "9.8", "3.3"),
        "circulation": rect(".2", "3.4", "9.8", "4.6"),
        "bedroom_a": rect(".2", "4.7", "4", "7.8"),
        "bedroom_b": rect("4.1", "4.7", "7.9", "7.8"),
        "bathroom": rect("8", "4.7", "9.8", "7.8"),
    }
    walls = [(name, rect(*coords)) for name, coords in {
        "exterior_w": ("0", "0", ".2", "8"),
        "exterior_e": ("9.8", "0", "10", "8"),
        "exterior_s": (".2", "0", "9.8", ".2"),
        "exterior_n": (".2", "7.8", "9.8", "8"),
        "spine_s": (".2", "3.3", "9.8", "3.4"),
        "spine_n": (".2", "4.6", "9.8", "4.7"),
        "divider_after_living": ("7", ".2", "7.1", "3.3"),
        "divider_after_bedroom_a": ("4", "4.7", "4.1", "7.8"),
        "divider_after_bedroom_b": ("7.9", "4.7", "8", "7.8"),
    }.items()]
    model = _assemble(brief, FAMILIES[0], spaces, walls, "living", None)
    assert verify_plan(model, brief)["status"] == "GEOMETRY_PASS"
    return brief, model


def test_duplicate_wall_material_rejected(reference):
    brief, model = reference
    wall = model.floor.walls[0]
    duplicate = wall.model_copy(update={"element": wall.element.model_copy(update={
        "element_id": stable_id(model.project.project_id, "building.boundary", "duplicate-wall")
    })})
    changed = model.model_copy(update={"floor": model.floor.model_copy(update={"walls": (*model.floor.walls, duplicate)})})
    assert "WALLS_OVERLAP" in {i["code"] for i in verify_plan(changed, brief)["issues"]}


def test_shifted_entry_covering_requested_point_is_rejected(reference):
    brief, model = reference
    old = model.floor.accesses[-1]
    assert old.exterior
    opening = old.opening.model_copy(update={"polygon": rectangle(*rect("5.1", "0", "6.1", ".2"))})
    changed = model.model_copy(update={"floor": model.floor.model_copy(update={"accesses": (*model.floor.accesses[:-1], old.model_copy(update={"opening": opening}))})})
    assert "ENTRY_POSITION_MISMATCH" in {i["code"] for i in verify_plan(changed, brief)["issues"]}
