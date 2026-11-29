"""Bounded M06/M08 routing: explicit policy changes the actual searched topology."""

import hashlib

from .plan_solver import EXPLORATION_FAMILY, FAMILIES


def select_layout_strategy(brief):
    families = FAMILIES
    reason = "Existing three bounded spine topologies."
    if brief.layout_strategy == "SPLIT_BEDROOMS":
        families = (*FAMILIES[:2], EXPLORATION_FAMILY)
        reason = "Replace the third family with a bathroom between the two bedrooms."
    return {
        "policy": brief.layout_strategy,
        "families": list(families),
        "reason": reason,
        "problem_hash": hashlib.sha256(brief.model_dump_json().encode()).hexdigest(),
        "scope": "Three orthogonal spine families per run; not unrestricted topology search.",
    }
