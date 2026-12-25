"""MVP-PLAN-01: brief → canonical model → independent checks → real files."""

import argparse
import hashlib
import json
import os
import time
from html import escape
from itertools import combinations
from pathlib import Path
from xml.etree import ElementTree

from building_ai.building_model.brief import PlanBrief
from building_ai.building_model.history import ChangeSet
from building_ai.contracts.verification import VerificationStatus
from building_ai.exporters.plan_files import write_dxf, write_svg
from building_ai.foundation.process_usage import process_usage
from building_ai.verification.plan_check import verify_plan
from building_ai.verification.plan_compare import compare_options, review_layouts
from building_ai.verification.plan_dxf import verify_dxf
from building_ai.verification.verdict_adapter import (
    build_verdict_bundle,
    classify_report,
)

from .layout_strategy import select_layout_strategy
from .plan_solver import solve
from .portal_repair import repair_portal_defect
from .search_identity import attempt_signature, search_signature


def write_json(path, value):
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


_CHECK_NOT_RUN = object()


def _publish(model, brief, directory, *, geometry_report=_CHECK_NOT_RUN):
    directory.mkdir(parents=True, exist_ok=False)
    checked = verify_plan(model, brief) if geometry_report is _CHECK_NOT_RUN else geometry_report
    write_json(directory / "validation.json", checked)
    write_json(directory / "model.json", model.model_dump(mode="json"))
    if classify_report("plan.geometry", checked)[0] != VerificationStatus.PASS:
        return False, checked, None
    write_svg(model, directory / "plan.svg")
    write_dxf(model, directory / "plan.dxf")
    # Check the actual published model/SVG, not just the in-memory model.
    restored = type(model).model_validate_json((directory / "model.json").read_text(encoding="utf-8"))
    if restored != model:
        raise ValueError("Exported model JSON differs from the accepted model")
    try:
        svg = ElementTree.parse(directory / "plan.svg").getroot()
    except ElementTree.ParseError as error:
        raise ValueError("Exported SVG is not readable XML") from error
    if svg.tag != "{http://www.w3.org/2000/svg}svg":
        raise ValueError("Exported file is not an SVG document")
    cad = verify_dxf(model, directory / "plan.dxf")
    write_json(directory / "dxf-validation.json", cad)
    if classify_report("plan.dxf", cad)[0] != VerificationStatus.PASS:
        # Keep failed CAD explicitly separate from downloadable accepted plan names.
        for name in ("plan.svg", "plan.dxf"):
            (directory / name).rename(directory / ("rejected-" + name))
        return False, checked, cad
    write_json(
        directory / "areas-access.json",
        {
            "areas": checked["areas"],
            "accesses": checked["accesses"],
            "adjacencies": checked["adjacencies"],
            "model_digest": model.digest(),
        },
    )
    return True, checked, cad


def run_job(brief: PlanBrief, output: Path, *, acceptance_demo: bool = False):
    output.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    write_json(output / "brief.json", brief.model_dump(mode="json"))
    accepted, results = [], []
    verified_signatures = {}
    strategy = select_layout_strategy(brief)
    for index, family in enumerate(strategy["families"], 1):
        solver, model = solve(brief, family)
        record = {
            "option": index,
            "family": family,
            "solver": solver,
            "attempt_key": attempt_signature(strategy["problem_hash"], family, brief.solve_seconds_per_family),
            "accepted": False,
            "verification": {"status": "NOT_RUN", "issues": []},
        }
        if model is not None:
            initial = verify_plan(model, brief)
            domain_status, reason = classify_report("plan.geometry", initial)
            decision = {
                "input_model_digest": model.digest(),
                "geometry_verdict": domain_status.value,
                "reason": reason,
            }
            if domain_status == VerificationStatus.BLOCKED:
                decision["action"] = "BLOCKED_EVIDENCE"
                record["repair"] = {"status": "NOT_REPAIRED", "reason": reason}
            elif domain_status == VerificationStatus.PASS:
                decision["action"] = "VERIFY_EXPORT"
                record["repair"] = {"status": "NOT_NEEDED"}
            else:
                # The only currently qualified repair operator is rectangular
                # aperture repair. Do not retry blindly on other defects.
                targeted = any(
                    issue["code"] == "ACCESS_CLEAR_WIDTH_INVALID"
                    and issue.get("opening_id")
                    for issue in initial["issues"]
                )
                same_problem = (
                    model.brief_sha256 == strategy["problem_hash"]
                    and model.project == brief.project
                )
                if not targeted or not same_problem:
                    decision["action"] = "REJECT_UNSUPPORTED_DEFECT"
                    record["repair"] = {
                        "status": "NOT_REPAIRED",
                        "reason": "No qualified same-problem repair operator",
                    }
                else:
                    decision["action"] = "REPAIR_R1_APERTURE"
                    rejected = output / f"rejected-parent-{index}"
                    rejected.mkdir()
                    write_json(rejected / "model.json", model.model_dump(mode="json"))
                    write_json(rejected / "validation.json", initial)
                    child, repair = repair_portal_defect(model, brief)
                    write_json(output / f"repair-{index}.json", repair)
                    record["repair"] = repair
                    if child is not None:
                        model = child
            record["decision"] = decision
            passed, checked, cad = _publish(
                model, brief, output / f"option-{index}",
                geometry_report=(initial if model.digest() == decision["input_model_digest"]
                                 else _CHECK_NOT_RUN),
            )
            checked_view = checked if isinstance(checked, dict) else {}
            cad_view = cad if isinstance(cad, dict) else {}
            record.update(
                accepted=passed,
                geometry_status=checked_view.get("status", "UNKNOWN"),
                dxf_status=cad_view.get("status", "UNKNOWN") if cad is not None else "NOT_EXPORTED",
                verification={
                    "status": checked_view.get("status", "UNKNOWN"),
                    "model_digest": model.digest(),
                    "problem_hash": strategy["problem_hash"],
                    "version_id": model.design_version.version_id,
                    "issues": checked_view.get("issues", []),
                    "dxf_errors": cad_view.get("errors", []),
                },
            )
            bundle = build_verdict_bundle(model, brief, output / f"option-{index}", checked, cad)
            record["verdict_bundle"] = bundle
            signature = search_signature(model, strategy["problem_hash"])
            record["search_signature"] = signature
            if passed and bundle["status"] == "PASS":
                if signature in verified_signatures:
                    record.update(accepted=False, geometry_and_dxf_valid=True,
                                  selection_status="VALID_REPEAT",
                                  repeat_of=verified_signatures[signature])
                else:
                    verified_signatures[signature] = index
                    accepted.append(model)
            else:
                record["accepted"] = False
        else:
            record["decision"] = {"action": {
                "INFEASIBLE": "NEXT_SCOPED_HYPOTHESIS",
                "UNKNOWN": "NEXT_BOUNDED_HYPOTHESIS",
            }.get(solver.get("status"), "NO_CANDIDATE"),
                "solver_status": solver.get("status")}
        results.append(record)
    if (brief.layout_strategy == "GRAPH_SEARCH" or brief.compact_search or brief.reference_search) and accepted:
        # Compare measured proxies across the complete independently valid pool.
        # Preserve diversity first, then prefer nondominated candidates without
        # inventing weights for incomparable architectural qualities.
        pool_quality = review_layouts(accepted, brief)
        nondominated = {m["model_digest"] for m in pool_quality["metrics"] if m["nondominated"]}
        write_json(output / "search-quality.json", pool_quality)
        for count in range(min(3, len(accepted)), 0, -1):
            distinct = [group for group in combinations(accepted, count)
                        if all(p["distinct"] for p in compare_options(group, brief)["pairs"])]
            if distinct:
                selected = min(distinct, key=lambda group: (
                    -sum(model.digest() in nondominated for model in group),
                    sum(abs(space.area_m2() - brief.rule(space.role).target_area_m2)
                        for model in group for space in model.floor.spaces),
                    tuple(model.family for model in group),
                ))
                break
        selected_families = {model.family for model in selected}
        for record in results:
            if record["accepted"]:
                record["geometry_and_dxf_valid"] = True
                record["pool_nondominated"] = record["verification"]["model_digest"] in nondominated
                record["accepted"] = record["family"] in selected_families
                record["selection_status"] = "SELECTED" if record["accepted"] else "VALID_NOT_SELECTED"
        accepted = list(selected)
    comparison = compare_options(accepted, brief)
    comparison["quality_review"] = review_layouts(accepted, brief)
    write_json(output / "comparison.json", comparison)
    undo = {"status": "DEFERRED", "reason": "Interactive revision is not implemented; no automatic sample edit"}
    if acceptance_demo:
        undo = {"status": "NOT_MET", "reason": "No accepted base version"}
    sample_edit = brief.rule("bedroom_a").min_area_m2 < 14 <= brief.rule("bedroom_a").max_area_m2
    if acceptance_demo and accepted and not sample_edit:
        undo = {"status": "NOT_APPLICABLE", "reason": "Sample edit is outside the active Brief"}
    if acceptance_demo and accepted and sample_edit:
        original = accepted[0]
        payload = brief.model_dump(mode="json")
        for rule in payload["spaces"]:
            if rule["role"] == "bedroom_a":
                rule.update(min_area_m2="14", target_area_m2="14")
        edited_brief = PlanBrief.model_validate(payload)
        solver, edited = solve(
            edited_brief,
            original.family,
            parent_version_id=original.design_version.version_id,
        )
        if edited is not None:
            passed, _, _ = _publish(edited, edited_brief, output / "version-2")
            if passed:
                changes = ChangeSet.between(original, edited)
                applied = changes.apply(original)
                restored = changes.apply(applied, undo=True)
                restored_ok, _, _ = _publish(restored, brief, output / "undo-restored")
                write_json(
                    output / "edited-brief.json", edited_brief.model_dump(mode="json")
                )
                write_json(output / "changeset.json", changes.model_dump(mode="json"))
                write_json(output / "diff.json", list(changes.differences))
                ids_equal = [s.element.element_id for s in original.floor.spaces] == [
                    s.element.element_id for s in edited.floor.spaces
                ]
                undo = {
                    "status": "PASS"
                    if restored_ok
                    and restored.digest() == original.digest()
                    and ids_equal
                    else "NOT_MET",
                    "before_version": original.design_version.version_id,
                    "after_version": edited.design_version.version_id,
                    "original_digest": original.digest(),
                    "restored_digest": restored.digest(),
                    "stable_space_ids_preserved": ids_equal,
                    "changed_fields": len(changes.differences),
                }
        if undo["status"] == "NOT_MET":
            undo["edit_solver"] = solver
    write_json(output / "undo.json", undo)
    is_ci = os.environ.get("GITHUB_ACTIONS") == "true"
    infeasible = all(r["solver"]["status"] == "INFEASIBLE" for r in results)
    unresolved = all(
        r["solver"]["status"] in {"INFEASIBLE", "UNKNOWN"} for r in results
    )
    evidence_blocked = sum(r.get("verdict_bundle", {}).get("status") == "BLOCKED" for r in results)
    status = (
        "MVP_PASS"
        if acceptance_demo and is_ci and comparison["three_options_acceptance"] == "PASS"
        and undo["status"] == "PASS"
        else "LOCAL_GEOMETRY_PASS"
        if accepted
        else "INFEASIBLE"
        if infeasible
        else "UNKNOWN"
        if unresolved or evidence_blocked
        else "NOT_ACCEPTED"
    )
    run = {
        "mission": "MVP-PLAN-01",
        "status": status,
        "accepted_plan_count": len(accepted),
        "evidence_blocked_count": evidence_blocked,
        "three_options_acceptance": comparison["three_options_acceptance"],
        "strategy": strategy,
        "diversity_pairs": comparison["pairs"],
        "quality_review": comparison["quality_review"],
        "undo_acceptance": undo["status"],
        "acceptance_demo": acceptance_demo,
        "product_qualification": "INDEPENDENT_ACCEPTANCE_REQUIRED",
        "options": results,
        "regulatory_approval": False,
        "professional_architectural_quality_approval": False,
        "scope": strategy["scope"],
        "acceptance_environment": "GitHub Actions"
        if is_ci
        else "local; MVP_PASS requires Actions evidence",
        "github_run_id": os.environ.get("GITHUB_RUN_ID") if is_ci else None,
        "elapsed_seconds": time.monotonic() - start,
        **process_usage(),
        "resource_limits": {
            "solver_workers": 1,
            "seconds_per_family": brief.solve_seconds_per_family,
            "max_solver_attempts": strategy["max_solver_attempts"],
        },
    }
    write_json(output / "run.json", run)
    _preview(output, run, accepted)
    manifest = [
        {
            "path": str(p.relative_to(output)),
            "bytes": p.stat().st_size,
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
        }
        for p in sorted(output.rglob("*"))
        if p.is_file()
    ]
    write_json(output / "manifest.json", manifest)
    return run


def _preview(output, run, models):
    cards = []
    for record in run["options"]:
        if not record["accepted"]:
            continue
        index = record["option"]
        model = next(m for m in models if m.family == record["family"])
        rows = "".join(
            f"<tr><td>{escape(s.label)}</td><td>{s.area_m2():.2f} m²</td></tr>"
            for s in model.floor.spaces
        )
        cards.append(
            f'<article><h2>Option {index}</h2><a href="option-{index}/plan.svg"><img alt="Concept plan option {index}" src="option-{index}/plan.svg"></a><table>{rows}</table><p><a href="option-{index}/model.json">Building model JSON</a> · <a href="option-{index}/plan.dxf">DXF in metres</a> · <a href="option-{index}/validation.json">Checks</a></p></article>'
        )
    page = '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Building AI Studio · First concept plans</title><style>body{font:16px system-ui;margin:2rem;background:#eef2f4;color:#172d39}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:1rem}article{background:white;padding:1rem;border-radius:12px}img{width:100%}td{padding:.2rem 1rem}a{color:#155f81}</style>'
    page += "<h1>Building AI Studio · Concept plans</h1><p>Measured geometry and explicit test brief only. Not regulatory approval or a professional architectural design.</p>"
    page += f"<p>Status: {run['status']}</p>"
    page += (
        f"<p>Accepted options: {run['accepted_plan_count']} · Three layouts: {run['three_options_acceptance']} · Undo: {run['undo_acceptance']}</p><main>"
        + "".join(cards)
        + '</main><p><a href="brief.json">Brief and assumptions</a> · <a href="comparison.json">Compare layouts</a> · <a href="diff.json">Version changes</a> · <a href="undo-restored/plan.svg">Restored prior plan</a></p></html>'
    )
    if run["undo_acceptance"] != "PASS":
        page = page.replace(
            ' · <a href="diff.json">Version changes</a> · <a href="undo-restored/plan.svg">Restored prior plan</a>',
            "",
        )
    (output / "index.html").write_text(page, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--brief", type=Path, required=True)
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="New directory; existing output is never overwritten",
    )
    parser.add_argument("--acceptance-demo", action="store_true", help="Run the explicit legacy version/undo acceptance fixture")
    args = parser.parse_args()
    brief = PlanBrief.model_validate_json(args.brief.read_text(encoding="utf-8"))
    report = run_job(brief, args.output, acceptance_demo=args.acceptance_demo)
    print(json.dumps(report, indent=2))
    return 0 if report["accepted_plan_count"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

