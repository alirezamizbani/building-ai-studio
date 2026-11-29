"""MASTER M05/M08/M10: variable building envelope within an immutable site."""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from building_ai.building_model.brief import PlanBrief
from building_ai.building_model.plan import BuildingPlan, rectangle
from building_ai.design.plan_job import run_job
from building_ai.verification.plan_check import verify_plan
from building_ai.verification.plan_dxf import verify_dxf


@pytest.mark.parametrize(("width", "length"), [("10", "20"), ("12", "16")])
def test_site_and_footprint_are_independent(tmp_path, width, length):
    pytest.importorskip("ortools")
    pytest.importorskip("shapely")
    pytest.importorskip("ezdxf")
    path = Path(__file__).resolve().parents[1] / "fixtures/plan_mvp/brief.json"
    data = json.loads(path.read_text())
    data["project"]["site"].update(width_m=width, length_m=length)
    data["entry_center"]["x"] = "2"
    data["footprint_policy"] = "VARIABLE_RECTANGLE"
    brief = PlanBrief.model_validate(data)
    before = brief.model_dump_json()
    root = tmp_path / "adaptive"
    report = run_job(brief, root)
    assert report["accepted_plan_count"] >= 1, report
    assert brief.model_dump_json() == before
    for option in report["options"]:
        if not option["accepted"]:
            continue
        directory = root / f'option-{option["option"]}'
        model = BuildingPlan.model_validate_json((directory / "model.json").read_text())
        assert model.project == brief.project
        area = Decimal(width) * Decimal(length)
        assert model.site_boundary.area_m2() == area
        assert 0 < model.floor.boundary.area_m2() < area
        assert verify_plan(model, brief)["status"] == "GEOMETRY_PASS"
        assert verify_dxf(model, directory / "plan.dxf")["status"] == "DXF_PASS"
        attempts = option["solver"]["strategy_attempts"]
        assert [a["strategy"] for a in attempts] == ["FULL_SITE", "VARIABLE_RECTANGLE"]
        assert all(a["problem_hash"] == model.brief_sha256 for a in attempts)
        bad_floor = model.floor.boundary.model_copy(
            update={"polygon": rectangle(0, 0, 21, 21)}
        )
        bad = model.model_copy(
            update={"floor": model.floor.model_copy(update={"boundary": bad_floor})}
        )
        assert verify_plan(bad, brief)["status"] == "INVALID"
