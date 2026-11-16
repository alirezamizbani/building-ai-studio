"""Run pinned upstream engines as separate evaluation processes, without production linkage."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

FLOOR_PIN = "0f8a1421171f9576db74e5e2dd83a945bbbec412"
CONCEPT_PIN = "93c3d79e296c1674136edfdf85ca67751c08e797"


def execute(command, folder, name, *, cwd=None):
    start = time.monotonic()
    resource_file = folder / f"{name}.resources.json"
    measured = [
        sys.executable,
        str(Path(__file__).parent / "measured.py"),
        str(resource_file.resolve()),
        *command,
    ]
    result = subprocess.run(
        measured, capture_output=True, text=True, timeout=90, check=False, cwd=cwd
    )
    (folder / f"{name}.stdout").write_text(result.stdout)
    (folder / f"{name}.stderr").write_text(result.stderr)
    record = {
        "command": command,
        "returncode": result.returncode,
        "elapsed_seconds": time.monotonic() - start,
    }
    (folder / f"{name}.execution.json").write_text(json.dumps(record, indent=2) + "\n")
    if result.returncode:
        raise RuntimeError(f"Evaluation failed at {name}; see captured evidence")
    return result.stdout


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--floorplan6", type=Path, required=True)
    parser.add_argument("--concept", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    for repo, pin, name in (
        (args.floorplan6, FLOOR_PIN, "floorplan6"),
        (args.concept, CONCEPT_PIN, "concept"),
    ):
        sha = execute(
            ["git", "-C", str(repo), "rev-parse", "HEAD"], args.output, name + "-pin"
        ).strip()
        dirty = execute(
            ["git", "-C", str(repo), "status", "--porcelain"],
            args.output,
            name + "-clean",
        ).strip()
        if dirty:
            raise ValueError("Evaluation source checkout must be clean")
        if sha != pin:
            raise ValueError("Evaluation checkout is not pinned")
        (args.output / f"{name}.LICENSE.txt").write_text((repo / "LICENSE").read_text())
    here = Path(__file__).resolve().parent
    outcomes = {}
    for engine in ("floorplan6", "floorplan6-house", "cpsat"):
        command = [sys.executable, str(here / "probe.py"), engine]
        if engine.startswith("floorplan6"):
            command += ["--upstream", str(args.floorplan6.resolve())]
        outcomes[engine] = json.loads(execute(command, args.output, engine))
    script = (
        args.concept.resolve()
        / "skills/architectural-concept-design/scripts/concept.py"
    )
    template = (
        args.concept.resolve()
        / "skills/architectural-concept-design/assets/templates/design.json"
    )
    check = json.loads(
        execute(
            [sys.executable, str(script), "check", str(template), "--json"],
            args.output,
            "concept-check",
        )
    )
    execute(
        [
            sys.executable,
            str(script),
            "build",
            str(template),
            "--skip-model",
            "--out",
            str((args.output / "concept-native").resolve()),
        ],
        args.output,
        "concept-build",
    )
    selected_tests = {}
    floor_tests = [
        "tests/test_plan_contract.py::test_plan_contract_shape_and_json",
        "tests/test_plan_contract.py::test_plan_contract_includes_windows",
        "tests/test_plan_contract.py::test_plan_contract_walls_and_doors",
        "tests/test_plan_contract.py::test_plan_contract_without_template_no_doors",
        "tests/test_pack_loader.py",
    ]
    concept_tests = [
        "tests/test_geometry.py",
        "tests/test_model.py",
        "tests/test_rules.py",
    ]
    for repo, nodes, name in (
        (args.floorplan6, floor_tests, "floorplan6-tests"),
        (args.concept, concept_tests, "concept-tests"),
    ):
        stdout = execute(
            [sys.executable, "-m", "pytest", "-q", *nodes], args.output, name, cwd=repo
        )
        match = re.search(r"(\d+) passed", stdout)
        selected_tests[name] = {
            "passed": int(match.group(1)) if match else None,
            "selection": nodes,
            "full_upstream_suite": False,
        }
    import ezdxf

    dxf = args.output / "concept-native/drawings/model_1to1_metres.dxf"
    doc = ezdxf.readfile(dxf)
    audit = doc.audit()
    outcomes["concept"] = {
        "checks": check,
        "dxf_audit_errors": len(audit.errors),
        "dxf_audit_fixes": len(audit.fixes),
        "dxf_units": doc.units,
        "dxf_bytes": dxf.stat().st_size,
        "dxf_sha256": hashlib.sha256(dxf.read_bytes()).hexdigest(),
        "build_resources": json.loads(
            (args.output / "concept-build.resources.json").read_text()
        ),
        "note": "Native public JSON fixture, not an automatic brief-to-layout solver; PDF path uses isolated AGPL PyMuPDF",
    }
    summary = {
        "floorplan6_pin": FLOOR_PIN,
        "concept_pin": CONCEPT_PIN,
        "outcomes": outcomes,
        "selected_upstream_tests": selected_tests,
        "selected": "OR-Tools CP-SAT + Shapely + existing ezdxf",
        "license_boundary": "AGPL planner and PyMuPDF are evaluation-only; no code, import or dependency in the production package",
        "equivalence": "Capability benchmarks are not equal-brief or regulatory certification",
    }
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"selected": summary["selected"], "evidence": str(args.output)}))


if __name__ == "__main__":
    main()
