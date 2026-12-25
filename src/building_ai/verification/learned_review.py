"""Independent, explainable screening of checked learned concept candidates.

User-provided minimums are hard constraints. Window and circulation evidence
are proxies, not code, daylight, furniture or professional certification.
"""
from collections import defaultdict, deque
from hashlib import sha256


def review_learned(plan, parcel, brief):
    rooms = plan["rooms"]
    clear = sum(region.area for _, region in rooms.values())
    minima = {"kitchen": brief.min_kitchen_m2, "bedroom": brief.min_bedroom_m2}
    for role, region in rooms.values():
        minimum = minima.get(role)
        if minimum is not None and region.area + 1e-7 < minimum:
            raise ValueError(f"{role}: clear area {region.area:.2f} m2 below requested {minimum:.2f} m2")
    window_owners = {owner for _, kind, _, owner, _ in plan["openings"] if kind == "window"}
    missing_window = [str(n) for n, (role, _) in rooms.items()
                      if role in {"bedroom", "living", "kitchen"} and n not in window_owners]
    access = defaultdict(set)
    for _, kind, _, owner, target in plan["openings"]:
        if kind == "door":
            access[owner].add(target)
            access[target].add(owner)
    entry_room = plan["front"][0]
    # Identify rooms not accessible without crossing a bedroom. A balcony
    # directly attached to a bedroom is not automatically a privacy defect.
    reached = {entry_room}
    queue = deque(reached)
    while queue:
        node = queue.popleft()
        if rooms[node][0] == "bedroom":
            continue
        for neighbor in access[node] - reached:
            reached.add(neighbor)
            queue.append(neighbor)
    private_transit = [str(n) for n, (role, _) in rooms.items()
                       if n not in reached and role not in {"balcony"}]
    deviation = abs(clear - brief.target_clear_m2) if brief.target_clear_m2 is not None else None
    return {
        "clear_area_m2": clear,
        "footprint_fraction_of_parcel": plan["footprint"].area / parcel.area,
        "target_clear_m2": brief.target_clear_m2,
        "target_absolute_error_m2": deviation,
        "rooms_without_direct_exterior_window": missing_window,
        "rooms_requiring_bedroom_transit": private_transit,
        "required_minimum_areas": "PASS",
        "scope": "measured user area constraints and window/access proxies only",
        "architectural_quality": "UNVERIFIED",
    }


def selection_key(report):
    """Lexicographic, not a purported architectural quality score."""
    review = report["concept_review"]
    return (len(review["rooms_requiring_bedroom_transit"]),
            len(review["rooms_without_direct_exterior_window"]),
            review["target_absolute_error_m2"] or 0,
            report["placement"]["entry_shift_m"],
            report["requested_seed"])


def candidate_identity(plan):
    """Detect exact duplicate room geometry/openings in the actual site frame.

    This is a geometric duplicate check, not a claim of topological diversity.
    """
    from shapely import normalize, set_precision

    def shape_key(g):
        return normalize(set_precision(g, 0.0001)).wkb_hex

    spaces = sorted((role, shape_key(region)) for role, region in plan["rooms"].values())
    openings = sorted((kind, shape_key(line)) for line, kind, *_ in plan["openings"])
    return sha256(repr((spaces, openings)).encode()).hexdigest()
