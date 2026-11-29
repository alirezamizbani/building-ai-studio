"""Bounded M06/M08 routing: explicit policy changes the actual searched topology."""

import hashlib

from .engines import select_engine
from .plan_solver import EXPLORATION_FAMILY, FAMILIES
from .topology_search import generated_families


def select_layout_strategy(brief):
    families = FAMILIES
    reason = "Existing three bounded spine topologies."
    if brief.layout_strategy == "SPLIT_BEDROOMS":
        families = (*FAMILIES[:2], EXPLORATION_FAMILY)
        reason = "Replace the third family with a bathroom between the two bedrooms."
    pool_count = len(families)
    if brief.layout_strategy == "EXPLORE":
        families, pool_count = generated_families()
        reason = "Enumerate band partitions, select structurally different hypotheses, vary access graph, verify each actual geometry."
    return {
        "engine": select_engine("constrained_plan", preferred="ortools"),
        "hypothesis_pool_count": pool_count,
        "policy": brief.layout_strategy,
        "families": list(families),
        "reason": reason,
        "problem_hash": hashlib.sha256(brief.model_dump_json().encode()).hexdigest(),
        "scope": "Bounded orthogonal spine search; not unrestricted topology or learned creativity.",
    }
