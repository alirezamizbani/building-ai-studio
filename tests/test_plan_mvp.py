"""MVP acceptance and independent rejection controls, selected with the plan extra."""

import copy
import json
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

import pytest

from building_ai.building_model.brief import PlanBrief
from building_ai.building_model.history import ChangeSet
from building_ai.building_model.plan import Boundary, BuildingPlan, rectangle
from building_ai.design.plan_job import run_job
from building_ai.design.plan_solver import FAMILIES, solve
from building_ai.exporters.plan_files import write_dxf, write_svg
from building_ai.verification.plan_check import verify_plan
from building_ai.verification.plan_compare import compare_options
from building_ai.verification.plan_dxf import verify_dxf

BRIEF = Path(__file__).resolve().parents[1] / "fixtures/plan_mvp/brief.json"


@pytest.fixture(autouse=True, scope="module")
def plan_dependencies():
    pytest.importorskip(
        "ortools", reason="Run the dedicated plan workflow / install --extra plan"
    )
    pytest.importorskip("shapely")


@pytest.fixture(scope="module")
def brief():
    return PlanBrief.model_validate_json(BRIEF.read_text())


@pytest.fixture(scope="module")
def models(brief):
    output = [solve(brief, family) for family in FAMILIES]
    assert all(report["status"] == "OPTIMAL" for report, _ in output)
    return [model for _, model in output]


@pytest.mark.parametrize("index", range(3))
def test_valid_geometry_area_access_and_material_accounting(brief, models, index):
    report = verify_plan(models[index], brief)
    assert report["status"] == "GEOMETRY_PASS", report["errors"]
    assert report["reachable_space_count"] == 6 and report["passage_probe_pass"]
    assert sum(float(r["measured_area_m2"]) for r in report["areas"]) == pytest.approx(
        report["net_spaces_area_m2"]
    )
    assert report["net_spaces_area_m2"] + report["wall_material_area_m2"] + report[
        "aperture_floor_area_m2"
    ] == pytest.approx(80)
    assert (
        not report["regulatory_approval"]
        and not report["professional_architectural_quality_approval"]
    )


@pytest.mark.parametrize("index", range(3))
def test_real_dxf_roundtrip_and_svg_xml(brief, models, index, tmp_path):
    model = models[index]
    write_dxf(model, tmp_path / "plan.dxf")
    write_svg(model, tmp_path / "plan.svg")
    checked = verify_dxf(model, tmp_path / "plan.dxf")
    assert checked["status"] == "DXF_PASS", checked["errors"]
    assert len(checked["measured_rooms"]) == 6 and checked["dxf_units"] == "m"
    assert checked["audit_error_count"] == checked["audit_repair_count"] == 0
    assert ElementTree.parse(tmp_path / "plan.svg").getroot().tag.endswith("svg")


@pytest.mark.parametrize("index", range(3))
def test_repeated_input_has_identical_model_and_svg(brief, models, index, tmp_path):
    _, repeated = solve(brief, FAMILIES[index])
    assert repeated.digest() == models[index].digest()
    write_svg(models[index], tmp_path / "a.svg")
    write_svg(repeated, tmp_path / "b.svg")
    assert (tmp_path / "a.svg").read_bytes() == (tmp_path / "b.svg").read_bytes()


def test_three_layouts_differ_spatially_not_only_names(brief, models):
    result = compare_options(models, brief)
    assert result["three_options_acceptance"] == "PASS"
    assert all(p["changed_spatial_relations"] >= 3 for p in result["pairs"])
    assert (
        compare_options([models[0]] * 3, brief)["three_options_acceptance"] == "NOT_MET"
    )
    assert len({s.element.element_id for m in models for s in m.floor.spaces}) == 6
    assert BuildingPlan.model_validate_json(models[0].model_dump_json()) == models[0]


def replace_space(model, role, coordinates):
    spaces = []
    for s in model.floor.spaces:
        if s.role == role:
            boundary = Boundary(
                element=s.boundary.element,
                polygon=rectangle(*map(Decimal, coordinates)),
            )
            s = s.model_copy(update={"boundary": boundary})
        spaces.append(s)
    return model.model_copy(
        update={"floor": model.floor.model_copy(update={"spaces": tuple(spaces)})}
    )


def test_reject_actual_overlap(brief, models):
    bad = replace_space(models[0], "bedroom_a", ("1", "1", "4.5", "4.5"))
    assert any("Rooms overlap" in e for e in verify_plan(bad, brief)["errors"])


def test_reject_outside_floor(brief, models):
    bad = replace_space(models[0], "kitchen", ("20", "1", "23", "4"))
    assert any("outside geometry" in e for e in verify_plan(bad, brief)["errors"])


def test_reject_actual_area_and_width_violation(brief, models):
    bad = replace_space(models[0], "bedroom_a", ("0.2", "5", "1", "6"))
    errors = verify_plan(bad, brief)["errors"]
    assert any("actual area" in e for e in errors)
    assert any("actual width" in e for e in errors)


def test_point_contact_is_not_a_door_or_path(brief, models):
    m = models[0]
    living = next(s for s in m.floor.spaces if s.role == "living")
    x1 = max(p.x for p in living.boundary.polygon.vertices)
    changed = []
    for a in m.floor.accesses:
        if not a.exterior and a.relation.source_element_id == living.element.element_id:
            y0 = min(p.y for p in a.opening.polygon.vertices)
            y1 = max(p.y for p in a.opening.polygon.vertices)
            b = a.opening.model_copy(
                update={"polygon": rectangle(x1, y0, x1 + brief.door_clear_width_m, y1)}
            )
            a = a.model_copy(update={"opening": b})
        changed.append(a)
    bad = m.model_copy(
        update={"floor": m.floor.model_copy(update={"accesses": tuple(changed)})}
    )
    report = verify_plan(bad, brief)
    assert any("point-only" in e for e in report["errors"])
    assert not report["passage_probe_pass"]


def test_missing_entry_is_rejected(brief, models):
    m = models[0]
    bad = m.model_copy(
        update={
            "floor": m.floor.model_copy(
                update={
                    "accesses": tuple(a for a in m.floor.accesses if not a.exterior)
                }
            )
        }
    )
    report = verify_plan(bad, brief)
    assert any("exterior entry" in e for e in report["errors"])
    assert report["status"] == "INVALID"


def test_cad_coordinate_tamper_is_detected(models, tmp_path):
    import ezdxf

    path = tmp_path / "plan.dxf"
    write_dxf(models[0], path)
    doc = ezdxf.readfile(path)
    entity = next(
        e for e in doc.modelspace().query("LWPOLYLINE") if e.dxf.layer == "ROOMS"
    )
    points = list(entity.get_points())
    points[0] = (points[0][0] + 0.5, *points[0][1:])
    entity.set_points(points)
    doc.saveas(path)
    assert verify_dxf(models[0], path)["status"] == "INVALID"


def test_cad_units_and_blocked_aperture_are_detected(models, tmp_path):
    import ezdxf

    path = tmp_path / "plan.dxf"
    write_dxf(models[0], path)
    doc = ezdxf.readfile(path)
    opening = models[0].floor.accesses[0].opening
    wall = doc.modelspace().add_lwpolyline(
        [(float(p.x), float(p.y)) for p in opening.polygon.vertices],
        close=True,
        dxfattribs={"layer": "WALLS"},
    )
    wall.set_xdata("BUILDING_AI_PLAN", [(1000, "blocked:outer")])
    doc.units = 4
    doc.saveas(path)
    errors = verify_dxf(models[0], path)["errors"]
    assert any("units" in e for e in errors) and any("blocks" in e for e in errors)


def test_version_diff_apply_undo_preserve_real_model(brief, models):
    payload = brief.model_dump(mode="json")
    next(r for r in payload["spaces"] if r["role"] == "bedroom_a").update(
        min_area_m2="14", target_area_m2="14"
    )
    edited_brief = PlanBrief.model_validate(payload)
    _, edited = solve(
        edited_brief, FAMILIES[0], parent_version_id=models[0].design_version.version_id
    )
    assert verify_plan(edited, edited_brief)["status"] == "GEOMETRY_PASS"
    change = ChangeSet.between(models[0], edited)
    assert change.differences and any(
        "polygon" in d["path"] for d in change.differences
    )
    assert (
        change.apply(change.apply(models[0]), undo=True).digest() == models[0].digest()
    )
    assert {s.element.element_id for s in edited.floor.spaces} == {
        s.element.element_id for s in models[0].floor.spaces
    }
    with pytest.raises(ValueError, match="Stale"):
        change.apply(models[1])


def test_infeasible_brief_never_emits_plan_geometry(brief, tmp_path):
    payload = brief.model_dump(mode="json")
    next(r for r in payload["spaces"] if r["role"] == "living").update(
        min_area_m2="100", target_area_m2="100", max_area_m2="100"
    )
    impossible = PlanBrief.model_validate(payload)
    report = run_job(impossible, tmp_path / "infeasible")
    assert report["status"] == "INFEASIBLE" and report["accepted_plan_count"] == 0
    assert not list((tmp_path / "infeasible").rglob("*.dxf"))
    assert not list((tmp_path / "infeasible").rglob("*.svg"))
    assert not list((tmp_path / "infeasible").rglob("model.json"))


def test_complete_product_outputs_and_no_local_mvp_claim(brief, tmp_path, monkeypatch):
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    report = run_job(brief, tmp_path / "product")
    assert report["status"] == "LOCAL_GEOMETRY_PASS"
    assert report["accepted_plan_count"] == 3
    assert report["three_options_acceptance"] == report["undo_acceptance"] == "PASS"
    root = tmp_path / "product"
    assert (root / "undo-restored/model.json").read_bytes() == (
        root / "option-1/model.json"
    ).read_bytes()
    assert (root / "undo-restored/plan.svg").read_bytes() == (
        root / "option-1/plan.svg"
    ).read_bytes()
    for index in range(1, 4):
        for name in (
            "model.json",
            "plan.svg",
            "plan.dxf",
            "validation.json",
            "dxf-validation.json",
            "areas-access.json",
        ):
            assert (root / f"option-{index}" / name).is_file()

    class References(HTMLParser):
        def handle_starttag(self, tag, attrs):
            for key, value in attrs:
                if key in {"href", "src"}:
                    assert value and "://" not in value and (root / value).is_file()

    References().feed((root / "index.html").read_text())
    assert (root / "index.html").is_file() and json.loads(
        (root / "diff.json").read_text()
    )


@pytest.mark.parametrize("value", ["NaN", "Infinity", "bad decimal", 0.1])
def test_invalid_si_values_are_not_silently_accepted(value):
    payload = json.loads(BRIEF.read_text())
    payload["partition_m"] = value
    with pytest.raises(ValueError):
        PlanBrief.model_validate(payload)


def test_wrong_brief_and_orphan_links_are_rejected(brief, models):
    changed = brief.model_copy(update={"floor_elevation_m": Decimal(3)})
    assert verify_plan(models[0], changed)["status"] == "INVALID"
    payload = copy.deepcopy(models[0].model_dump(mode="json"))
    payload["floor"]["accesses"][0]["relation"]["target_element_id"] = (
        "5b2bc8e9-0c05-5f55-9a89-d16a041c675c"
    )
    with pytest.raises(ValueError, match="Orphan"):
        BuildingPlan.model_validate(payload)


def test_narrow_aperture_fails_clear_width_and_physical_access(brief, models):
    m = models[0]
    access = m.floor.accesses[0]
    p = access.opening.polygon.vertices
    x0, y0 = min(v.x for v in p), min(v.y for v in p)
    y1 = max(v.y for v in p)
    narrow = access.opening.model_copy(
        update={"polygon": rectangle(x0, y0, x0 + Decimal("0.2"), y1)}
    )
    bad = m.model_copy(
        update={
            "floor": m.floor.model_copy(
                update={
                    "accesses": (
                        access.model_copy(update={"opening": narrow}),
                        *m.floor.accesses[1:],
                    )
                }
            )
        }
    )
    report = verify_plan(bad, brief)
    assert any("clear width" in e for e in report["errors"])
    assert not report["passage_probe_pass"]


def test_mirror_copy_and_bedroom_renaming_do_not_count_as_new_layout(brief, models):
    from building_ai.contracts.geometry import Point2D, Polygon2D

    m = models[0]
    mirrored = []
    for s in m.floor.spaces:
        polygon = Polygon2D(
            vertices=tuple(
                Point2D(x=brief.project.site.width_m - p.x, y=p.y)
                for p in s.boundary.polygon.vertices
            )
        )
        mirrored.append(
            s.model_copy(
                update={"boundary": s.boundary.model_copy(update={"polygon": polygon})}
            )
        )
    mirror = m.model_copy(
        update={"floor": m.floor.model_copy(update={"spaces": tuple(mirrored)})}
    )
    assert not compare_options([m, mirror], brief)["pairs"][0]["distinct"]
    bedrooms = {
        s.role: s.boundary.polygon
        for s in m.floor.spaces
        if s.role.startswith("bedroom")
    }
    swapped = tuple(
        s.model_copy(
            update={
                "boundary": s.boundary.model_copy(
                    update={
                        "polygon": bedrooms[
                            "bedroom_b" if s.role == "bedroom_a" else "bedroom_a"
                        ]
                    }
                )
            }
        )
        if s.role in bedrooms
        else s
        for s in m.floor.spaces
    )
    renamed = m.model_copy(
        update={"floor": m.floor.model_copy(update={"spaces": swapped})}
    )
    assert not compare_options([m, renamed], brief)["pairs"][0]["distinct"]


def test_cad_respects_model_floor_elevation(brief, tmp_path):
    raised = PlanBrief.model_validate(
        {**brief.model_dump(mode="json"), "floor_elevation_m": "3"}
    )
    _, model = solve(raised, FAMILIES[0])
    write_dxf(model, tmp_path / "raised.dxf")
    assert verify_dxf(model, tmp_path / "raised.dxf")["status"] == "DXF_PASS"


def test_bad_cad_cannot_be_published_as_a_success(brief, tmp_path, monkeypatch):
    import ezdxf

    from building_ai.design import plan_job

    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    original = plan_job.write_dxf

    def wrong_units(model, path):
        original(model, path)
        doc = ezdxf.readfile(path)
        doc.units = 4
        doc.saveas(path)

    monkeypatch.setattr(plan_job, "write_dxf", wrong_units)
    report = plan_job.run_job(brief, tmp_path / "rejected")
    assert report["accepted_plan_count"] == 0 and report["status"] == "NOT_ACCEPTED"
    assert not list((tmp_path / "rejected").rglob("plan.dxf"))
    assert len(list((tmp_path / "rejected").rglob("rejected-plan.dxf"))) == 3


def test_cad_arcs_and_hatch_material_cannot_hide_geometry_changes(models, tmp_path):
    import ezdxf

    path = tmp_path / "changed.dxf"
    write_dxf(models[0], path)
    doc = ezdxf.readfile(path)
    entity = next(
        e for e in doc.modelspace().query("LWPOLYLINE") if e.dxf.layer == "ROOMS"
    )
    points = list(entity.get_points())
    points[0] = (*points[0][:4], 0.5)
    entity.set_points(points)
    for hatch in list(doc.modelspace().query("HATCH")):
        doc.modelspace().delete_entity(hatch)
    doc.saveas(path)
    errors = verify_dxf(models[0], path)["errors"]
    assert any("bulge" in e for e in errors)
    assert any("hatch material" in e for e in errors)


@pytest.mark.parametrize("family", FAMILIES)
def test_real_solver_unknown_has_no_geometry(brief, family):
    limited = brief.model_copy(update={"solve_seconds_per_family": 1e-9})
    report, model = solve(limited, family)
    assert report["status"] == "UNKNOWN" and model is None


def test_unknown_job_is_not_infeasible_or_ci_success(brief, tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    limited = brief.model_copy(update={"solve_seconds_per_family": 1e-9})
    root = tmp_path / "unknown"
    report = run_job(limited, root)
    assert report["status"] == "UNKNOWN" and report["accepted_plan_count"] == 0
    assert all(r["solver"]["status"] == "UNKNOWN" for r in report["options"])
    assert report["three_options_acceptance"] != "PASS"
    assert report["undo_acceptance"] != "PASS"
    assert not list(root.rglob("*.dxf")) + list(root.rglob("*.svg"))
    assert not list(root.rglob("model.json"))


def test_mixed_unknown_and_proven_infeasible_stays_unknown(
    brief, tmp_path, monkeypatch
):
    from building_ai.design import plan_job

    def unresolved(brief, family):
        return {
            "family": family,
            "status": "INFEASIBLE" if family == FAMILIES[0] else "UNKNOWN",
        }, None

    monkeypatch.setattr(plan_job, "solve", unresolved)
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    report = run_job(brief, tmp_path / "mixed")
    assert report["status"] == "UNKNOWN"
    assert report["accepted_plan_count"] == 0


def test_one_accepted_plan_is_minimum_not_three_option_acceptance(
    brief, tmp_path, monkeypatch
):
    from building_ai.design import plan_job

    real_solve = plan_job.solve

    def one_family(brief, family, **kwargs):
        if family != FAMILIES[0]:
            return {"family": family, "status": "UNKNOWN"}, None
        return real_solve(brief, family, **kwargs)

    monkeypatch.setattr(plan_job, "solve", one_family)
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    report = run_job(brief, tmp_path / "one")
    assert report["status"] == "MVP_PASS" and report["accepted_plan_count"] == 1
    assert report["three_options_acceptance"] != "PASS"
    assert report["undo_acceptance"] == "PASS"


@pytest.mark.parametrize("payload", ["broken xml", "<html/>"])
def test_ci_cannot_claim_success_for_unreadable_svg(
    brief, tmp_path, monkeypatch, payload
):
    from building_ai.design import plan_job

    monkeypatch.setattr(plan_job, "write_svg", lambda m, p: p.write_text(payload))
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    root = tmp_path / "bad-svg"
    with pytest.raises(ValueError, match="Exported"):
        run_job(brief, root)
    assert not (root / "run.json").exists()


def test_exact_area_target_orders_fractional_grid_values():
    from ortools.sat.python import cp_model

    from building_ai.design.plan_solver import _area_objective_terms

    [(numerator, denominator, weight, bound)] = _area_objective_terms(
        Decimal("0.1"), [Decimal("10.009")], [(1000, 1001)]
    )
    assert (numerator, denominator) == (10009, 10)
    model = cp_model.CpModel()
    area = model.NewIntVar(1000, 1001, "area")
    deviation = model.NewIntVar(0, bound, "deviation")
    model.AddAbsEquality(deviation, denominator * area - numerator)
    model.Minimize(weight * deviation)
    solver = cp_model.CpSolver()
    assert solver.Solve(model) == cp_model.OPTIMAL
    assert solver.Value(area) == 1001


def test_exact_area_target_rejects_unsupported_coefficients():
    from building_ai.design.plan_solver import _area_objective_terms

    with pytest.raises(ValueError, match="integer range"):
        _area_objective_terms(
            Decimal("0.1"), [Decimal("10.00000000000000000001")], [(1000, 1001)]
        )


def test_exact_area_report_matches_original_targets(brief):
    report, model = solve(brief, FAMILIES[0])
    assert report["status"] in {"OPTIMAL", "FEASIBLE"}
    expected = sum(
        abs(space.area_m2() - brief.rule(space.role).target_area_m2)
        for space in model.floor.spaces
    )
    assert Decimal(report["objective_area_deviation_m2"]) == expected


def test_corridor_width_is_independently_bound_to_brief(brief, models):
    import hashlib

    changed = brief.model_copy(
        update={"corridor_clear_width_m": brief.corridor_clear_width_m + Decimal("0.1")}
    )
    rebound = models[0].model_copy(
        update={"brief_sha256": hashlib.sha256(changed.model_dump_json().encode()).hexdigest()}
    )
    report = verify_plan(rebound, changed)
    assert report["status"] == "INVALID"
    assert any("Circulation clear width" in e for e in report["errors"])


def test_wall_thickness_is_independently_bound_to_brief(brief, models):
    import hashlib

    changed = brief.model_copy(
        update={"partition_m": brief.partition_m + Decimal("0.1")}
    )
    rebound = models[0].model_copy(
        update={"brief_sha256": hashlib.sha256(changed.model_dump_json().encode()).hexdigest()}
    )
    report = verify_plan(rebound, changed)
    assert report["status"] == "INVALID"
    assert any("Interior wall strip/thickness" in e for e in report["errors"])


def test_duplicate_aperture_cannot_pass(brief, models):
    from building_ai.building_model.plan import stable_id

    model = models[0]
    access = model.floor.accesses[0]
    pid = model.project.project_id
    duplicated = access.model_copy(
        update={
            "relation": access.relation.model_copy(
                update={"relation_id": stable_id(pid, "test", "duplicate-access")}
            ),
            "opening": access.opening.model_copy(
                update={
                    "element": access.opening.element.model_copy(
                        update={"element_id": stable_id(pid, "test", "duplicate-opening")}
                    )
                }
            ),
        }
    )
    bad = model.model_copy(
        update={"floor": model.floor.model_copy(
            update={"accesses": (*model.floor.accesses, duplicated)}
        )}
    )
    assert any("apertures overlap" in e for e in verify_plan(bad, brief)["errors"])


def test_quality_review_is_bound_and_not_professional_approval(brief, models):
    from building_ai.verification.plan_compare import review_layouts

    review = review_layouts(models, brief)
    assert review["status"] == "CONCEPT_METRICS_ONLY"
    assert len(review["metrics"]) == len(models)
    assert any(item["nondominated"] for item in review["metrics"])
    for model, item in zip(models, review["metrics"], strict=True):
        assert item["model_digest"] == model.digest()
        assert item["version_id"] == model.design_version.version_id
        assert Decimal(item["area_target_deviation_m2"]) == sum(
            abs(s.area_m2() - brief.rule(s.role).target_area_m2)
            for s in model.floor.spaces
        )
        assert 0 < Decimal(item["circulation_ratio"]) < Decimal(item["net_clear_ratio"]) < 1
        assert all(Decimal(value) >= 0 for value in item["facade_contact_m"].values())
    assert review_layouts([], brief)["status"] == "NO_ACCEPTED_OPTIONS"


def test_same_problem_portal_repair(brief, models):
    from building_ai.design.portal_repair import repair_portal_defect

    parent = models[0]
    access = parent.floor.accesses[0]
    points = access.opening.polygon.vertices
    x0, x1 = min(p.x for p in points), max(p.x for p in points)
    y0, y1 = min(p.y for p in points), max(p.y for p in points)
    assert x1 - x0 > y1 - y0
    narrow = access.opening.model_copy(
        update={"polygon": rectangle(x0, y0, x0 + Decimal("0.2"), y1)}
    )
    bad = parent.model_copy(update={"floor": parent.floor.model_copy(update={
        "accesses": (access.model_copy(update={"opening": narrow}), *parent.floor.accesses[1:])
    })})
    digest = bad.digest()
    assert verify_plan(bad, brief)["status"] == "INVALID"
    child, evidence = repair_portal_defect(bad, brief)
    assert child is not None and evidence["status"] == "SCOPED_REPAIR_PASS"
    assert evidence["parent_digest"] == digest
    assert bad.digest() == digest
    assert child.brief_sha256 == bad.brief_sha256
    assert child.design_version.parent_version_id == bad.design_version.version_id
    assert child.design_version.version_id != bad.design_version.version_id
    assert child.floor.spaces == bad.floor.spaces and child.floor.walls == bad.floor.walls
    assert verify_plan(child, brief)["status"] == "GEOMETRY_PASS"
    assert repair_portal_defect(child, brief)[0] is None


def test_portal_repair_never_accepts_unrelated_room_defect(brief, models):
    from building_ai.design.portal_repair import repair_portal_defect

    bad = replace_space(models[0], "bedroom_a", ("1", "1", "4.5", "4.5"))
    child, evidence = repair_portal_defect(bad, brief)
    assert child is None and evidence["status"] == "NOT_REPAIRED"
