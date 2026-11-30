"""Resource-bounded process for general building studies, sharing plan limits."""
import argparse
import json
from pathlib import Path

from gateway.plan_worker import apply_limits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--result", type=Path, required=True)
    args = parser.parse_args()
    limits = apply_limits()
    from building_ai.design.program_allocation import solve_allocation
    from building_ai.design.program_zoning import (
        realize_with_backtracking,
        search_zoning,
        solve_zoning,
    )

    from gateway.program_contract import REQUEST, digest_request

    request = REQUEST.validate_json(args.request.read_text(encoding="utf-8"))
    program = request.program
    kind = request.kind
    if kind == "allocation":
        result = {"results": [solve_allocation(program, s) for s in ("BALANCED", "GROUPED")]}
    elif kind == "zoning":
        envelope = request.envelope
        if request.allow_reallocation:
            result = realize_with_backtracking(program, request.allocation, request.alternatives, envelope)
        else:
            result = search_zoning(program, request.allocation, envelope)
    elif kind == "child":
        envelope = request.envelope
        allocation = solve_allocation(program)
        if allocation["status"] != "ALLOCATION_PASS":
            result = {"status": "CHILD_ALLOCATION_NOT_ACCEPTED", "allocation": allocation, "floors": []}
        else:
            result = {**solve_zoning(program, allocation, envelope), "child_allocation": allocation}
    else:
        raise ValueError("Unsupported worker operation")
    args.result.write_text(json.dumps({"kind": kind, "problem_hash": program.digest(), "request_hash": digest_request(request),
                                       "result": result, "limits": limits}), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
