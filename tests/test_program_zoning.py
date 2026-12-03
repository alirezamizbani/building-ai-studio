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


def test_explicit_vertical_core_reservation_and_independent_alignment():
    pytest.importorskip("ortools")
    program = SpatialProgram.model_validate({
        "site_area_m2": "3000",
        "floors": [{"level": i, "gross_limit_m2": "600", "reserved_m2": "60"}
                   for i in range(1, 6)],
        "groups": [{"group_id": "unit", "label": "Unit", "count": 26, "area_each_m2": "80"}],
    })
    allocation = solve_allocation(program)
    envelope = ZoningEnvelope(width_m="30", length_m="20", core={"width_m": "4", "length_m": "5"})
    result = solve_zoning(program, allocation, envelope, core_anchor="WEST")
    assert result["status"] == "ZONING_PASS"
    assert result["verification"]["vertical_alignment_checked"] is True
    cores = [next(z for z in f["zones"] if z["group_id"] == "@core") for f in result["floors"]]
    assert all(c == cores[0] for c in cores)
    bad = deepcopy(result)
    core = next(z for z in bad["floors"][1]["zones"] if z["group_id"] == "@core")
    core["x"] += 1
    assert "CORE_ALIGNMENT_MISMATCH" in verify_zoning(program, allocation, envelope, bad)["issues"]
    excessive = ZoningEnvelope(width_m="30", length_m="20", core={"width_m": "10", "length_m": "7"})
    assert solve_zoning(program, allocation, excessive)["reason"] == "CORE_RESERVE_EXCEEDED"


def test_required_adjacency_is_geometric_not_only_same_level():
    pytest.importorskip("ortools")
    program = SpatialProgram.model_validate({
        "site_area_m2": "100",
        "floors": [{"level": 1, "gross_limit_m2": "100", "reserved_m2": "0"}],
        "groups": [{"group_id": "class", "label": "Class", "count": 2, "area_each_m2": "16"},
                   {"group_id": "service", "label": "Service", "count": 1, "area_each_m2": "9"}],
        "relations": [{"relation_id": "adj", "source": "class", "target": "service",
                       "kind": "REQUIRES_ADJACENCY"}],
    })
    allocation = solve_allocation(program)
    envelope = ZoningEnvelope(width_m="10", length_m="10")
    result = solve_zoning(program, allocation, envelope)
    assert result["status"] == "ZONING_PASS"
    assert result["verification"]["adjacency_checked"]
    bad = deepcopy(result)
    by_id = {z["id"]: z for z in bad["floors"][0]["zones"]}
    by_id["class:1"].update(x=0, y=0, w=8, h=8)
    by_id["class:2"].update(x=0, y=10, w=8, h=8)
    by_id["service:1"].update(x=14, y=14, w=6, h=6)
    checked = verify_zoning(program, allocation, envelope, bad)
    assert "REQUIRED_ADJACENCY_MISSING" in checked["issues"]
    assert "ZONE_OVERLAP" not in checked["issues"]
    assert len(checked["adjacency_failures"]) == 2


def test_core_strategy_search_keeps_same_problem_and_verified_distinct_geometry():
    pytest.importorskip("ortools")
    from building_ai.design.program_zoning import search_zoning

    program = SpatialProgram.model_validate({
        "site_area_m2": "100",
        "floors": [{"level": i, "gross_limit_m2": "100", "reserved_m2": "4"} for i in (1, 2)],
        "groups": [{"group_id": "space", "label": "Space", "count": 2, "area_each_m2": "16"}],
    })
    allocation = solve_allocation(program)
    envelope = ZoningEnvelope(width_m="10", length_m="10", core={"width_m": "2", "length_m": "2"})
    result = search_zoning(program, allocation, envelope)
    assert result["status"] == "ZONING_PASS"
    assert len(result["alternatives"]) == 3
    assert {a["core_anchor"] for a in result["alternatives"]} == {"CENTER", "WEST", "NORTH"}
    for candidate in result["alternatives"]:
        assert verify_zoning(program, allocation, envelope, candidate)["status"] == "PASS"
        assert candidate["problem_hash"] == program.digest()


def test_h2_backtracking_after_h3_failure_preserves_original_program():
    pytest.importorskip("ortools")
    from building_ai.design.program_zoning import realize_with_backtracking
    from building_ai.verification.program_check import verify_allocation

    program = SpatialProgram.model_validate({
        "site_area_m2": "16",
        "floors": [{"level": i, "gross_limit_m2": "16", "reserved_m2": "0"} for i in (1, 2)],
        "groups": [{"group_id": "a", "label": "A", "count": 1, "area_each_m2": "9"},
                   {"group_id": "b", "label": "B", "count": 1, "area_each_m2": "7"}],
    })
    first = {"problem_hash": program.digest(), "strategy": "GROUPED",
             "floors": [{"level": 1, "counts": {"a": 1, "b": 1}}, {"level": 2, "counts": {"a": 0, "b": 0}}]}
    second = {"problem_hash": program.digest(), "strategy": "BALANCED",
              "floors": [{"level": 1, "counts": {"a": 1, "b": 0}}, {"level": 2, "counts": {"a": 0, "b": 1}}]}
    envelope = ZoningEnvelope(width_m="4", length_m="4")
    assert verify_allocation(program, first)["status"] == "PASS"
    assert solve_zoning(program, first, envelope)["status"] == "INFEASIBLE_IN_SCOPE"
    result = realize_with_backtracking(program, first, [second], envelope)
    assert result["status"] == "ZONING_PASS"
    assert result["backtracking_status"] == "REALLOCATION_PASS"
    assert result["problem_hash"] == program.digest()
    assert [r["status"] for r in result["allocation_trace"]] == ["INFEASIBLE_IN_SCOPE", "ZONING_PASS"]
    assert verify_zoning(program, second, envelope, result)["status"] == "PASS"


def test_verifier_rejects_compiler_omission_even_when_solver_uses_bad_instance_list(monkeypatch):
    pytest.importorskip("ortools")
    from building_ai.design import program_zoning

    program = SpatialProgram.model_validate({
        "site_area_m2": "100", "floors": [{"level": 1, "gross_limit_m2": "100", "reserved_m2": "0"}],
        "groups": [{"group_id": "room", "label": "Room", "count": 2, "area_each_m2": "16"}],
    })
    allocation = solve_allocation(program)
    envelope = ZoningEnvelope(width_m="10", length_m="10")
    original = program_zoning.expected_instances

    def corrupt(*args):
        result = original(*args)
        result.pop("room:2")
        return result

    monkeypatch.setattr(program_zoning, "expected_instances", corrupt)
    result = solve_zoning(program, allocation, envelope)
    assert result["status"] == "INVALID"
    assert result["floors"] == []
    assert "ZONE_IDENTITY_MISMATCH" in result["verification"]["issues"]


def test_publication_rejects_scope_promotion_and_detached_selected_alternative():
    pytest.importorskip("ortools")
    from building_ai.design.program_zoning import search_zoning
    from gateway.program_contract import REQUEST, check_publication

    program = SpatialProgram.model_validate({
        "site_area_m2": "100",
        "floors": [{"level": 1, "gross_limit_m2": "100", "reserved_m2": "4"}],
        "groups": [{"group_id": "room", "label": "Room", "count": 1, "area_each_m2": "16"}],
    })
    allocation = solve_allocation(program)
    envelope = ZoningEnvelope(width_m="10", length_m="10", core={"width_m": "2", "length_m": "2"})
    result = search_zoning(program, allocation, envelope)
    assert result["status"] == "ZONING_PASS"
    assert len(result["alternatives"]) >= 2
    request = REQUEST.validate_python({
        "kind": "zoning", "program": program, "envelope": envelope,
        "allocation": allocation, "alternatives": [], "allow_reallocation": False,
    })
    check_publication(request, result)
    promoted = deepcopy(result)
    promoted["architectural_plan"] = True
    with pytest.raises(ValueError, match="cannot claim"):
        check_publication(request, promoted)
    detached = deepcopy(result)
    detached["alternatives"].reverse()
    with pytest.raises(ValueError, match="first alternative"):
        check_publication(request, detached)
