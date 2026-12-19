"""One injected R1 witness plus unsupported defect, separated from natural repairs."""

import argparse
import copy
import json
import sys
from pathlib import Path

from independent_eval import evaluate
from run_baseline import digest, write


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--baseline", type=Path, required=True)
    args = p.parse_args()
    root, out = args.source.resolve(), args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    sys.path[:0] = [str(root), str(root / "src")]
    from building_ai.building_model.brief import PlanBrief
    from building_ai.building_model.plan import BuildingPlan
    from building_ai.design.portal_repair import repair_portal_defect

    base = args.baseline / "brief"
    req = json.loads((base / "requirements.json").read_bytes())
    records = json.loads((base / "independent.json").read_bytes())
    observed = next((r for r in records if r["independent_status"] == "PASS" and r["selected"]), None)
    if observed is None:
        write(out / "REPAIR-RESULT.json", {"status": "BLOCKED", "reason": "no independently accepted baseline witness"})
        return 1
    model = json.loads((args.baseline / observed["file"]).read_bytes())
    brief = PlanBrief.model_validate_json((base / "input.json").read_bytes())
    v1 = copy.deepcopy(model)
    aperture = next(a for a in v1["floor"]["accesses"] if not a["exterior"])
    aperture["clear_width_m"] = "0.1"
    write(out / "V1.json", v1)
    before = evaluate(v1, req)
    child, native = repair_portal_defect(BuildingPlan.model_validate(v1), brief)
    write(out / "native-repair.json", native)
    if child is None:
        write(out / "REPAIR-RESULT.json", {"status": "FAIL", "before": before, "reason": "no repaired child"})
        return 1
    v2 = child.model_dump(mode="json")
    write(out / "V2.json", v2)
    after = evaluate(v2, req)
    unchanged = all(v1[k] == v2[k] for k in ("brief_sha256", "project", "site_boundary")) and all(
        v1["floor"][k] == v2["floor"][k] for k in ("spaces", "walls", "adjacencies", "boundary"))
    # The unsupported elevation defect is a separate negative control; the
    # independent evaluator explicitly does not assess elevation in this slice.
    unsupported = copy.deepcopy(model)
    unsupported["floor"]["elevation_m"] = "999"
    write(out / "unsupported.json", unsupported)
    other, negative = repair_portal_defect(BuildingPlan.model_validate(unsupported), brief)
    write(out / "native-unsupported.json", negative)
    ok = before["status"] == "FAIL" and after["status"] == "PASS" and unchanged and other is None
    write(out / "REPAIR-RESULT.json", {"status": "PASS" if ok else "FAIL", "injected_only": True,
          "natural_repair_rate": None, "before": before, "after": after, "unchanged_requirements_and_rooms": unchanged,
          "v1_sha256": digest(out / "V1.json"), "v2_sha256": digest(out / "V2.json"),
          "unsupported_declined": other is None, "unsupported_scope": "native elevation control, not independently scored"})
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
