"""Bounded combinatorial topology proposals for the existing spine compiler.

No arbitrary graph embedding, general room program or learned model is claimed.
"""
from itertools import pairwise, permutations

PREFIX = "graph_h__"
ROOMS = frozenset({"living", "bedroom_a", "bedroom_b", "kitchen", "bathroom"})


def decode_family(family):
    if not family.startswith(PREFIX):
        return None
    order = tuple(family[len(PREFIX):].split("__"))
    if len(order) != 5 or set(order) != ROOMS or order[0] != "living":
        raise ValueError("Invalid generated topology")
    return order[:2], order[2:]


def propose_topologies(brief):
    """Enumerate 24 ordered proposals; rank without pretending to solve geometry."""
    width = brief.project.site.width_m - 2 * brief.exterior_wall_m
    height = (brief.project.site.length_m - 2 * brief.exterior_wall_m
              - brief.corridor_clear_width_m - 2 * brief.partition_m)
    records = []
    for remaining in permutations(sorted(ROOMS - {"living"})):
        order = ("living", *remaining)
        groups = (order[:2], order[2:])
        lower = []
        for group in groups:
            available = width - (len(group) - 1) * brief.partition_m
            lower.append(max(
                max(brief.rule(role).min_side_m for role in group),
                sum(brief.rule(role).min_area_m2 for role in group) / available
                if available > 0 else brief.project.site.length_m,
            ))
        excess = max(0, sum(lower) - height)
        bedroom_split = int(any("bedroom_a" in g and "bedroom_b" not in g for g in groups))
        family = PREFIX + "__".join(order)
        edges = [["circulation", role] for role in order]
        edges += [[a, b] for group in groups for a, b in pairwise(group)]
        records.append({
            "family": family, "bands": [list(g) for g in groups],
            "graph_edges": edges, "lower_bound_excess_m": str(excess),
            "bedrooms_in_different_bands": bool(bedroom_split),
            "_rank": (excess, bedroom_split, family),
        })
    records.sort(key=lambda r: r["_rank"])
    selected, seen = [], set()
    for record in records:
        partition = frozenset(record["bands"][0])
        if partition in seen:
            continue
        seen.add(partition)
        selected.append({k: v for k, v in record.items() if k != "_rank"})
        if len(selected) == 2:
            break
    return len(records), selected
