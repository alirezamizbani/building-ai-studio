"""Positive and hostile witnesses for allocation-to-geometry compilation."""
from copy import deepcopy

import pytest

from building_ai.building_model.spatial_program import SpatialProgram
from building_ai.building_model.zoning import ZoningEnvelope
from building_ai.design.program_allocation import solve_allocation
from building_ai.design.program_zoning import solve_zoning
from building_ai.verification.zoning_check import verify_zoning


def test_multilevel_zone_realization_and_independent_negative_checks():
    pytest.importorskip("ortools")
    program = SpatialProgram.model_validate({
        "site_area_m2": "3000",
        "floors": [{"level": i, "gross_limit_m2": "600", "reserved_m2": "60"}
                   for i in range(1, 6)],
        "groups": [{"group_id": "unit", "label": "Unit", "count": 26, "area_each_m2": "90"}],
    })
    allocation = solve_allocation(program)
    envelope = ZoningEnvelope(width_m="30", length_m="20")
    result = solve_zoning(program, allocation, envelope)
    assert result["status"] == "ZONING_PASS"
    assert sum(z["group_id"] == "unit" for f in result["floors"] for z in f["zones"]) == 26
    assert verify_zoning(program, allocation, envelope, result)["status"] == "PASS"
    assert result["architectural_plan"] is False
    for mutation in ("overlap", "area", "missing", "binding"):
        bad = deepcopy(result)
        zones = bad["floors"][0]["zones"]
        if mutation == "overlap":
            zones[1].update(x=zones[0]["x"], y=zones[0]["y"])
        elif mutation == "area":
            zones[0]["w"] += 1
        elif mutation == "missing":
            zones.pop()
        else:
            bad["problem_hash"] = "0" * 64
        assert verify_zoning(program, allocation, envelope, bad)["status"] == "FAIL"
    too_large = ZoningEnvelope(width_m="31", length_m="20")
    assert solve_zoning(program, allocation, too_large)["status"] == "BLOCKED"


def test_area_feasible_but_geometry_unrepresentable():
    pytest.importorskip("ortools")
    program = SpatialProgram.model_validate({
        "site_area_m2": "100", "floors": [{"level": 1, "gross_limit_m2": "100", "reserved_m2": "0"}],
        "groups": [{"group_id": "a", "label": "A", "count": 1, "area_each_m2": "10.01"}],
    })
    allocation = solve_allocation(program)
    assert allocation["status"] == "ALLOCATION_PASS"
    result = solve_zoning(program, allocation, ZoningEnvelope(width_m="10", length_m="10"))
    assert result["status"] == "BLOCKED"
    assert result["reason"] == "AREA_NOT_ON_GRID" and not result["floors"]
