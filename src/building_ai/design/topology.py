"""Bounded graph proposals for the orthogonal spine compiler.

Variable band membership, order and sizes; not arbitrary graph embedding.
"""
from itertools import pairwise, permutations

PREFIX = "graph_h__"
ROOMS = frozenset({"living", "bedroom_a", "bedroom_b", "kitchen", "bathroom"})
MAX_GRAPH_ATTEMPTS = 5


def decode_family(family):
    if not family.startswith(PREFIX):
        return None
    order = tuple(family[len(PREFIX):].split("__"))
    if "band" in order:
        if order.count("band") != 1:
            raise ValueError("Invalid band separator")
        split = order.index("band")
        groups = order[:split], order[split + 1:]
    else:
        # Preserve reading old generated family IDs.
        groups = order[:2], order[2:]
    rooms = (*groups[0], *groups[1])
    if (not all(groups) or len(rooms) != 5 or set(rooms) != ROOMS
            or "living" not in groups[0]):
        raise ValueError("Invalid generated topology")
    return groups


def propose_topologies(brief, reference=None):
    """Rank 240 proposals; reserve five diverse partitions for actual solving."""
    width = brief.project.site.width_m - 2 * brief.exterior_wall_m
    height = (brief.project.site.length_m - brief.entry_center.y - 2 * brief.exterior_wall_m
              - brief.corridor_clear_width_m - 2 * brief.partition_m)
    records = []
    for order in permutations(sorted(ROOMS)):
        for split in range(1, 5):
            groups = order[:split], order[split:]
            if "living" not in groups[0]:
                continue
            lower, width_excess = [], 0
            for group in groups:
                available = width - (len(group) - 1) * brief.partition_m
                width_excess += max(0, sum(brief.rule(r).min_side_m for r in group) - available)
                lower.append(max(
                    max(brief.rule(role).min_side_m for role in group),
                    sum(brief.rule(role).min_area_m2 for role in group) / available
                    if available > 0 else brief.project.site.length_m,
                ))
            south = groups[0]
            position = south.index("living")
            before, after = south[:position], south[position + 1:]
            left_min = brief.exterior_wall_m + sum(
                brief.rule(r).min_side_m + brief.partition_m for r in before
            )
            right_max = brief.project.site.width_m - brief.exterior_wall_m - sum(
                brief.rule(r).min_side_m + brief.partition_m for r in after
            )
            entry_excess = max(0, left_min - (brief.entry_center.x - brief.entry_clear_width_m / 2))
            entry_excess += max(0, (brief.entry_center.x + brief.entry_clear_width_m / 2) - right_max)
            excess = max(0, sum(lower) - height)
            bedroom_split = int(any("bedroom_a" in g and "bedroom_b" not in g for g in groups))
            family = PREFIX + "__".join((*south, "band", *groups[1]))
            passage = [["circulation", role] for role in order]
            adjacency = [[a, b] for group in groups for a, b in pairwise(group)]
            records.append({
                "family": family, "bands": [list(g) for g in groups],
                "graph_edges": passage + adjacency,
                "passage_edges": passage, "adjacency_edges": adjacency,
                "lower_bound_excess_m": str(excess),
                "width_lower_bound_excess_m": str(width_excess),
                "entry_lower_bound_excess_m": str(entry_excess),
                "bedrooms_in_different_bands": bool(bedroom_split),
                "_rank": (excess + width_excess + entry_excess, bedroom_split, family),
            })
    if reference is not None:
        from .resplan_reference import proximity_score
        for record in records:
            score = proximity_score(record["adjacency_edges"], reference)
            record["reference_proximity_penalty"] = score
            original = record["_rank"]
            record["_rank"] = (original[0], score, *original[1:])
    records.sort(key=lambda r: r["_rank"])
    selected, seen = [], set()

    def reserve(record):
        partition = frozenset(record["bands"][0])
        if partition not in seen:
            seen.add(partition)
            selected.append({k: v for k, v in record.items() if k != "_rank"})

    # Preserve the two previously tested 2/3-band seeds, then explore more.
    for record in records if reference is None else ():
        if len(record["bands"][0]) == 2 and record["bands"][0][0] == "living":
            reserve(record)
            if len(selected) == 2:
                break
    for record in records:
        reserve(record)
        if len(selected) == MAX_GRAPH_ATTEMPTS:
            break
    return len(records), selected
