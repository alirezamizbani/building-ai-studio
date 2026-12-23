"""Independent containment and collision checks for nominal furniture footprints."""
from itertools import combinations


def verify_furniture(plan, furniture):
    for item in furniture:
        region = plan["rooms"][item["room_id"]][1]
        shape = item["geometry"]
        if not shape.is_valid or shape.is_empty or not region.covers(shape):
            raise ValueError("Furniture outside clear room")
        for line, kind, _, owner, target in plan["openings"]:
            if (kind != "window" and item["room_id"] in {owner, target}
                    and shape.intersects(line.buffer(min(1., line.length), cap_style="square"))):
                raise ValueError("Nominal furniture blocks door approach")
    for a, b in combinations(furniture, 2):
        if a["geometry"].intersection(b["geometry"]).area > 1e-7:
            raise ValueError("Furniture overlaps")
    return {"status": "PASS", "placed_count": len(furniture),
            "scope": "footprint containment, non-overlap and nominal door approach only"}
