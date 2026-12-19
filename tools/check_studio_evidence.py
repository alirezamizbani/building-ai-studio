"""Independently re-read files actually downloaded through the Studio browser."""

import argparse
import hashlib
import json
from decimal import Decimal
from html import escape
from pathlib import Path
from xml.etree import ElementTree

from building_ai.building_model.brief import PlanBrief
from building_ai.building_model.plan import BuildingPlan
from building_ai.contracts.jobs import JobRecord
from building_ai.verification.plan_check import verify_plan
from building_ai.verification.plan_compare import compare_options
from building_ai.verification.plan_dxf import verify_dxf


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(root):
    browser = read(root / "browser.json")
    assert browser["status"] == "STUDIO_BROWSER_PASS"
    assert browser["interactive_undo"] == browser["interactive_edit"] == "DEFERRED"
    assert browser["javascript_errors"] == []
    assert browser["physical_divider_edit"] == browser["room_swap"] == browser["polygon_projection"] == "PASS"
    divider = read(root / "divider-edit.json")
    swap = read(root / "room-swap.json")
    proposed = read(root / "assistant-tool-proposal.json")
    assert browser["assistant_tool_explicit_command"] == "PASS"
    assert browser["assistant_tool_preview"] == browser["assistant_tool_recovery"] == "PASS"
    assert proposed["proposal"]["preview_snapshot"] == swap["job"]["options"][0]["spatial_snapshot"]
    assert swap["operation"]["transitions"] == ["PROPOSED", "APPROVED", "EXECUTING", "VERIFIED", "COMMITTED"]
    assert swap["job"]["assistant_tool_trace"]["id"] == proposed["proposal"]["id"]
    assert proposed["status"] == "TOOL_PROPOSED" and proposed["origin"] == "EXPLICIT_COMMAND"
    assert proposed["proposal"]["tool"] == "ROOM_SWAP"
    assert proposed["proposal"]["job_id"] == divider["job"]["id"]
    assert proposed["proposal"]["parent_digest"] == swap["evidence"]["parent_digest"]
    assert proposed["proposal"]["preview_child_digest"] == swap["evidence"]["child_digest"]
    assert proposed["proposal"]["command"] == swap["evidence"]["command"]
    assert browser["assistant_atomic_sequence"] == "PASS"
    compound = read(root / "assistant-sequence-proposal.json")["proposal"]
    sequence = read(root / "assistant-sequence.json")
    assert compound["tool"] == "EDIT_SEQUENCE" and sequence["status"] == "EDIT_ACCEPTED"
    assert sequence["job"]["parent_job_id"] == swap["job"]["id"]
    assert sequence["operation"]["state"] == "COMMITTED"
    assert sequence["job"]["publication"]["status"] == "PASS"
    assert sequence["job"]["options"][0]["spatial_snapshot"] == compound["preview_snapshot"]
    assert sequence["evidence"]["command"] == compound["command"]
    assert sequence["evidence"]["problem_hash"] == swap["evidence"]["problem_hash"]
    steps = sequence["evidence"]["steps"]
    assert len(steps) == 2 and [step["tool"] for step in steps] == ["ROOM_SWAP", "DIVIDER_MOVE"]
    assert steps[0]["evidence"]["parent_digest"] == swap["evidence"]["child_digest"]
    assert steps[0]["evidence"]["child_digest"] == steps[1]["evidence"]["parent_digest"]
    assert steps[1]["evidence"]["child_digest"] == compound["preview_child_digest"]
    assert all(step["evidence"]["status"] == "GEOMETRY_PASS" for step in steps)
    assert browser["assistant_joint_goals"] == "PASS"
    joint_proposal = read(root / "assistant-joint-proposal.json")["proposal"]
    joint = read(root / "assistant-joint.json")
    assert joint["status"] == "EDIT_ACCEPTED" and joint["experience_storage"] == "STORED"
    assert joint["job"]["parent_job_id"] == sequence["job"]["id"]
    assert joint["job"]["publication"]["status"] == "PASS"
    assert joint["job"]["options"][0]["spatial_snapshot"] == joint_proposal["preview_snapshot"]
    assert joint_proposal["intent"]["kind"] == "joint"
    search = joint_proposal["search"]
    assert search["attempted"] <= search["trial_limit"] == 48
    assert len(search["joint_goals"]) == 2
    # Independent area values come from the published option room schedules.
    old_areas = {s["role"]: Decimal(s["area_m2"]) for s in sequence["job"]["options"][0]["rooms"]}
    new_areas = {s["role"]: Decimal(s["area_m2"]) for s in joint["job"]["options"][0]["rooms"]}
    for goal in search["joint_goals"]:
        actual = new_areas[goal["role"]] - old_areas[goal["role"]]
        assert actual == Decimal(goal["actual_delta_m2"])
        assert abs(actual - Decimal(goal["requested_delta_m2"])) <= Decimal(search["joint_tolerance_m2"])


    assert divider["status"] == swap["status"] == "EDIT_ACCEPTED"
    assert divider["job"]["publication"]["status"] == swap["job"]["publication"]["status"] == "PASS"
    assert swap["job"]["parent_job_id"] == divider["job"]["id"]
    before = divider["job"]["options"][0]["spatial_snapshot"]
    after = swap["job"]["options"][0]["spatial_snapshot"]
    command = swap["evidence"]["command"]
    assert before["source_digest"] == command["parent_digest"]
    assert after["source_digest"] != before["source_digest"]
    assert after["problem_hash"] == before["problem_hash"]
    old_spaces = {n["node_id"]: n for n in before["levels"][0]["spaces"]}
    new_spaces = {n["node_id"]: n for n in after["levels"][0]["spaces"]}
    a, b = command["first_space_id"], command["second_space_id"]
    assert old_spaces.keys() == new_spaces.keys()
    assert new_spaces[a]["polygon"] == old_spaces[b]["polygon"]
    assert new_spaces[b]["polygon"] == old_spaces[a]["polygon"]
    assert all(old_spaces[k] == new_spaces[k] for k in old_spaces if k not in {a, b})
    assert [n for n in before["levels"][0]["physical_elements"] if n["kind"] == "wall"] == [
        n for n in after["levels"][0]["physical_elements"] if n["kind"] == "wall"
    ]
    job = read(root / "job.json")
    windows = job["limits"].get("mechanism") == "Windows Job Object"
    if windows:
        assert browser["saved_revision_release"] == "PASS"
    cases = ElementTree.parse(root / "api-tests.xml").findall(".//testcase")
    assert len(cases) >= (19 if windows else 22)
    assert all(
        not any(c.find(k) is not None for k in ("skipped", "error", "failure"))
        for c in cases
    )
    operational = JobRecord.model_validate(job["job_record"])
    assert operational.status == "COMPLETED" and operational.max_model_calls == 0
    assert operational.job_id.replace("-", "") == job["id"]
    brief = PlanBrief.model_validate(read(root / "submitted-brief.json"))
    visible = {o["option"]: o["rows"] for o in read(root / "visible-rooms.json")}
    models, checks = [], []
    for option in job["options"]:
        prefix = f"option-{option['option']}-"
        path = root / "downloads"
        model = BuildingPlan.model_validate(read(path / (prefix + "model.json")))
        geometry = verify_plan(model, brief)
        cad = verify_dxf(model, path / (prefix + "plan.dxf"))
        assert geometry["status"] == "GEOMETRY_PASS"
        assert cad["status"] == "DXF_PASS"
        assert geometry == read(path / (prefix + "validation.json"))
        assert cad == read(path / (prefix + "dxf-validation.json"))
        assert (
            ElementTree.parse(path / (prefix + "plan.svg"))
            .getroot()
            .tag.endswith("svg")
        )
        for s, summary, row in zip(
            model.floor.spaces, option["rooms"], visible[option["option"]], strict=True
        ):
            points = s.boundary.polygon.vertices
            width = str(max(p.x for p in points) - min(p.x for p in points))
            length = str(max(p.y for p in points) - min(p.y for p in points))
            assert summary["area_m2"] == row[2] == str(s.area_m2())
            assert summary["width_m"] == width and summary["length_m"] == length
            assert row[1] == f"{width} × {length}"
        models.append(model)
        checks.append(
            {
                "option": option["option"],
                "model_digest": model.digest(),
                "geometry": geometry["status"],
                "dxf": cad["status"],
                "visible_areas_dimensions": "PASS",
            }
        )
    assert compare_options(models, brief)["three_options_acceptance"] == "PASS"
    assert job["history"]["status"] == "DEFERRED"
    assert job["result"]["acceptance_demo"] is False
    assert job["result"]["undo_acceptance"] == "DEFERRED"
    assert browser["no_implicit_sample_edit"] == "PASS"
    assert not (root / "downloads/version-2-model.json").exists()
    for filename, status in (
        ("unknown-job.json", "UNKNOWN"),
        ("infeasible-job.json", "INFEASIBLE"),
    ):
        negative = read(root / filename)
        assert negative["state"] == "NO_SOLUTION" and negative["options"] == []
        assert negative["result"]["status"] == status
    limits = job["limits"]
    assert limits["cpu_seconds"] == 45 and limits["solver_workers"] == 1
    if limits.get("mechanism") == "Windows Job Object":
        assert limits["job_memory_bytes"] == 4 * 1024**3
        assert limits["kill_on_job_close"] is True
        assert limits["address_space_bytes"] is None and limits["file_bytes"] is None
        usage = job["process_usage"]
        assert 0 < usage["peak_job_commit_bytes"] <= 4 * 1024**3
        assert usage["total_processes"] >= 1
    else:
        assert limits["address_space_bytes"] == 4 * 1024**3
        assert limits["file_bytes"] == 2 * 1024**2
    windows_counts = None
    if windows:
        resources = read(root / "windows-resources.json")
        assert resources["platform"] == "win32" and resources["skipped"] == 0
        assert resources["laptop_validation"] == "NOT_TESTED"
        windows_counts = {}
        for name, minimum in (("windows", 9), ("model", 38)):
            selected = ElementTree.parse(root / f"{name}-tests.xml").findall(
                ".//testcase"
            )
            assert len(selected) >= minimum
            assert all(
                not any(c.find(k) is not None for k in ("skipped", "error", "failure"))
                for c in selected
            )
            windows_counts[name] = len(selected)
        assert resources["counts"] == {
            "windows_native": windows_counts["windows"],
            "api": len(cases),
            "model": windows_counts["model"],
        }
    report = {
        "mission": "PRODUCT-WINDOWS-01" if windows else "PRODUCT-INTEGRATION-01",
        "windows_native_and_model_tests": windows_counts,
        "status": "STUDIO_E2E_PASS",
        "checks": checks,
        "api_resource_tests_passed": len(cases),
        "api_resource_tests_skipped": 0,
        "backend_sample_version_diff_view": "DEFERRED",
        "no_implicit_sample_edit": "PASS",
        "interactive_edit": "DEFERRED",
        "interactive_undo": "DEFERRED",
        "physical_divider_edit": "PASS",
        "room_position_swap": "PASS",
        "assistant_atomic_sequence": "PASS",
        "assistant_joint_goals": "PASS",
        "polygon_projection": "PASS",
        "unknown_infeasible_no_fake_views": "PASS",
        "actual_limits": job["limits"],
        "architecture_quality": "NEEDS_DESIGN_REVIEW",
        "daylight_furniture": "UNVERIFIED",
    }
    (root / "acceptance.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def preview(root, report):
    images = [
        ("01-brief.png", "Brief واقعی کاربر"),
        ("02-three-plans.png", "سه پلان واقعی و دانلودها"),
        ("03-version-diff.png", "وضعیت واقعی کنترل و تاریخچه"),
        ("04-invalid-brief.png", "رد Brief نامعتبر"),
        ("05-unknown.png", "UNKNOWN بدون پلان ساختگی"),
        ("06-infeasible.png", "INFEASIBLE بدون پلان ساختگی"),
    ]
    sections = "".join(
        f"<h2>{label}</h2><a href='{name}'><img alt='{label}' src='{name}'></a>"
        for name, label in images
    )
    page = f"<!doctype html><html lang='fa' dir='rtl'><meta charset='utf-8'><title>Studio E2E evidence</title><style>body{{font:16px/1.8 sans-serif;max-width:1100px;margin:2rem auto}}img{{max-width:100%;border:1px solid #ddd}}</style><h1>{escape(report['mission'])} — شواهد واقعی رابط</h1><p>STUDIO_E2E_PASS فقط برای اتصال نرم‌افزاری؛ کیفیت معماری NEEDS_DESIGN_REVIEW و نورگیری/مبلمان UNVERIFIED است. Undo و ویرایش تعاملی DEFERRED هستند.</p><p><a href='acceptance.json'>پذیرش مستقل دانلودها</a> · <a href='job.json'>Job واقعی</a> · <a href='browser.json'>مرورگر</a></p><pre>{escape(json.dumps(report, indent=2))}</pre>{sections}</html>"
    (root / "index.html").write_text(page, encoding="utf-8")
    manifest = {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*"))
        if p.is_file() and p.name != "manifest.json"
    }
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    args = p.parse_args()
    report = check(args.root)
    preview(args.root, report)
    print(json.dumps(report, indent=2))
