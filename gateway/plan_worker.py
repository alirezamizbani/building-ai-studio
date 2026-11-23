"""Bounded child process for the existing deterministic planner (POSIX rlimits or Windows Job)."""

import argparse
import json
import os
from pathlib import Path

CPU_SECONDS = 45
ADDRESS_BYTES = 4 * 1024**3
FILE_BYTES = 2 * 1024**2


def apply_limits():
    if os.name == "nt":
        from gateway.windows_job import worker_limits

        return worker_limits()
    import resource

    for kind, value in (
        (resource.RLIMIT_CPU, CPU_SECONDS),
        (resource.RLIMIT_AS, ADDRESS_BYTES),
        (resource.RLIMIT_FSIZE, FILE_BYTES),
    ):
        resource.setrlimit(kind, (value, value))
    return {
        "cpu_seconds": resource.getrlimit(resource.RLIMIT_CPU)[1],
        "address_space_bytes": resource.getrlimit(resource.RLIMIT_AS)[1],
        "file_bytes": resource.getrlimit(resource.RLIMIT_FSIZE)[1],
        "solver_workers": 1,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--brief", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    limits = apply_limits()
    (args.output.parent / "limits.json").write_text(json.dumps(limits, indent=2))
    from building_ai.building_model.brief import PlanBrief
    from building_ai.design.plan_job import run_job

    brief = PlanBrief.model_validate_json(args.brief.read_text(encoding="utf-8"))
    report = run_job(brief, args.output)
    source_path = args.brief.parent / "source.json"
    if source_path.is_file():
        from building_ai.verification.site_plan import check_site_binding

        context = json.loads(source_path.read_text(encoding="utf-8"))
        models = list(args.output.glob("option-*/model.json"))
        models += list(args.output.glob("version-2/model.json"))
        models += list(args.output.glob("undo-restored/model.json"))
        original = args.brief.parent / "source.dxf"
        binding = check_site_binding(brief, context, models, original_bytes=original.read_bytes() if original.is_file() else None)
        (args.output / "source.json").write_text(json.dumps(context, ensure_ascii=False), encoding="utf-8")
        (args.output / "site-validation.json").write_text(json.dumps(binding, indent=2), encoding="utf-8")
        if binding["status"] != "PASS":
            return 3
    print(json.dumps(report))
    return 0 if report["accepted_plan_count"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
