"""Real solver strategy and independent rejected-parent repair checks."""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from building_ai.building_model.brief import PlanBrief
from building_ai.building_model.plan import BuildingPlan
from building_ai.design import plan_job
from building_ai.design.layout_strategy import select_layout_strategy
from building_ai.design.plan_solver import EXPLORATION_FAMILY, FAMILIES, solve
from building_ai.design.portal_repair import repair_portal_defect
from building_ai.verification.plan_check import verify_plan
from building_ai.verification.plan_dxf import verify_dxf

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


def test_pipeline_persists_rejected_parent_and_verified_child(tmp_path, monkeypatch):
    """Synthetic development fault, exercised through the actual job publisher."""
    brief = sample()
    injected = []

    def solve_with_one_defect(active_brief, family, **kwargs):
        result, model = solve(active_brief, family, **kwargs)
        if not injected and model is not None:
            accesses = list(model.floor.accesses)
            accesses[0] = accesses[0].model_copy(
                update={"clear_width_m": Decimal("0.5")}
            )
            model = model.model_copy(update={
                "floor": model.floor.model_copy(update={"accesses": tuple(accesses)})
            })
            injected.append(model.digest())
        return result, model

    monkeypatch.setattr(plan_job, "solve", solve_with_one_defect)
    output = tmp_path / "product"
    run = plan_job.run_job(brief, output)
    assert run["options"][0]["accepted"]
    assert run["options"][0]["repair"]["status"] == "SCOPED_REPAIR_PASS"
    assert run["options"][0]["decision"]["action"] == "REPAIR_R1_APERTURE"
    assert run["options"][0]["decision"]["geometry_verdict"] == "FAIL"
    verification = run["options"][0]["verification"]
    assert verification["status"] == "GEOMETRY_PASS"
    assert verification["issues"] == []
    parent = BuildingPlan.model_validate_json(
        (output / "rejected-parent-1/model.json").read_bytes()
    )
    child = BuildingPlan.model_validate_json(
        (output / "option-1/model.json").read_bytes()
    )
    assert parent.digest() == injected[0]
    assert verify_plan(parent, brief)["status"] == "INVALID"
    assert child.design_version.parent_version_id == parent.design_version.version_id
    assert child.brief_sha256 == parent.brief_sha256
    assert verification["model_digest"] == child.digest()
    assert verification["problem_hash"] == child.brief_sha256
    assert verification["version_id"] == child.design_version.version_id
    assert verify_plan(child, brief)["status"] == "GEOMETRY_PASS"
    assert verify_dxf(child, output / "option-1/plan.dxf")["status"] == "DXF_PASS"


def test_current_review_preserves_sources_and_never_reuses_callouts(tmp_path, monkeypatch):
    brief = sample()
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    # Tools are standalone CLI modules, not packaged runtime dependencies.
    from product_review import build, build_current, hashes

    product = tmp_path / "product"
    plan_job.run_job(brief, product, acceptance_demo=True)
    before = hashes(product)
    # Exercise a changed historical reference without changing accepted artifacts.
    import product_review

    reference = tmp_path / "reference"
    reference.mkdir()
    (reference / "reference.json").write_text(
        json.dumps({"reference_hashes": {"brief.json": "not-the-current-digest"}})
    )
    (reference / "findings.json").write_text("{}")
    monkeypatch.setattr(product_review, "DATA", reference)
    with pytest.raises(ValueError, match="Changed reviewed source"):
        build(product, tmp_path / "historical")
    output = tmp_path / "current"
    build_current(product, output)
    report = json.loads((output / "review.json").read_text())
    assert report["status"] == "NEEDS_DESIGN_REVIEW"
    assert report["historical_reference_matches"] is False
    assert report["historical_callouts_reused"] is False
    assert len(report["options"]) == 3
    assert report["source_hashes"] == before == hashes(product)
    assert not (tmp_path / "historical").exists()


def test_graph_proposals_compile_to_real_verified_candidates(tmp_path):
    brief = sample()
    alternate = PlanBrief.model_validate({
        **brief.model_dump(mode="json"), "layout_strategy": "GRAPH_SEARCH",
    })
    strategy = select_layout_strategy(alternate)
    assert strategy["generated_candidate_count"] == 240
    assert len(strategy["families"]) == 6
    assert len(strategy["selected_graphs"]) == 5
    assert len({frozenset(p["bands"][0]) for p in strategy["selected_graphs"]}) == 5
    from building_ai.design.topology import decode_family

    for proposal in strategy["selected_graphs"]:
        assert decode_family(proposal["family"]) == tuple(tuple(g) for g in proposal["bands"])
    run = plan_job.run_job(alternate, tmp_path / "graph")
    assert run["strategy"] == strategy
    assert run["undo_acceptance"] == "DEFERRED"
    assert not (tmp_path / "graph/version-2").exists()
    accepted = [r for r in run["options"] if r["accepted"]]
    assert any(r["family"].startswith("graph_h__") for r in accepted)
    assert 1 <= len(accepted) <= 3
    assert len(run["options"]) == 6
    assert all(p["distinct"] for p in run["diversity_pairs"])
    for record in accepted:
        root = tmp_path / "graph" / f"option-{record['option']}"
        model = BuildingPlan.model_validate_json((root / "model.json").read_bytes())
        assert verify_plan(model, alternate)["status"] == "GEOMETRY_PASS"
        assert verify_dxf(model, root / "plan.dxf")["status"] == "DXF_PASS"



def test_typed_verdict_binding_rejects_missing_duplicate_and_stale_evidence(tmp_path):
    from copy import deepcopy

    from building_ai.verification.verdict_adapter import validate_verdict_bundle

    brief = sample()
    root = tmp_path / "typed"
    run = plan_job.run_job(brief, root)
    record = next(r for r in run["options"] if r["accepted"])
    folder = root / f"option-{record['option']}"
    model = BuildingPlan.model_validate_json((folder / "model.json").read_bytes())
    geometry = verify_plan(model, brief)
    cad = verify_dxf(model, folder / "plan.dxf")
    bundle = record["verdict_bundle"]
    assert validate_verdict_bundle(bundle, model, brief, folder, geometry, cad) == "PASS"
    for key in ("problem_hash", "model_digest"):
        changed = deepcopy(bundle)
        changed[key] = "0" * 64
        with pytest.raises(ValueError):
            validate_verdict_bundle(changed, model, brief, folder, geometry, cad)
    for records in (bundle["checks"][:1], bundle["checks"] * 2):
        changed = deepcopy(bundle)
        changed["checks"] = records
        with pytest.raises(ValueError):
            validate_verdict_bundle(changed, model, brief, folder, geometry, cad)
    (folder / "validation.json").write_text("{}")
    with pytest.raises(ValueError):
        validate_verdict_bundle(bundle, model, brief, folder, geometry, cad)


def test_search_signature_separates_lineage_problem_and_access():
    from building_ai.design.search_identity import search_signature
    from building_ai.foundation.identifiers import new_uuid

    brief = sample()
    _, model = solve(brief, FAMILIES[0])
    original = search_signature(model, model.brief_sha256)
    version = model.design_version.model_copy(update={
        "parent_version_id": model.design_version.version_id,
        "version_id": new_uuid(),
    })
    child = model.model_copy(update={"design_version": version})
    assert child.digest() != model.digest()
    assert search_signature(child, model.brief_sha256) == original
    assert search_signature(child, "0" * 64) != original
    access = model.floor.accesses[0]
    other = model.floor.spaces[0].element.element_id
    if other in (access.relation.source_element_id, access.relation.target_element_id):
        other = next(s.element.element_id for s in model.floor.spaces
                     if s.element.element_id not in (access.relation.source_element_id, access.relation.target_element_id))
    changed = access.model_copy(update={"relation": access.relation.model_copy(
        update={"target_element_id": other})})
    changed_floor = model.floor.model_copy(update={"accesses": (changed, *model.floor.accesses[1:])})
    assert search_signature(model.model_copy(update={"floor": changed_floor}), model.brief_sha256) != original


@pytest.mark.parametrize("check,report,expected", [
    ("plan.geometry", None, "BLOCKED"),
    ("plan.geometry", {"status": "UNKNOWN", "errors": [], "issues": []}, "BLOCKED"),
    ("plan.geometry", {"status": "ERROR", "errors": ["tool stopped"], "issues": []}, "BLOCKED"),
    ("plan.geometry", {"status": "INVALID", "errors": [], "issues": []}, "BLOCKED"),
    ("plan.geometry", {"status": "INVALID", "errors": ["missing evidence"], "issues": []}, "BLOCKED"),
    ("plan.geometry", {"status": "GEOMETRY_PASS", "errors": ["contradiction"], "issues": [{"code": "X"}]}, "BLOCKED"),
    ("plan.geometry", {"status": "GEOMETRY_PASS", "errors": [], "issues": []}, "PASS"),
    ("plan.geometry", {"status": "INVALID", "errors": ["width"], "issues": [{"code": "ACCESS_CLEAR_WIDTH_INVALID"}]}, "FAIL"),
    ("plan.dxf", {"status": "UNKNOWN", "errors": []}, "BLOCKED"),
    ("plan.dxf", {"status": "DXF_PASS", "errors": []}, "PASS"),
    ("plan.dxf", {"status": "DXF_PASS", "errors": ["mismatch"]}, "BLOCKED"),
    ("plan.dxf", {"status": "INVALID", "errors": ["mismatch"]}, "FAIL"),
])
def test_report_classification_does_not_invent_domain_failure(check, report, expected):
    from building_ai.verification.verdict_adapter import classify_report

    status, reason = classify_report(check, report)
    assert status.value == expected
    assert bool(reason) == (expected == "BLOCKED")


@pytest.mark.parametrize("unresolved_report", [None, [], {"status": "UNKNOWN", "errors": [], "issues": []}])
def test_job_blocks_unresolved_geometry_without_repair_or_export(tmp_path, monkeypatch, unresolved_report):
    """Injected checker uncertainty, not an actual naturally occurring defect."""
    brief = sample()
    observed = []

    def unresolved_first(model, active_brief):
        if not observed:
            observed.append(model.digest())
            return unresolved_report
        return verify_plan(model, active_brief)

    def unexpected_repair(*args):
        pytest.fail("Unresolved evidence must not enter the aperture repair operator")

    monkeypatch.setattr(plan_job, "verify_plan", unresolved_first)
    monkeypatch.setattr(plan_job, "repair_portal_defect", unexpected_repair)
    output = tmp_path / "blocked"
    run = plan_job.run_job(brief, output)
    first = run["options"][0]
    assert first["decision"]["action"] == "BLOCKED_EVIDENCE"
    assert first["decision"]["input_model_digest"] == observed[0]
    assert first["verdict_bundle"]["status"] == "BLOCKED"
    assert run["evidence_blocked_count"] == 1
    assert not first["accepted"]
    assert not (output / "option-1/plan.dxf").exists()
    assert not (output / "option-1/plan.svg").exists()
    assert (output / "option-1/validation.json").is_file()
    assert any(option["accepted"] for option in run["options"][1:])


def test_job_rejects_non_aperture_defect_without_blind_repair(tmp_path, monkeypatch):
    brief = sample()
    injected = []

    def solve_with_wrong_elevation(active_brief, family, **kwargs):
        result, model = solve(active_brief, family, **kwargs)
        if not injected and model is not None:
            model = model.model_copy(update={"floor": model.floor.model_copy(update={
                "elevation_m": model.floor.elevation_m + Decimal("1")
            })})
            injected.append(model.digest())
        return result, model

    def unexpected_repair(*args):
        pytest.fail("Non-aperture failure must not enter the aperture repair operator")

    monkeypatch.setattr(plan_job, "solve", solve_with_wrong_elevation)
    monkeypatch.setattr(plan_job, "repair_portal_defect", unexpected_repair)
    output = tmp_path / "unsupported"
    run = plan_job.run_job(brief, output)
    first = run["options"][0]
    assert first["decision"]["action"] == "REJECT_UNSUPPORTED_DEFECT"
    assert first["verdict_bundle"]["status"] == "FAIL"
    assert not first["accepted"]
    assert not (output / "option-1/plan.dxf").exists()
    assert any(i["code"] == "FLOOR_ELEVATION_MISMATCH" for i in first["verification"]["issues"])
    assert any(option["accepted"] for option in run["options"][1:])


def test_all_unresolved_geometry_is_unknown_not_infeasible(tmp_path, monkeypatch):
    brief = sample()
    monkeypatch.setattr(plan_job, "verify_plan", lambda *args: None)
    run = plan_job.run_job(brief, tmp_path / "all-blocked")
    assert run["status"] == "UNKNOWN"
    assert run["accepted_plan_count"] == 0
    assert run["evidence_blocked_count"] == len(run["options"])
    assert all(r["decision"]["action"] == "BLOCKED_EVIDENCE" for r in run["options"])
