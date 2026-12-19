"""Compare pinned product workers on existing dev fixtures only. Never runs H25."""

import argparse
import csv
import hashlib
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import unittest
from collections import Counter
from pathlib import Path

from independent_eval import evaluate, requirements_from_brief

HERE = Path(__file__).resolve().parent
FIXTURES = HERE.parents[1] / "fixtures" / "plan_mvp"
CASES = {"brief": "SOLVABLE_WITNESS_PENDING", "infeasible": "UNSOLVABLE_CERTIFIED", "unknown": "LOW_BUDGET_CONTROL"}
PINNED = {"main": "d3dec60599a558304c089347352204d129c878fd",
          "PR61": "88aa7138628604e1c7469ceba1b2be21c5bc2170",
          "PR64": "855c735f0dbe182b358b4c23851c86e4dfdf620b"}


def write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def table(path, fields, records):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)


def selftest(out):
    suite = unittest.defaultTestLoader.discover(str(HERE), pattern="smoke_*.py")
    with (out / "smoke.log").open("w", encoding="utf-8") as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    write(out / "SMOKE-TEST-RESULTS.json", {"passed": result.wasSuccessful(), "tests": result.testsRun,
                                         "failures": len(result.failures), "errors": len(result.errors),
                                         "skipped": len(result.skipped), "official": False})
    return result.wasSuccessful() and not result.skipped


def audit_case(name, source, output):
    folder = output / name
    folder.mkdir()
    brief_file = folder / "input.json"
    shutil.copyfile(FIXTURES / f"{name}.json", brief_file)
    brief = json.loads(brief_file.read_bytes())
    requirements = requirements_from_brief(brief)
    # These three existing fixtures explicitly exclude windows from MVP scope.
    requirements["windows_required"] = False
    write(folder / "requirements.json", requirements)
    site = brief["project"]["site"]
    min_total = sum(float(s["min_area_m2"]) for s in brief["spaces"])
    area = float(site["width_m"]) * float(site["length_m"])
    certificate = min_total > area
    if name == "infeasible" and not certificate:
        raise ValueError("negative fixture no longer has the independent area certificate")
    cmd = [sys.executable, str(HERE / "trace_worker.py"), str(folder / "trace.json"),
           "--brief", str(brief_file), "--output", str(folder / "product")]
    started = time.monotonic()
    timed_out = False
    try:
        result = subprocess.run(cmd, cwd=source, capture_output=True, timeout=70, check=False,
                                env={**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"})
        stdout, stderr, code = result.stdout, result.stderr, result.returncode
    except subprocess.TimeoutExpired as exc:
        stdout, stderr, code, timed_out = exc.stdout or b"", exc.stderr or b"", None, True
    elapsed = time.monotonic() - started
    (folder / "stdout.log").write_bytes(stdout)
    (folder / "stderr.log").write_bytes(stderr)
    report_file = folder / "product/run.json"
    run = json.loads(report_file.read_bytes()) if report_file.is_file() else {}
    options = []
    for model in sorted((folder / "product").glob("option-*/model.json")):
        audit = evaluate(json.loads(model.read_bytes()), requirements)
        index = int(model.parent.name.split("-")[-1])
        record = next((r for r in run.get("options", []) if r.get("option") == index), {})
        internal = record.get("geometry_status", record.get("verification", {}).get("status", "UNKNOWN"))
        # Do not equate selection/publication with geometry validation.
        independent = audit["status"]
        disagreement = ((internal in {"PASS", "GEOMETRY_PASS"} and independent == "FAIL") or
                        (internal in {"FAIL", "FAILED", "INVALID"} and independent == "PASS"))
        agreement = "UNKNOWN" if disagreement or independent == "UNKNOWN" or internal not in {"PASS", "GEOMETRY_PASS", "FAIL", "FAILED", "INVALID"} else "NOT_CONTRADICTORY"
        options.append({"option": index, "file": str(model.relative_to(output)), "sha256": digest(model),
                        "internal_geometry": internal, "selected": record.get("accepted", False),
                        "independent_status": independent, "agreement": agreement,
                        "checks": audit["checks"], "metrics": audit["metrics"]})
    write(folder / "independent.json", options)
    passing = [o for o in options if o["selected"] and o["independent_status"] == "PASS" and o["agreement"] != "UNKNOWN"]
    if timed_out or code not in {0, 2} or not run:
        verdict = "EXECUTION_ERROR_OR_TIMEOUT"
    elif name == "brief":
        verdict = "PASS" if passing else "FAIL_OR_UNKNOWN"
    elif name == "infeasible":
        verdict = "PASS" if run.get("status") == "INFEASIBLE" and not options else "FAIL"
    else:
        verdict = "PASS" if run.get("status") == "UNKNOWN" and not options else "FAIL"
    return {"problem": name, "certificate": "SOLVABLE_CERTIFIED_BY_INDEPENDENT_WITNESS" if name == "brief" and passing else CASES[name],
            "area_certificate": {"sum_min_m2": min_total, "site_area_m2": area, "impossible": certificate},
            "input_sha256": digest(brief_file), "requirements_sha256": digest(folder / "requirements.json"),
            "result": verdict, "returncode": code, "worker_timeout_seconds": 70,
            "elapsed_seconds_instrumented": elapsed, "native_status": run.get("status", "NOT_AVAILABLE"),
            "native_resource_limits": run.get("resource_limits"), "seed": 0,
            "options": options, "selected_independent_pass": len(passing),
            "native_issues": [issue for r in run.get("options", []) for issue in r.get("verification", {}).get("issues", []) if isinstance(issue, dict)],
            "trace": str((folder / "trace.json").relative_to(output)) if (folder / "trace.json").exists() else None}


def report(out, label, sha, records):
    failures, disagreements, calls = Counter(), [], {}
    for result in records:
        if result["trace"]:
            trace = json.loads((out / result["trace"]).read_bytes())
            calls[result["problem"]] = trace
        if result["result"] != "PASS":
            failures[(result["problem"], result["result"], result["native_status"])] += 1
        for issue in result.get("native_issues", []):
            failures[(result["problem"], "NATIVE_REJECTION", issue.get("code", "UNCLASSIFIED"))] += 1
        for option in result["options"]:
            for check in option["checks"]:
                if check["status"] in {"FAIL", "UNKNOWN"}:
                    failures[(result["problem"], check["status"], check["check"])] += 1
            if option["agreement"] == "UNKNOWN":
                disagreements.append({"problem": result["problem"], "option": option["option"],
                                      "internal": option["internal_geometry"], "independent": option["independent_status"]})
    table(out / "FAILURE-ANALYSIS.csv", ["problem", "status", "reason", "count"],
          [{"problem": p, "status": s, "reason": r, "count": n} for (p, s, r), n in failures.most_common()])
    table(out / "VERIFIER-DISAGREEMENTS.csv", ["problem", "option", "internal", "independent"], disagreements)
    write(out / "RUNTIME-TRACE.json", calls)
    write(out / "DEV-RESULTS.json", {"official": False, "label": label, "sha": sha, "records": records})
    # H25 inputs and the daily ledger were absent from the pinned trees.
    write(out / "H25-RESULTS.json", {"status": "BLOCKED", "executed": False, "official": False,
                                    "reason": "Original H25 corpus/hash and official-run ledger not supplied; no substitute",
                                    "score": None})
    table(out / "BRANCH-MATRIX.csv", ["label", "sha", "status", "dev_cases", "dev_pass", "h25"],
          [{"label": label, "sha": sha, "status": "UNOFFICIAL", "dev_cases": len(records),
            "dev_pass": sum(r["result"] == "PASS" for r in records), "h25": "BLOCKED"}])
    lines = ["# MFEB audit — unofficial", "", f"Revision: `{sha}` ({label})", "", "## Overall audit status",
             "H25 BLOCKED; only existing development fixtures executed. No regulatory/architectural quality approval.", "",
             "| Fixture | Native result | Independent selected passes | Control outcome |", "|---|---|---:|---|"]
    lines += [f"| {r['problem']} | {r['native_status']} | {r['selected_independent_pass']} | {r['result']} |" for r in records]
    lines += ["", "## Blockers", "- Original H25 and daily-run ledger absent.",
              "- Window/daylight, multi-floor and real-world codes not assessed.",
              "- No paid or local model invocation; no inference about LLM-off fallback beyond this route.",
              "- Instrumented time; each branch retains its native default budgets; no equal-budget claim."]
    (out / "AUDIT-SUMMARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "CLAUDE-REVIEW.md").write_text("\n".join(lines) + "\nSee DEV-RESULTS.json, raw logs, trace and failure tables.\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--label", choices=[*PINNED, "STAGED_LOCAL"], required=True)
    args = parser.parse_args()
    source, out = args.source.resolve(), args.output.resolve()
    if args.label in PINNED:
        sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip()
        if sha != PINNED[args.label] or subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], cwd=source).strip():
            raise ValueError("source must be clean and at the declared pinned SHA")
    else:
        sha = "STAGED_LOCAL_NOT_GIT_VERIFIED"
    out.mkdir(parents=True, exist_ok=False)
    if not selftest(out):
        raise SystemExit("G0 independent evaluator fixtures failed; product runs blocked")
    freeze = subprocess.run(["uv", "pip", "freeze", "--python", sys.executable], capture_output=True, text=True, check=False)
    (out / "pip-freeze.txt").write_text(freeze.stdout + freeze.stderr, encoding="utf-8")
    write(out / "ENVIRONMENT-MATRIX.json", {"sha": sha, "python": sys.version, "platform": platform.platform(),
                                          "ortools": importlib.metadata.version("ortools"),
                                          "shapely": importlib.metadata.version("shapely"),
                                          "lock_sha256": digest(source / "uv.lock"), "freeze_exit": freeze.returncode,
                                          "ollama": "NOT_USED; server availability not probed", "gpu": "not used"})
    records = [audit_case(case, source, out) for case in CASES]
    report(out, args.label, sha, records)
    write(out / "EVIDENCE-MANIFEST.json", [{"path": str(p.relative_to(out)), "sha256": digest(p)}
                                         for p in sorted(out.rglob("*")) if p.is_file()])
    print((out / "AUDIT-SUMMARY.md").read_text(encoding="utf-8"))
    return 0 if all(r["result"] == "PASS" for r in records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
