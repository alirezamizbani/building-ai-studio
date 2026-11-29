"""Generate bounded orthogonal spine topologies rather than fixed room orderings.

A proposal is a search hypothesis, not a feasible design. Independent geometry
and DXF acceptance remain mandatory. No model training or free-form search.
"""

from itertools import pairwise, permutations

ROLES = {"L": "living", "K": "kitchen", "A": "bedroom_a", "B": "bedroom_b", "T": "bathroom"}


def decode_family(family):
    parts = family.split("-")
    if len(parts) != 5 or parts[0] != "search" or parts[1] not in {"h", "v"}:
        raise ValueError("Unknown generated family")
    _, axis, first, second, access = parts
    if (
        sorted(first + second) != sorted(ROLES)
        or len(first) not in (2, 3)
        or len(second) not in (2, 3)
        or (axis == "h" and not first.startswith("L"))
        or access not in {"c", "d"}
        or (access == "d" and not any(pair in first or pair in second for pair in ("LK", "KL")))
    ):
        raise ValueError("Invalid generated topology")
    return axis == "v", tuple(tuple(ROLES[k] for k in band) for band in (first, second)), access == "d"


def _features(family):
    _, axis, first, second, access = family.split("-")
    result = {("axis", axis), ("access", access)}
    for index, band in enumerate((first, second)):
        for role in band:
            result.add(("band", str(index), role))
        for a, b in pairwise(band):
            result.add(("neighbor", *sorted((a, b))))
    return result


def generated_families(limit=6):
    # Enumerate all bounded band partitions and orders; eliminate interchangeable
    # bedroom permutations at proposal time (their dimensions remain explicit).
    if not 1 <= limit <= 6:
        raise ValueError("Search budget exceeds supported bound")
    pool = []
    for axis in ("h", "v"):
        for order in permutations(ROLES):
            if order.index("A") > order.index("B") or (axis == "h" and order[0] != "L"):
                continue
            for cut in (2, 3):
                first, second = "".join(order[:cut]), "".join(order[cut:])
                pool.append(f"search-{axis}-{first}-{second}-c")
                if any(pair in first or pair in second for pair in ("LK", "KL")):
                    pool.append(f"search-{axis}-{first}-{second}-d")
    # Public/private separation is one seed, not a geometry template. Select
    # subsequent hypotheses by maximum minimum structural feature difference.
    chosen = ["search-h-LK-ABT-c"]
    features = {item: _features(item) for item in pool}
    while len(chosen) < limit:
        remaining = [item for item in pool if item not in chosen]
        if not any(item.endswith("-d") for item in chosen):
            remaining = [item for item in remaining if item.endswith("-d")]
        if not any(item.startswith("search-v-") for item in chosen) and len(chosen) > 1:
            remaining = [item for item in remaining if item.startswith("search-v-")]
        chosen.append(max(remaining, key=lambda item: (
            min(len(features[item] ^ features[other]) for other in chosen), item
        )))
    return chosen, len(pool)


def access_edges(model):
    roles = {s.element.element_id: s.role for s in model.floor.spaces}
    roles[model.project.site.site_id] = "outside"
    return sorted([
        sorted((roles[a.relation.source_element_id], roles[a.relation.target_element_id]))
        for a in model.floor.accesses
    ])
