"""Scoped M06/M08 strategy selection; the original problem is never modified."""

import hashlib
import time


def coordinate_family(brief, family, solve):
    """A finite full-site attempt followed by authorized variable-envelope search.

    Both attempts share the per-family budget and immutable problem. A timeout
    never proves infeasibility. The existing independent publisher verifies
    the final model, not this routing record.
    """
    if brief.footprint_policy == "FULL_SITE":
        return solve(brief, family)
    problem_hash = hashlib.sha256(brief.model_dump_json().encode()).hexdigest()
    started = time.monotonic()
    budget = brief.solve_seconds_per_family
    first, model = solve(
        brief, family, full_site_only=True, time_limit_s=budget / 4
    )
    attempts = [
        {"strategy": "FULL_SITE", "solver": first, "problem_hash": problem_hash}
    ]
    selected = first
    if model is None and first["status"] in {"INFEASIBLE", "UNKNOWN"}:
        remaining = budget - (time.monotonic() - started)
        if remaining > 0:
            selected, model = solve(brief, family, time_limit_s=remaining)
            attempts.append(
                {
                    "strategy": "VARIABLE_RECTANGLE",
                    "solver": selected,
                    "problem_hash": problem_hash,
                }
            )
        else:
            selected = {
                "status": "UNKNOWN",
                "family": family,
                "scope": "Budget exhausted before authorized wider search",
            }
    if model is not None and model.brief_sha256 != problem_hash:
        raise ValueError("Strategy returned a model bound to a different problem")
    return {
        **selected,
        "strategy_attempts": attempts,
        "problem_hash": problem_hash,
        "budget_seconds": budget,
        "elapsed_strategy_seconds": time.monotonic() - started,
    }, model
