"""Summarize bounded runtime witnesses against PR61's upgrade claims, not family counts."""

import argparse
import ast
import json
from pathlib import Path

from run_baseline import digest, table, write

CLAIM = "PR #61 upgrade process (P0-P8); design claims, not accepted capabilities"
# A row marked IMPLEMENTED_AND_RUN proves only the particular operation, not the broad P gate.
ROWS = [
    ("P0", "H/Git reconciliation and all 150 families", "", "", "UNKNOWN_OR_NOT_TESTED"),
    ("P1", "Bounded plan coordinator job", "src/building_ai/design/plan_job.py", "run_job", "IMPLEMENTED_AND_RUN"),
    ("P1", "Same-problem aperture R1 on naturally rejected V1", "src/building_ai/design/portal_repair.py", "repair_portal_defect", "PARTIAL_IMPLEMENTATION"),
    ("P2", "Local Qwen proposal and confirmed variable program", "gateway/architect_assistant.py", "propose_program", "PARTIAL_IMPLEMENTATION"),
    ("P3", "Bounded topology strategy routing", "src/building_ai/design/layout_strategy.py", "select_layout_strategy", "IMPLEMENTED_AND_RUN"),
    ("P3", "Bounded geometry solver", "src/building_ai/design/plan_solver.py", "solve", "IMPLEMENTED_AND_RUN"),
    ("P3", "Internal independent geometry check", "src/building_ai/verification/plan_check.py", "verify_plan", "IMPLEMENTED_AND_RUN"),
    ("P4", "Physical multi-floor cores and detailed units (zoning is partial)", "src/building_ai/design/program_zoning.py", "solve_zoning", "PARTIAL_IMPLEMENTATION"),
    ("P5", "Graph proposal search / R2-R3 causal repair", "src/building_ai/design/topology.py", "propose_topologies", "PARTIAL_IMPLEMENTATION"),
    ("P6", "Licensed learned cross-project retrieval and generalization", "", "", "UNKNOWN_OR_NOT_TESTED"),
    ("P7", "Bound DXF upload and HTTP job submission", "gateway/plan_service.py", "submit", "IMPLEMENTED_AND_RUN"),
    ("P7", "DXF readback within worker (not native CAD roundtrip)", "src/building_ai/verification/plan_dxf.py", "verify_dxf", "IMPLEMENTED_AND_RUN"),
    ("P8", "Official H25 and matched full A/B/C", "", "", "UNKNOWN_OR_NOT_TESTED"),
]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    root, out = args.source, args.output
    results = json.loads((out / "DEV-RESULTS.json").read_bytes())
    traces = json.loads((out / "RUNTIME-TRACE.json").read_bytes())
    api_file = out / "api/API-TRACE.json"
    sources = [(f"{case}/trace.json", tr["calls"]) for case, tr in traces.items()]
    if api_file.is_file():
        sources.append(("api/API-TRACE.json", json.loads(api_file.read_bytes())["calls"]))
        sources.extend((str(f.relative_to(out)), json.loads(f.read_bytes())["calls"])
                       for f in sorted((out / "api").glob("worker-trace-*.json")))
    items = []
    for gate, capability, path, func, requested in ROWS:
        line, evidence = "", []
        if path and (root / path).is_file():
            tree = ast.parse((root / path).read_text(encoding="utf-8"))
            line = next((node.lineno for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == func), "")
        if line:
            evidence = [name for name, calls in sources if any(c["file"] == path and c["function"] == func for c in calls)]
        if requested == "IMPLEMENTED_AND_RUN":
            status = requested if evidence else "UNKNOWN_OR_NOT_TESTED"
        else:
            status = requested if line or not path else "UNKNOWN_OR_NOT_TESTED"
        items.append({"gate": gate, "capability": capability, "status": status, "sha": results["sha"],
                      "file": path, "line": line, "function": func, "claimed_by": CLAIM,
                      "verified_by": "; ".join(evidence),
                      "scope": "function execution only; no causal ablation or whole-gate acceptance"})
    table(out / "MFEB-CAPABILITY-MATRIX.csv", list(items[0]), items)
    manifest_path = out / "EVIDENCE-MANIFEST.json"
    write(manifest_path, [{"path": str(f.relative_to(out)), "sha256": digest(f)}
                          for f in sorted(out.rglob("*")) if f.is_file() and f != manifest_path])


if __name__ == "__main__":
    main()
