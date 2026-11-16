"""Derived planar reconstruction of real HYWE ownership; no allocation or gap filling."""

from itertools import combinations

from shapely import normalize
from shapely.geometry import Polygon, box, mapping
from shapely.ops import unary_union

SCALE = 0.5
EPS = 1e-9
VR_NEIGHBOURS = ((2, 0), (1, 2), (-1, 2), (-2, 0), (-1, -2), (1, -2))
# Euclidean Voronoi cell of lattice basis (2,0),(1,2), area 4 logical units.
VR_VERTICES = ((-1, -0.75), (0, -1.25), (1, -0.75), (1, 0.75), (0, 1.25), (-1, 0.75))


def cell_polygon(x, y, sequence):
    if sequence.startswith("VR"):
        vertices = VR_VERTICES
    elif sequence.startswith("HR"):
        vertices = tuple((b, a) for a, b in VR_VERTICES)
    else:
        raise ValueError(f"Unsupported sequence {sequence}")
    return Polygon([((x + dx) * SCALE, (y + dy) * SCALE) for dx, dy in vertices])


def domain(case):
    site = box(0, 0, *map(float, case["site_m"]))
    hole = box(*map(float, case["courtyard_m"])) if case["courtyard_m"] else Polygon()
    return site.difference(hole), hole


def owned_graph(rooms):
    edges = set()
    owners = {}
    for room in rooms:
        for x, y, z in room["cellsGrid"]:
            if (x, y, z) in owners:
                raise ValueError("Duplicate owned cell")
            owners[x, y, z] = room["id"]
    for room in rooms:
        offsets = VR_NEIGHBOURS
        if room["sequence"].startswith("HR"):
            offsets = tuple((y, x) for x, y in offsets)
        for x, y, z in room["cellsGrid"]:
            for dx, dy in offsets:
                other = owners.get((x + dx, y + dy, z))
                if other and other != room["id"]:
                    edges.add(tuple(sorted((room["id"], other))))
    return sorted(edges)


def polygon_graph(shapes, rooms):
    return sorted((a["id"], b["id"]) for a, b in combinations(rooms, 2)
                  if a["baseGrid"][2] == b["baseGrid"][2]
                  and shapes[a["id"]].boundary.intersection(shapes[b["id"]].boundary).length > EPS)


def reconstruct(raw, case):
    """Never assign Base anchors or unoccupied cells. Only intersect owned cell support."""
    allowed, _ = domain(case)
    features, shapes = [], {}
    nodes = {n["id"]: n for n in raw["requestedNodes"]}
    totals = {}
    for room in raw["rooms"]:
        level = room["baseGrid"][2]
        totals[level] = totals.get(level, 0) + nodes[room["id"]]["weight"]
    for room in raw["rooms"]:
        cells = [cell_polygon(x, y, room["sequence"]) for x, y, _ in room["cellsGrid"]]
        if not cells:
            raise ValueError("Empty room cannot be repaired")
        support = unary_union(cells)
        intersection = support.intersection(allowed)
        discarded = []
        if intersection.geom_type == "GeometryCollection":
            discarded = [mapping(g) for g in intersection.geoms if g.geom_type not in ("Polygon", "MultiPolygon")]
            if any(g.area != 0 for g in intersection.geoms if g.geom_type not in ("Polygon", "MultiPolygon")):
                raise ValueError("Unexpected positive nonpolygonal area")
            intersection = unary_union([g for g in intersection.geoms if g.geom_type in ("Polygon", "MultiPolygon")])
        clipped = normalize(intersection)
        if not clipped.is_valid or clipped.is_empty or clipped.geom_type not in ("Polygon", "MultiPolygon"):
            raise ValueError("Cell support did not produce a valid positive polygon")
        level = room["baseGrid"][2]
        target = allowed.area * nodes[room["id"]]["weight"] / totals[level]
        shapes[room["id"]] = clipped
        features.append({"type": "Feature", "geometry": mapping(clipped), "properties": {
            "id": room["id"], "label": nodes[room["id"]]["label"], "level_index": level,
            "z_m": raw["elevations"][level], "owned_cells_grid": room["cellsGrid"],
            "sequence": room["sequence"], "reported_size": room["reportedCellCount"],
            "requested_weight": nodes[room["id"]]["weight"],
            "requested_share_target_m2": target, "measured_area_m2": clipped.area,
            "unclipped_owned_support_m2": support.area,
            "removed_by_boundary_m2": support.area - clipped.area,
            "sum_individually_clipped_cell_area_m2": sum(c.intersection(allowed).area for c in cells),
            "base_is_anchor_only": True,
            "discarded_zero_area_boundary_parts": discarded,
        }})
    before = owned_graph(raw["rooms"])
    after = polygon_graph(shapes, raw["rooms"])
    missing, added = sorted(set(before) - set(after)), sorted(set(after) - set(before))
    connected = all(s.geom_type == "Polygon" for s in shapes.values())
    return {"type": "FeatureCollection", "mission": "SPIKE-HYWE-02", "units": "metres",
            "upstream": raw["upstream"], "scenario": case["name"],
            "construction": "Euclidean Voronoi support of owned Hxls only, intersected with site minus courtyard",
            "coordinate_policy": "0.5 m per logical XY unit; explicit experimental metric, not Web outline",
            "candidate_gate": "MODEL_CHECKS_PASS" if connected and not missing and not added else "REJECTED",
            "owned_graph_before": before, "polygon_graph_after": after,
            "lost_owned_contacts": missing, "added_owned_contacts": added,
            "native_repair_accepted": False,
            "use": "Diagnostic alternative cell metric only; not a repair of the original Web footprint",
            "features": features}
