"""Re-read Actions product files and JUnit; never substitute solver success for checks."""

import argparse
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

from building_ai.building_model.brief import PlanBrief
from building_ai.building_model.history import ChangeSet
from building_ai.building_model.plan import BuildingPlan
from building_ai.verification.plan_check import verify_plan
from building_ai.verification.plan_compare import compare_options, review_layouts
from building_ai.verification.plan_dxf import verify_dxf
from building_ai.verification.verdict_adapter import validate_verdict_bundle


def read(path):
    return json.loads(path.read_text())


def check_product(root):
    brief = PlanBrief.model_validate(read(root / "brief.json"))
    run = read(root / "run.json")
    assert run["status"] == "MVP_PASS"
    assert run["accepted_plan_count"] == 3
    assert run["three_options_acceptance"] == run["undo_acceptance"] == "PASS"
    assert not run["regulatory_approval"]
    assert not run["professional_architectural_quality_approval"]
    models, checks = [], []
    for name in ("option-1", "option-2", "option-3", "version-2", "undo-restored"):
        folder = root / name
        model = BuildingPlan.model_validate(read(folder / "model.json"))
        active_brief = (
            PlanBrief.model_validate(read(root / "edited-brief.json"))
            if name == "version-2"
            else brief
        )
        geometry = verify_plan(model, active_brief)
        cad = verify_dxf(model, folder / "plan.dxf")
        assert geometry["status"] == "GEOMETRY_PASS", geometry
        assert geometry["reachable_space_count"] == 6 and geometry["passage_probe_pass"]
        assert cad["status"] == "DXF_PASS", cad
        assert geometry == read(folder / "validation.json")
        assert cad == read(folder / "dxf-validation.json")
        assert ElementTree.parse(folder / "plan.svg").getroot().tag == (
            "{http://www.w3.org/2000/svg}svg"
        )
        schedule = read(folder / "areas-access.json")
        assert schedule == {
            "areas": geometry["areas"],
            "accesses": geometry["accesses"],
            "adjacencies": geometry["adjacencies"],
            "model_digest": model.digest(),
        }
        if name.startswith("option-"):
            index = int(name.split("-")[1])
            record = next(r for r in run["options"] if r["option"] == index)
            assert record["accepted"] is True
            assert record["verification"] == {
                "status": geometry["status"],
                "model_digest": model.digest(),
                "problem_hash": hashlib.sha256(active_brief.model_dump_json().encode()).hexdigest(),
                "version_id": model.design_version.version_id,
                "issues": geometry["issues"],
                "dxf_errors": cad.get("errors", []),
            }, "Candidate verification evidence does not match independent readback"
            assert validate_verdict_bundle(record["verdict_bundle"], model, active_brief, folder, geometry, cad) == "PASS"
            models.append(model)
        checks.append(
            {
                "folder": name,
                "model_digest": model.digest(),
                "geometry": geometry["status"],
                "dxf": cad["status"],
            }
        )
    comparison = compare_options(models, brief)
    comparison["quality_review"] = review_layouts(models, brief)
    assert comparison == read(root / "comparison.json")
    assert comparison["three_options_acceptance"] == "PASS"
    changes = ChangeSet.model_validate(read(root / "changeset.json"))
    edited = BuildingPlan.model_validate(read(root / "version-2/model.json"))
    restored = BuildingPlan.model_validate(read(root / "undo-restored/model.json"))
    assert changes == ChangeSet.between(models[0], edited)
    assert changes.apply(models[0]) == edited
    assert changes.apply(edited, undo=True) == restored == models[0]
    assert list(changes.differences) == read(root / "diff.json")
    for filename in ("model.json", "plan.svg"):
        assert (root / "option-1" / filename).read_bytes() == (
            root / "undo-restored" / filename
        ).read_bytes()
    for entry in read(root / "manifest.json"):
        path = (root / entry["path"]).resolve()
        assert path.is_relative_to(root.resolve())
        assert len(path.read_bytes()) == entry["bytes"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == entry["sha256"]

    class References(HTMLParser):
        def handle_starttag(self, tag, attrs):
            for key, value in attrs:
                if key in {"src", "href"}:
                    assert value and ":" not in value
                    path = (root / value).resolve()
                    assert path.is_relative_to(root.resolve()) and path.is_file()

    References().feed((root / "index.html").read_text())
    return checks


def check(root):
    cases = ElementTree.parse(root / "logs/tests.xml").findall(".//testcase")
    assert len(cases) >= 576, "Full current suite must run with the planner extra"
    for case in cases:
        assert not any(
            case.find(tag) is not None for tag in ("skipped", "error", "failure")
        )
    checks = check_product(root / "product")
    check_product(root / "repeat")
    for name in ("option-1", "option-2", "option-3", "version-2", "undo-restored"):
        for filename in ("model.json", "plan.svg"):
            assert (root / "product" / name / filename).read_bytes() == (
                root / "repeat" / name / filename
            ).read_bytes()
    negative = {}
    for name, status in (("infeasible", "INFEASIBLE"), ("unknown", "UNKNOWN")):
        folder = root / name
        run = read(folder / "run.json")
        assert run["status"] == status and run["accepted_plan_count"] == 0
        assert all(r["solver"]["status"] == status for r in run["options"])
        assert run["three_options_acceptance"] != "PASS"
        assert run["undo_acceptance"] != "PASS"
        assert not any(folder.rglob("*.dxf")) and not any(folder.rglob("*.svg"))
        assert not any(folder.rglob("model.json"))
        negative[name] = {"status": status, "no_fabricated_geometry": True}
    return {
        "status": "ACCEPTANCE_PASS",
        "tests_passed": len(cases),
        "tests_skipped": 0,
        "minimum_mvp": "PASS",
        "three_options": "PASS",
        "undo": "PASS",
        "repeat_model_svg_bytes": "PASS",
        "rechecked_files": checks,
        "negative_cases": negative,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    report = check(args.root)
    (args.root / "acceptance.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
