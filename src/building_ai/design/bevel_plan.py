"""Finite two-bedroom concept layouts for convex lots with two north bevels.

This study uses the parcel as the outer wall line. No setbacks are inferred.
All construction happens in metric XY relative to the southwest vertex.
"""

from decimal import Decimal
from math import isfinite


def profile(witness):
    raw = witness.get("parcel_vertices_raw", [])
    if (
        witness.get("status") != "PASS"
        or witness.get("scope") != "INTERIOR_RECTANGLE_ONLY"
        or len(raw) != 6
    ):
        return None
    from shapely.geometry import Polygon

    scale = Decimal(witness["scale_to_m"])
    pts = [tuple(map(Decimal, p)) for p in raw]
    sw, se = sorted(sorted(pts, key=lambda p: p[1])[:2])
    if se[0] <= sw[0]:
        return None
    i = pts.index(sw)
    step = 1 if pts[(i + 1) % 6] == se else -1
    ring = [
        [float((a - b) * scale) for a, b in zip(pts[(i + j * step) % 6], sw)]
        for j in range(6)
    ]
    (w, dy), (ex, ey), (ne, h), (nw, top), (wx, wy) = ring[1:]
    if not (
        9 <= w <= 30
        and 8 <= h <= 24
        and 0.75 <= w / h <= 2.2
        and max(abs(dy), abs(ex - w), abs(top - h), abs(wx)) <= 0.05
        and 0.08 * w <= nw < ne <= 0.92 * w
        and ne - nw >= 2.6
        and 0.58 * h <= min(ey, wy) <= max(ey, wy) <= h - 0.4
    ):
        return None
    land = Polygon(ring)
    if not land.is_valid or land.convex_hull.area - land.area > 1e-7:
        return None
    return {
        "origin_raw": list(map(str, sw)),
        "scale_to_m": str(scale),
        "ring": ring,
        "width_m": w,
        "length_m": h,
        "entry_m": round(w / 2, 1),
    }


def _corners(poly):
    return [list(p) for p in list(poly.exterior.coords)[:-1]]


def generate(site, entry, *, targets_m2=None, kitchen_side=None, all_candidates=False):
    """Rank finite candidates; only the independent checker may publish them."""
    from shapely.geometry import Polygon, box

    w, h = site["width_m"], site["length_m"]
    if not isfinite(entry) or not 0.8 <= entry <= w - 0.8:
        raise ValueError("Entry outside south edge")
    inner = Polygon(site["ring"]).buffer(-0.2, join_style="mitre")
    # Two short hall ends connect the flanking rooms. They extend down
    # on either side of the hall, avoiding a full-width circulation strip.
    mid = w / 2
    b = min(1.25, max(0.95, w * 0.06))
    left, right = mid - b - 1.6, mid + b + 1.6
    hall_depth = 1.3
    x0, x1 = -1, w + 1
    options = []
    targets_m2 = targets_m2 or {}
    sides = (kitchen_side,) if kitchen_side is not None else ("west", "east")
    for side in sides:
        ranked = []
        for frac in (0.44, 0.47, 0.50, 0.53, 0.56):
            y = round(h * frac, 2)
            north = y + hall_depth + 0.2
            if north > min(site["ring"][2][1], site["ring"][5][1]) - 0.35:
                continue
            for offset in (0, 0.35, 0.7, 1.05):
                x = mid + (-offset if side == "west" else offset)
                if (side == "west" and entry - 0.5 < x + 0.1) or (
                    side == "east" and entry + 0.5 > x - 0.1
                ):
                    continue
                west = box(x0, -1, x - 0.05, y)
                east = box(x + 0.05, -1, x1, y)
                windows = {
                    "living": east if side == "west" else west,
                    "kitchen": west if side == "west" else east,
                    "circulation": box(left, y + 0.1, right, north - 0.1),
                    "bathroom": box(mid - b, north, mid + b, h + 1),
                    "bedroom_a": box(x0, y + 0.1, mid - b - 0.1, h + 1).difference(
                        box(left - 0.1, y, mid, north)
                    ),
                    "bedroom_b": box(mid + b + 0.1, y + 0.1, x1, h + 1).difference(
                        box(mid, y, right + 0.1, north)
                    ),
                }
                rooms = {k: inner.intersection(rect) for k, rect in windows.items()}
                targets = {
                    "living": 0.31,
                    "kitchen": 0.19,
                    "bedroom_a": 0.20,
                    "bedroom_b": 0.20,
                    "bathroom": 0.05,
                    "circulation": 0.05,
                }
                if any(
                    r.is_empty
                    or r.geom_type != "Polygon"
                    or r.area
                    < (3 if k == "bathroom" else 6 if k == "circulation" else 8)
                    for k, r in rooms.items()
                ):
                    continue
                score = sum(
                    abs(r.area / inner.area - targets[k]) for k, r in rooms.items()
                )
                score += 8 * sum(
                    abs(rooms[role].area - target) / inner.area
                    for role, target in targets_m2.items()
                )
                # Opening polygons span the entire separating wall.
                doors = {}
                for name, cx, sy in [
                    ("bedroom_a", left + 0.75, north - 0.1),
                    ("bedroom_b", right - 0.75, north - 0.1),
                    ("bathroom", mid, north - 0.1),
                    ("kitchen", x + (-0.8 if side == "west" else 0.8), y),
                    ("living", x + (0.8 if side == "west" else -0.8), y),
                ]:
                    doors[name] = _corners(box(cx - 0.5, sy, cx + 0.5, sy + 0.1))
                slope = site["ring"][1][1] / w
                thickness = 0.2 * (1 + slope**2) ** 0.5
                a, z = entry - 0.5, entry + 0.5
                doors["entry"] = [
                    [a, a * slope],
                    [z, z * slope],
                    [z, z * slope + thickness],
                    [a, a * slope + thickness],
                ]
                ranked.append((
                    score,
                    {
                        "kitchen_side": side,
                        "doors": doors,
                        "rooms": {k: _corners(r) for k, r in rooms.items()},
                    },
                ))
        ranked.sort(key=lambda item: item[0])
        options.extend(option for _, option in (ranked if all_candidates else ranked[:1]))
    return options
