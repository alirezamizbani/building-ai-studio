"""Development tests for generalized, multi-storey area allocation."""

from copy import deepcopy

import pytest

from building_ai.building_model.spatial_program import SpatialProgram
from building_ai.design.program_allocation import solve_allocation
from building_ai.verification.program_check import verify_allocation


def sample():
    return {
        "site_area_m2": "3000", "gross_total_limit_m2": "3000",
        "floors": [{"level": i, "gross_limit_m2": "600", "reserved_m2": "60"}
                   for i in range(1, 6)],
        "groups": [{"group_id": "apartments", "label": "واحد مسکونی", "count": 26,
                    "area_each_m2": "90"}],
    }


@pytest.mark.parametrize("strategy", ["BALANCED", "GROUPED"])
def test_26_units_five_floors(strategy):
    pytest.importorskip("ortools")
    program = SpatialProgram.model_validate(sample())
    report = solve_allocation(program, strategy)
    assert report["status"] == "ALLOCATION_PASS"
    assert report["verification"]["totals"] == {"apartments": 26}
    assert report["geometry_status"] == "NOT_RUN"
    assert verify_allocation(program, report)["status"] == "PASS"
    bad = deepcopy(report)
    bad["floors"][0]["counts"]["apartments"] += 1
    assert verify_allocation(program, bad)["status"] == "FAIL"


def test_arbitrary_space_groups_and_infeasible_program():
    pytest.importorskip("ortools")
    data = sample()
    data["groups"] = [
        {"group_id": "classroom", "label": "Classroom", "count": 12, "area_each_m2": "50"},
        {"group_id": "library", "label": "Library", "count": 1, "area_each_m2": "100",
         "allowed_levels": [1]},
    ]
    program = SpatialProgram.model_validate(data)
    result = solve_allocation(program)
    assert result["status"] == "ALLOCATION_PASS"
    assert result["floors"][0]["counts"]["library"] == 1
    data["groups"][0]["count"] = 100
    assert solve_allocation(SpatialProgram.model_validate(data))["status"] == "INFEASIBLE_IN_SCOPE"


def test_invalid_duplicate_groups_and_floor_capacity():
    data = sample()
    data["groups"].append(data["groups"][0])
    with pytest.raises(ValueError):
        SpatialProgram.model_validate(data)
    data = sample()
    data["floors"][0]["gross_limit_m2"] = "3001"
    with pytest.raises(ValueError):
        SpatialProgram.model_validate(data)
