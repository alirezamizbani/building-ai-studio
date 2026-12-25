"""Bounded M06/M08 routing: explicit policy changes the actual searched topology."""

import hashlib

from .plan_solver import EXPLORATION_FAMILY, FAMILIES
from .topology import propose_topologies


def select_layout_strategy(brief):
    families = FAMILIES
    generated_count, selected = 0, []
    reason = "Existing three bounded spine topologies."
    if brief.layout_strategy == "SPLIT_BEDROOMS":
        families = (*FAMILIES[:2], EXPLORATION_FAMILY)
        reason = "Replace the third family with a bathroom between the two bedrooms."
    reference = None
    if brief.layout_strategy in ("GRAPH_SEARCH", "RESPLAN_SEARCH"):
        if brief.layout_strategy == "RESPLAN_SEARCH":
            from .resplan_reference import retrieve
            reference = retrieve(brief)
        generated_count, selected = propose_topologies(brief, reference)
        families = (FAMILIES[1], *(p["family"] for p in selected))
        reason = "Rank 240 ordered variable-band proposals; solve five distinct partitions and one vertical reference."
    if reference is not None:
        reason = "Rank feasible bands using proximity relations from retrieved ResPlan cases; solve five partitions and one vertical reference."
    return {
        **({"reference": reference} if reference is not None else {}),
        "policy": brief.layout_strategy,
        "families": list(families),
        "reason": reason,
        "generated_candidate_count": generated_count,
        "selected_graphs": selected,
        "problem_hash": hashlib.sha256(brief.model_dump_json().encode()).hexdigest(),
        "scope": "Bounded orthogonal spine search; not unrestricted topology search.",
        "max_solver_attempts": len(families),
    }
