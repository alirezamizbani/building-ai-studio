"""Unofficial independent audit of serialized single-floor BuildingPlan.
Requires Shapely; does not import the product or its verifiers.
External requirements must be supplied separately; missing evidence is UNKNOWN.
"""
import argparse
import hashlib
import json
from math import isfinite
from pathlib import Path

from shapely.geometry import Polygon


def polygon(boundary):
    points = [(float(p["x"]), float(p["y"])) for p in boundary["polygon"]["vertices"]]
    if not all(isfinite(v) for p in points for v in p):
        raise ValueError("nonfinite coordinate")
    shape = Polygon(points)
    if not shape.is_valid or shape.is_empty or shape.area <= 0:
        raise ValueError("invalid polygon")
    return shape


def evaluate(plan, requirements):
    checks = []
    def add(name, status, detail=""):
        checks.append({"check": name, "status": status, "detail": detail})
    try:
        if plan.get("units") != "m":
            raise ValueError("unsupported units")
        site = polygon(requirements["site_boundary"])
        floor = plan["floor"]
        spaces = floor["spaces"]
        rooms = {s["element"]["element_id"]: polygon(s["boundary"]) for s in spaces}
        if not rooms or len(rooms) != len(spaces):
            raise ValueError("empty or duplicate rooms")
        add("geometry", "PASS")
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        add("geometry", "UNKNOWN", str(exc))
        return {"status": "UNKNOWN", "checks": checks}
    eps = 1e-6  # m²; audit hypothesis, not a regulatory threshold
    add("containment", "PASS" if all(p.difference(site).area <= eps for p in rooms.values()) else "FAIL")
    shapes = list(rooms.values())
    add("overlap", "PASS" if all(a.intersection(b).area <= eps for i,a in enumerate(shapes) for b in shapes[i+1:]) else "FAIL")
    targets = requirements.get("min_area_by_role")
    if targets is None:
        add("area", "UNKNOWN", "external area requirements missing")
    else:
        by_role = {s["role"]: rooms[s["element"]["element_id"]].area for s in spaces}
        add("area", "PASS" if all(k in by_role and by_role[k]+eps >= float(v) for k,v in targets.items()) else "FAIL")
    exterior = plan.get("project", {}).get("site", {}).get("site_id")
    graph = {k:set() for k in rooms}
    if exterior and exterior not in graph:
        graph[exterior] = set()
    else:
        exterior = None
    widths = []
    bad = False
    for access in floor.get("accesses", []):
        try:
            rel = access["relation"]
            a,b = rel["source_element_id"],rel["target_element_id"]
            opening = polygon(access["opening"])
            width = float(access["clear_width_m"])
            if a == b or a not in graph or b not in graph or not isfinite(width) or width <= 0:
                raise ValueError("invalid access")
            # Verify physical contact with each room, not just declared graph edges.
            for node in (a,b):
                if node in rooms and opening.distance(rooms[node]) > 0.001:
                    raise ValueError("opening detached from room")
            graph[a].add(b)
            graph[b].add(a)
            widths.append(width)
        except (KeyError, TypeError, ValueError, OverflowError):
            bad = True
    seen = set()
    pending = [exterior] if exterior else []
    while pending:
        node = pending.pop()
        if node not in seen:
            seen.add(node)
            pending.extend(graph[node]-seen)
    add("access_connectivity", "FAIL" if bad or (exterior and not set(rooms)<=seen) else ("PASS" if exterior else "UNKNOWN"))
    minimum = requirements.get("min_door_width_m")
    # Declared width is not an independent geometric clear-width measurement.
    add("declared_door_width", "UNKNOWN" if minimum is None else ("PASS" if widths and min(widths)>=float(minimum) and not bad else "FAIL"))
    add("physical_clear_width", "UNKNOWN", "requires independent opening cross-section measurement")
    for key in ("windows_required", "multifloor_required"):
        value = requirements.get(key)
        add(key, "UNKNOWN" if value is not False else "NOT_APPLICABLE", "contract gap or requirement unspecified" if value is not False else "")
    status = "FAIL" if any(c["status"]=="FAIL" for c in checks) else "UNKNOWN" if any(c["status"]=="UNKNOWN" for c in checks) else "PASS"
    return {"status":status,"checks":checks,"scope":"UNOFFICIAL bounded audit; not professional approval"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("plan", type=Path)
    parser.add_argument("requirements", type=Path)
    args = parser.parse_args()
    p, r = args.plan.read_bytes(), args.requirements.read_bytes()
    result = evaluate(json.loads(p), json.loads(r))
    result.update(plan_sha256=hashlib.sha256(p).hexdigest(), requirements_sha256=hashlib.sha256(r).hexdigest())
    print(json.dumps(result, indent=2))
    return 0 if result["status"]=="PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
