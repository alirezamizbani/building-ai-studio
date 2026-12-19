"""Independent audit of serialized orthogonal BuildingPlan, not regulatory approval.

Only input JSON and geometry are trusted. No product modules are imported.
"""

import argparse
import hashlib
import json
from collections import Counter
from itertools import combinations
from math import isfinite
from pathlib import Path

from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

LENGTH_EPS = 0.001  # metres, not a code threshold
AREA_EPS = 1e-6  # square metres, separate from relative reporting


def number(value):
    if isinstance(value, bool):
        raise TypeError("boolean quantity")
    value = float(value)
    if not isfinite(value):
        raise ValueError("nonfinite quantity")
    return value


def polygon(boundary):
    points = [(number(p["x"]), number(p["y"])) for p in boundary["polygon"]["vertices"]]
    shape = Polygon(points)
    if not shape.is_valid or shape.is_empty or shape.area <= 0:
        raise ValueError("invalid polygon")
    return shape


def boundary(shape):
    return {"polygon": {"vertices": [{"x": x, "y": y} for x, y in list(shape.exterior.coords)[:-1]]}}


def requirements_from_brief(brief):
    """Adapt *original* input only; refuse unsupported geometry and duplicate roles."""
    site = brief["project"]["site"]
    if site["boundary_kind"] != "RECTANGLE":
        raise ValueError("nonrectangular site needs another input adapter")
    w, h = number(site["width_m"]), number(site["length_m"])
    if min(w, h) <= 0:
        raise ValueError("invalid site dimensions")
    rules = {s["role"]: s for s in brief["spaces"]}
    if not rules or len(rules) != len(brief["spaces"]):
        raise ValueError("empty or duplicate role requirements")
    return {
        "site_boundary": boundary(box(0, 0, w, h)),
        "site_id": site["site_id"],
        "space_rules": rules,
        "min_door_width_m": brief["door_clear_width_m"],
        "entry_clear_width_m": brief["entry_clear_width_m"],
        "entry_center": brief["entry_center"],
        "corridor_width_m": brief["corridor_clear_width_m"],
        "multifloor_required": brief["project"]["storey_count"] != 1,
        # MVP fixtures explicitly exclude windows/daylight, codes and furniture.
        # For other callers this defaults to UNKNOWN, never inferred absent.
        "windows_required": None,
    }


def rectangle(shape):
    return shape.symmetric_difference(box(*shape.bounds)).area <= AREA_EPS


def face_span(opening, face):
    # Actual line contact, not proximity or declared width; point contact is zero.
    return opening.intersection(face).length


def evaluate(plan, requirements):
    checks = []
    metrics = {}

    def add(name, status, detail=""):
        checks.append({"check": name, "status": status, "detail": detail})

    def gate(name, ok, detail=""):
        add(name, "PASS" if ok else "FAIL", detail)

    def finish():
        statuses = {c["status"] for c in checks}
        verdict = "FAIL" if "FAIL" in statuses else "UNKNOWN" if "UNKNOWN" in statuses else "PASS"
        return {"status": verdict, "checks": checks, "metrics": metrics,
                "scope": "UNOFFICIAL bounded geometry/program/access; not code or architectural approval"}

    try:
        site = polygon(requirements["site_boundary"])
        exterior = requirements["site_id"]
        rules = requirements["space_rules"]
        if not rules or not exterior:
            raise ValueError("incomplete independent brief")
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        add("requirements", "UNKNOWN", str(exc))
        return finish()
    if requirements.get("multifloor_required") is not False:
        add("multifloor_required", "UNKNOWN", "single-floor contract or unspecified requirement")
    else:
        add("multifloor_required", "NOT_APPLICABLE")
    if requirements.get("windows_required") is not False:
        add("windows_required", "UNKNOWN", "window contract absent or requirement unspecified")
    else:
        add("windows_required", "NOT_APPLICABLE")
    try:
        if plan["units"] != "m" or plan["coordinate_convention"] != "LOCAL_XY_Z_UP":
            raise ValueError("unsupported units/coordinate convention")
        floor = plan["floor"]
        footprint = polygon(floor["boundary"])
        reported_site = polygon(plan["site_boundary"])
        spaces = floor["spaces"]
        rooms = {s["element"]["element_id"]: polygon(s["boundary"]) for s in spaces}
        walls = [polygon(w) for w in floor["walls"]]
        if not rooms or exterior in rooms or len(rooms) != len(spaces):
            raise ValueError("empty or duplicate room IDs")
        if not all(rectangle(p) for p in rooms.values()):
            raise ValueError("unsupported nonorthogonal room in MVP contract")
        add("geometry", "PASS")
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        add("geometry", "FAIL", str(exc))
        return finish()

    outside = sum(p.difference(footprint).area for p in [*rooms.values(), *walls])
    metrics["outside_area_m2"] = outside + footprint.difference(site).area
    gate("containment", metrics["outside_area_m2"] <= AREA_EPS and
         reported_site.symmetric_difference(site).area <= AREA_EPS and
         plan.get("project", {}).get("site", {}).get("site_id") == exterior)
    overlap = sum(a.intersection(b).area for a, b in combinations(rooms.values(), 2))
    wall_union = unary_union(walls)
    wall_overlap = sum(p.intersection(wall_union).area for p in rooms.values())
    metrics.update(room_overlap_m2=overlap, room_wall_overlap_m2=wall_overlap)
    gate("overlap", overlap <= AREA_EPS and wall_overlap <= AREA_EPS)
    metrics["unlabelled_void_m2"] = footprint.difference(unary_union([*rooms.values(), *walls])).area
    # The current contract describes a completely partitioned rectangular floor.
    # A real courtyard/shaft would require an explicit semantic representation.
    gate("floor_partition", metrics["unlabelled_void_m2"] <= AREA_EPS)
    counts = Counter(s["role"] for s in spaces)
    gate("program", counts == Counter({role: 1 for role in rules}))
    area_bad, side_bad = [], []
    metrics["rooms"] = []
    for s in spaces:
        p = rooms[s["element"]["element_id"]]
        role = s["role"]
        x0, y0, x1, y1 = p.bounds
        short, long = sorted((x1 - x0, y1 - y0))
        metrics["rooms"].append({"role": role, "area_m2": p.area, "min_side_m": short,
                                 "aspect": long / short})
        rule = rules.get(role)
        if rule is None:
            continue
        minimum = number(rule["min_side_m"])
        if role == "circulation":
            minimum = max(minimum, number(requirements["corridor_width_m"]))
        if not number(rule["min_area_m2"]) - AREA_EPS <= p.area <= number(rule["max_area_m2"]) + AREA_EPS:
            area_bad.append(role)
        if short + LENGTH_EPS < minimum or long / short > number(rule["max_aspect"]) + 1e-9:
            side_bad.append(role)
    gate("area", not area_bad and counts == Counter({role: 1 for role in rules}), ", ".join(area_bad))
    gate("room_dimensions", not side_bad, ", ".join(side_bad))

    graph = {k: set() for k in [*rooms, exterior]}
    declared_bad, physical_bad, invalid = [], [], []
    openings, entrance_count = [], 0
    for i, access in enumerate(floor.get("accesses", [])):
        try:
            rel = access["relation"]
            a, b = rel["source_element_id"], rel["target_element_id"]
            opening = polygon(access["opening"])
            width = number(access["clear_width_m"])
            external = exterior in (a, b)
            if a == b or a not in graph or b not in graph or external != access["exterior"]:
                raise ValueError("invalid access endpoints/exterior flag")
            minimum = number(requirements["entry_clear_width_m"] if external else requirements["min_door_width_m"])
            if width + LENGTH_EPS < minimum:
                declared_bad.append(i)
            faces = [footprint.boundary if n == exterior else rooms[n].boundary for n in (a, b)]
            span = min(face_span(opening, face) for face in faces)
            unrelated = [p for n, p in rooms.items() if n not in (a, b)]
            if external:
                entrance_count += 1
                pt = requirements["entry_center"]
                center = Point(number(pt["x"]), number(pt["y"]))
                entry_ok = center.distance(opening.intersection(footprint.boundary)) <= LENGTH_EPS
            else:
                entry_ok = True
            # A portal cuts a wall strip in the MVP model. Check its rectangular
            # geometry, full wall coverage, both faces and no extra room intrusion.
            if (not rectangle(opening) or not entry_ok or span + LENGTH_EPS < max(minimum, width)
                or opening.difference(wall_union).area > AREA_EPS
                or opening.difference(footprint).area > AREA_EPS
                or any(opening.intersection(p).area > AREA_EPS for p in rooms.values())
                or any(face_span(opening, p.boundary) > LENGTH_EPS for p in unrelated)
                or any(opening.intersection(p).area > AREA_EPS for p in openings)):
                physical_bad.append(i)
                continue
            openings.append(opening)
            graph[a].add(b)
            graph[b].add(a)
        except (KeyError, TypeError, ValueError, OverflowError):
            invalid.append(i)
    seen, pending = set(), [exterior]
    while pending:
        node = pending.pop()
        if node not in seen:
            seen.add(node)
            pending.extend(graph[node] - seen)
    required = {s["element"]["element_id"] for s in spaces
                if rules.get(s["role"], {}).get("required_access", True)}
    gate("access_connectivity", not invalid and entrance_count == 1 and required <= seen,
         f"unreachable={sorted(required - seen)}; invalid={invalid}; entrances={entrance_count}")
    gate("declared_door_width", not declared_bad and not invalid and bool(openings), str(declared_bad))
    gate("physical_clear_width", not physical_bad and not invalid and bool(openings), str(physical_bad))
    metrics["reachable_required_rooms"] = len(required & seen)
    metrics["required_rooms"] = len(required)
    return finish()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("plan", type=Path)
    parser.add_argument("requirements", type=Path)
    args = parser.parse_args()
    p, r = args.plan.read_bytes(), args.requirements.read_bytes()
    result = evaluate(json.loads(p), json.loads(r))
    result.update(plan_sha256=hashlib.sha256(p).hexdigest(), requirements_sha256=hashlib.sha256(r).hexdigest())
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
