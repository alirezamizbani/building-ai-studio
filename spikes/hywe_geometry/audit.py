"""Independent whole-polygon checks; no imports from the reconstruction module."""

from itertools import combinations

from shapely.geometry import Polygon, box, shape
from shapely.ops import unary_union
from shapely.validation import explain_validity

TOL = 1e-9


def ring_area(ring):
    points = list(ring)
    return abs(sum(a[0] * b[1] - a[1] * b[0]
                   for a, b in zip(points, points[1:] + points[:1], strict=True))) / 2


def shoelace_area(geojson):
    polygons = [geojson["coordinates"]] if geojson["type"] == "Polygon" else geojson["coordinates"]
    return sum(ring_area(p[0]) - sum(ring_area(hole) for hole in p[1:]) for p in polygons)


def trace_audit(raw, case, key):
    site = box(0, 0, *map(float, case["site_m"]))
    hole = box(*map(float, case["courtyard_m"])) if case["courtyard_m"] else Polygon()
    rooms = []
    valid_shapes = []
    for room in raw["rooms"]:
        poly = Polygon([(x * 0.5, y * 0.5) for x, y in room[key]])
        record = {"id": room["id"], "valid": poly.is_valid, "validity": explain_validity(poly),
                  "shoelace_m2_not_accepted_if_invalid": ring_area(list(poly.exterior.coords)),
                  "outside_site_m2": poly.difference(site).area if poly.is_valid else None,
                  "inside_courtyard_m2": poly.intersection(hole).area if poly.is_valid else None}
        rooms.append(record)
        if poly.is_valid:
            valid_shapes.append((room["id"], room["baseGrid"][2], poly))
    overlaps = [{"ids": [a, b], "area_m2": p.intersection(q).area}
                for (a, za, p), (b, zb, q) in combinations(valid_shapes, 2)
                if za == zb and p.intersection(q).area > TOL]
    return {"rooms": rooms, "invalid_rooms": sum(not r["valid"] for r in rooms),
            "positive_overlaps_among_valid_rooms": overlaps}


def reference_cell(point, sequence):
    """Independent half-plane intersection, not the reconstruction's vertex stencil."""
    cx, cy = point[0] / 2, point[1] / 2
    vertices = [(-2.0, -2.0), (2.0, -2.0), (2.0, 2.0), (-2.0, 2.0)]
    offsets = ((1, 0), (0.5, 1), (-0.5, 1), (-1, 0), (-0.5, -1), (0.5, -1))
    if sequence.startswith("HR"):
        offsets = tuple((y, x) for x, y in offsets)
    for nx, ny in offsets:
        limit = (nx * nx + ny * ny) / 2
        output = []
        for start, end in zip(vertices, vertices[1:] + vertices[:1], strict=True):
            ds = nx * start[0] + ny * start[1] - limit
            de = nx * end[0] + ny * end[1] - limit
            if ds <= 0:
                output.append(start)
            if (ds <= 0) != (de <= 0):
                factor = ds / (ds - de)
                output.append((start[0] + factor * (end[0] - start[0]),
                               start[1] + factor * (end[1] - start[1])))
        vertices = output
    return Polygon([(x + cx, y + cy) for x, y in vertices])


def audit(collection, case, raw):
    site = box(0, 0, *map(float, case["site_m"]))
    hole = box(*map(float, case["courtyard_m"])) if case["courtyard_m"] else Polygon()
    allowed = site.difference(hole)
    errors, room_results, shapes = [], [], []
    source = {r["id"]: r for r in raw["rooms"]}
    nodes = {n["id"]: n for n in raw["requestedNodes"]}
    references = {}
    expected_targets = {}
    if {f["properties"]["id"] for f in collection["features"]} != set(source):
        errors.append("Room identity coverage mismatch")
    for rid, room in source.items():
        references[rid] = unary_union([reference_cell(p, room["sequence"]) for p in room["cellsGrid"]])
        total = sum(nodes[r["id"]]["weight"] for r in raw["rooms"] if r["baseGrid"][2] == room["baseGrid"][2])
        expected_targets[rid] = allowed.area * nodes[rid]["weight"] / total
    for feature in collection["features"]:
        props = feature["properties"]
        poly = shape(feature["geometry"])
        rid = props["id"]
        if not poly.is_valid or poly.is_empty:
            errors.append(f"{rid}: invalid/empty polygon")
            room_results.append({"id": rid, "valid": False, "within_5_percent_target": False})
            continue
        outside = poly.difference(site).area
        intrusion = poly.intersection(hole).area
        actual = shoelace_area(feature["geometry"])
        reference = references[rid]
        expected = reference.intersection(allowed)
        if poly.is_valid and poly.symmetric_difference(expected).area > TOL:
            errors.append(f"{rid}: geometry differs from independent owned-cell support")
        if props["owned_cells_grid"] != source[rid]["cellsGrid"]:
            errors.append(f"{rid}: source cell provenance mismatch")
        if abs(props["requested_share_target_m2"] - expected_targets[rid]) > TOL:
            errors.append(f"{rid}: allocation target mismatch")
        if not poly.is_valid or poly.is_empty:
            errors.append(f"{rid}: invalid/empty polygon")
        if poly.geom_type != "Polygon":
            errors.append(f"{rid}: disconnected room")
        if outside > TOL or intrusion > TOL:
            errors.append(f"{rid}: domain violation")
        if abs(actual - poly.area) > TOL or abs(actual - props["measured_area_m2"]) > TOL:
            errors.append(f"{rid}: measured area mismatch")
        if actual - props["unclipped_owned_support_m2"] > TOL:
            errors.append(f"{rid}: created area")
        if abs(actual - props["sum_individually_clipped_cell_area_m2"]) > TOL:
            errors.append(f"{rid}: cell overlap or area accounting mismatch")
        target = expected_targets[rid]
        deviation = (actual - target) / target if target else 0
        room_results.append({"id": rid, "valid": poly.is_valid, "components": len(poly.geoms) if hasattr(poly, "geoms") else 1,
                             "measured_area_m2": actual, "target_m2": target,
                             "target_relative_error": deviation, "within_5_percent_target": abs(deviation) <= 0.05,
                             "outside_site_m2": outside, "courtyard_intrusion_m2": intrusion})
        shapes.append((rid, props["level_index"], poly))
    actual_edges = []
    for (a, za, p), (b, zb, q) in combinations(shapes, 2):
        if za != zb:
            continue
        if p.intersection(q).area > TOL:
            errors.append(f"{a}/{b}: area overlap")
        if p.boundary.intersection(q.boundary).length > TOL:
            actual_edges.append(tuple(sorted((a, b))))
    expected = {tuple(sorted((a, b))) for a, b in combinations(source, 2)
                if source[a]["baseGrid"][2] == source[b]["baseGrid"][2]
                and references[a].boundary.intersection(references[b].boundary).length > TOL}
    if set(actual_edges) != expected:
        errors.append("Owned contact graph changed")
    levels = []
    for level in sorted({z for _, z, _ in shapes}):
        occupied = unary_union([p for _, z, p in shapes if z == level])
        levels.append({"level_index": level, "domain_m2": allowed.area,
                       "occupied_m2": occupied.area, "unassigned_m2": allowed.difference(occupied).area})
    return {"topology_and_accounting_pass": not errors, "errors": errors,
            "all_allocations_within_5_percent": all(r["within_5_percent_target"] for r in room_results),
            "rooms": room_results, "levels": levels,
            "verified_shared_boundary_contacts": actual_edges,
            "architectural_plan_accepted": False,
            "architectural_limitations": ["Allocation targets not solved", "No walls, doors, minimum widths or stairs verified"]}
