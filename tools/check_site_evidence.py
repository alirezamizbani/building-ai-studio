"""Independently re-read browser-downloaded canonical, DXF and source files."""

import argparse
import hashlib
import json
from pathlib import Path

from building_ai.building_model.brief import PlanBrief
from building_ai.building_model.plan import BuildingPlan
from building_ai.verification.plan_check import verify_plan
from building_ai.verification.plan_compare import compare_options
from building_ai.verification.plan_dxf import verify_dxf
from building_ai.verification.site_plan import check_site_binding


def check(root):
    def read(path):
        return json.loads(path.read_text(encoding="utf-8"))

    files = root / "downloads"
    browser = read(root / "browser.json")
    assert browser["status"] == "PASS" and not browser["javascript_errors"]
    session = read(root / "confirmed-session.json")
    brief = PlanBrief.model_validate(session["brief"])
    context = read(files / "source.json")
    assert context["session_id"] == session["id"]
    assert context["answers"] == session["answers"]
    models = []
    records = []
    for option in read(root / "job.json")["options"]:
        name = f'option-{option["option"]}-'
        model_path = files / (name + "model.json")
        model = BuildingPlan.model_validate_json(model_path.read_text(encoding="utf-8"))
        assert verify_plan(model, brief)["status"] == "GEOMETRY_PASS"
        cad = verify_dxf(model, files / (name + "plan.dxf"))
        assert cad["status"] == "DXF_PASS"
        assert cad == read(files / (name + "dxf-validation.json"))
        models.append(model)
        records.append({"option": option["option"], "geometry": "GEOMETRY_PASS", "dxf": "DXF_PASS"})
    binding = check_site_binding(brief, context, [files / f'option-{o["option"]}-model.json' for o in read(root / "job.json")["options"]], original_bytes=(files / "source.dxf").read_bytes())
    assert binding["status"] == "PASS", binding
    assert read(files / "site-validation.json")["status"] == "PASS"
    assert compare_options(models, brief)["three_options_acceptance"] == "PASS"
    assert read(files / "undo.json")["status"] == "PASS"
    result = {"status": "SITE_TO_PLAN_PASS", "plans": records, "source_binding": binding,
              "three_options": "PASS", "interactive_undo": "DEFERRED", "architectural_quality": "NEEDS_DESIGN_REVIEW"}
    (root / "independent-check.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    manifest = {str(p.relative_to(root)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob("*") if p.is_file() and p.name != "manifest.json"}
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    print(json.dumps(check(parser.parse_args().root), indent=2))
