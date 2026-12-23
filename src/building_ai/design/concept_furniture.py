"""Nominal, editable furniture fit probes; not a furnishing/clearance certificate."""
from math import ceil, floor

FURNITURE_PROFILE = {
    "bedroom": (("Bed", 1.6, 2.0), ("Wardrobe", .6, 1.6)),
    "living": (("Sofa", .9, 2.2), ("Table", .8, 1.2)),
    "kitchen": (("Counter", .6, 2.4),),
    "bathroom": (("Shower", .9, .9), ("WC", .55, .7), ("Basin", .5, .6)),
}


def furnish_concept(plan):
    from shapely.geometry import box
    from shapely.ops import unary_union
    from shapely.prepared import prep

    placed, missing = [], []
    for room_id, (role, region) in plan["rooms"].items():
        if role not in FURNITURE_PROFILE:
            continue
        x0, y0, x1, y1 = region.bounds
        usable = prep(region.buffer(-.04))
        doors = unary_union([line.buffer(min(1., line.length), cap_style="square")
                             for line, kind, _, owner, target in plan["openings"]
                             if kind != "window" and room_id in {owner, target}])
        occupied = []
        for kind, width, length in FURNITURE_PROFILE[role]:
            candidates = []
            # Grid search is bounded by the same 30 m site frame. Prefer
            # wall-adjacent devices, leave the central floor unobstructed.
            for w, h in sorted({(width, length), (length, width)}):
                for ix in range(ceil((x0+.05)/.2), floor((x1-w-.05)/.2)+1):
                    for iy in range(ceil((y0+.05)/.2), floor((y1-h-.05)/.2)+1):
                        x, y = ix*.2, iy*.2
                        distance = min(x-x0, y-y0, x1-x-w, y1-y-h)
                        candidates.append((distance, x, y, w, h))
            found = None
            for _, x, y, w, h in sorted(candidates):
                item = box(x, y, x+w, y+h)
                if (usable.covers(item) and not doors.intersects(item)
                        and all(not item.intersects(other.buffer(.15)) for other in occupied)):
                    found = item
                    break
            if found is None:
                missing.append({"room_id": room_id, "type": role, "item": kind})
            else:
                occupied.append(found)
                placed.append({"room_id": room_id, "kind": kind, "geometry": found})
    return placed, missing
