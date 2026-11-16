"""Strict area-monotone repair attempt of the actual SVG nonzero filled footprint."""

from itertools import combinations

from shapely import normalize
from shapely.geometry import LineString, mapping
from shapely.ops import polygonize, unary_union

from spikes.hywe_geometry.geometry import domain

EPS = 1e-9


def winding_number(ring, point):
    x, y = point.x, point.y
    winding = 0
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1], strict=True):
        cross = (bx - ax) * (y - ay) - (by - ay) * (x - ax)
        if ay <= y < by and cross > 0:
            winding += 1
        if by <= y < ay and cross < 0:
            winding -= 1
    return winding


def svg_fill(room):
    """Planarize crossing segments and retain exactly SVG's default nonzero faces."""
    ring = [(x / 2, y / 2) for x, y in room["webPerimeterGrid"]]
    if ring[0] != ring[-1]:
        ring.append(ring[0])
    faces = polygonize(unary_union(LineString(ring)))
    return normalize(unary_union([f for f in faces if winding_number(ring, f.representative_point())]))


def only_polygons(geometry):
    if geometry.geom_type == "GeometryCollection":
        return unary_union([g for g in geometry.geoms if g.geom_type in ("Polygon", "MultiPolygon")])
    return geometry


def strict_native_repair(raw, case):
    allowed, _ = domain(case)
    source = {r["id"]: svg_fill(r) for r in raw["rooms"]}
    nodes = {n["id"]: n for n in raw["requestedNodes"]}
    candidates, features, used = {}, [], {}
    core_edges = set()
    for group in raw["adjacency"]:
        for i, row in enumerate(group["matrix"]):
            for j, adjacent in enumerate(row):
                if adjacent:
                    core_edges.add(tuple(sorted((group["ids"][i], group["ids"][j]))))
    # Fixed ID priority only removes contested area from later rooms. No fill, buffer or hull.
    for room in sorted(raw["rooms"], key=lambda r: r["id"]):
        rid, level = room["id"], room["baseGrid"][2]
        clipped = source[rid].intersection(allowed)
        previous = unary_union(used.get(level, []))
        repaired = normalize(only_polygons(clipped.difference(previous)))
        used.setdefault(level, []).append(repaired)
        candidates[rid] = repaired
        level_weight = sum(nodes[r["id"]]["weight"] for r in raw["rooms"] if r["baseGrid"][2] == level)
        target = allowed.area * nodes[rid]["weight"] / level_weight
        features.append({"type": "Feature", "geometry": mapping(repaired), "properties": {
            "id": rid, "level_index": level, "z_m": raw["elevations"][level],
            "source_svg_fill_geometry": mapping(source[rid]),
            "normalized_target_m2": target, "target_relative_error": (repaired.area-target)/target,
            "source_svg_fill_m2": source[rid].area, "after_domain_clip_m2": clipped.area,
            "measured_area_m2": repaired.area, "removed_by_domain_m2": source[rid].area - clipped.area,
            "removed_overlap_m2": clipped.area - repaired.area,
        }})
    edges = set()
    for a, b in combinations(raw["rooms"], 2):
        if a["baseGrid"][2] != b["baseGrid"][2]:
            continue
        p, q = candidates[a["id"]], candidates[b["id"]]
        if not p.is_empty and not q.is_empty and p.boundary.intersection(q.boundary).length > EPS:
            edges.add(tuple(sorted((a["id"], b["id"]))))
    lost, added = sorted(core_edges - edges), sorted(edges - core_edges)
    impossible = []
    for a, b in sorted(core_edges):
        intersection = source[a].intersection(source[b]).intersection(allowed)
        if intersection.area <= EPS and intersection.length <= EPS:
            impossible.append({"ids": [a, b], "intersection_type": intersection.geom_type,
                               "intersection_geometry": mapping(intersection),
                               "shared_length_m": intersection.length, "shared_area_m2": intersection.area,
                               "proof": "Any area-monotone polygon subsets within the domain intersect in at most this set; no positive-length room interface can result"})
    valid = all(not p.is_empty and p.is_valid and p.geom_type == "Polygon" for p in candidates.values())
    return {"type": "FeatureCollection", "mission": "SPIKE-HYWE-02", "units": "metres",
            "scenario": case["name"], "construction": "Exact SVG nonzero fill; domain intersection; stable ID priority removes overlaps only",
            "candidate_gate": "REJECTED" if lost or added or not valid else "GEOMETRY_CHECKS_PASS",
            "native_plan_accepted": False, "features": features,
            "core_contacts": sorted(core_edges), "after_contacts": sorted(edges),
            "lost_contacts": lost, "added_contacts": added,
            "monotone_repair_impossibility_witnesses": impossible}
