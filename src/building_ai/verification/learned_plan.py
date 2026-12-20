"""Independent vector interpretation and geometry gates for the local learned concept.

The upstream output is a proposal, never a BuildingPlan or a verified code-compliant plan.
Raw room polygons are wall centre-line regions; clear areas are recomputed here.
"""
from collections import Counter, defaultdict, deque
from math import isfinite

TOL = 0.002  # metres, for matching intended coincident CAD host lines only
ROOM_TYPES = {"living", "bedroom", "kitchen", "bathroom", "corridor", "circulation",
              "balcony", "storage", "dining", "study", "entrance"}


def _line(raw, scale, kind):
    from shapely.geometry import LineString

    if not isinstance(raw, list) or len(raw) != 2 or any(len(p) != 2 for p in raw):
        raise ValueError(f"{kind}: invalid line")
    coords = [(float(x)*scale, -float(y)*scale) for x, y in raw]
    if not all(isfinite(v) and abs(v) < 1000 for p in coords for v in p):
        raise ValueError("Nonfinite or excessive coordinates")
    line = LineString(coords)
    if line.length < 0.03:
        raise ValueError(f"{kind}: degenerate segment")
    return line


def _polygon(raw, scale):
    from shapely.geometry import Polygon

    if not isinstance(raw, list) or not 3 <= len(raw) <= 128:
        raise ValueError("Invalid room ring")
    points = [(float(x)*scale, -float(y)*scale) for x, y in raw]
    if not all(isfinite(v) and abs(v) < 1000 for p in points for v in p):
        raise ValueError("Nonfinite or excessive coordinates")
    p = Polygon(points)
    if not p.is_valid or p.area < 0.1:
        raise ValueError("Invalid room geometry")
    return p


def check_learned_vector(raw, *, bedrooms=2, bathrooms=1, balconies=None):
    """Return checked SI geometry, not upstream booleans or reported areas."""
    from itertools import combinations

    from shapely.ops import unary_union

    if not isinstance(raw, dict) or raw.get("schema_version") != "1.0" or raw.get("coordinate_system") != "raw_canvas_px":
        raise ValueError("Unsupported learned vector schema")
    q = float(raw["pixel_to_meter"])
    if not isfinite(q) or not .001 <= q <= .5:
        raise ValueError("Invalid metric calibration")
    if any(not isinstance(raw.get(k), list) or len(raw[k]) > cap for k, cap in
           (("rooms", 30), ("walls", 150), ("openings", 100), ("railings", 100))):
        raise ValueError("Learned vector count exceeds limits")
    rooms = {}
    for room in raw["rooms"]:
        role = room["type"]
        if role in {"front_door", "door"}:
            continue
        if role not in ROOM_TYPES or room["room_id"] in rooms:
            raise ValueError(f"Unknown or duplicate room: {role}")
        rooms[room["room_id"]] = (role, _polygon(room["polygon"], q))
    counts = Counter(role for role, _ in rooms.values())
    if not (counts["bedroom"] == bedrooms and counts["bathroom"] == bathrooms
            and counts["living"] == 1 and counts["kitchen"] == 1
            and (balconies is None or counts["balcony"] == balconies)):
        raise ValueError("Program mismatch: required room counts (bedrooms, bathrooms, balconies, living and kitchen)")
    for (_, a), (_, b) in combinations(rooms.values(), 2):
        if a.intersection(b).area > 1e-5:
            raise ValueError("Overlapping room polygons")
    walls = {}
    for data in raw["walls"]:
        line = _line(data["reference_line"], q, "wall")
        thickness = float(data["thickness_m"])
        if not .07 <= thickness <= .6 or data["wall_id"] in walls:
            raise ValueError("Invalid wall thickness or identity")
        owners = set(data["owner_room_ids"])
        if not owners or not owners <= rooms.keys() or len(owners) > 2:
            raise ValueError("Wall ownership mismatch")
        if any(not rooms[n][1].boundary.buffer(TOL).covers(line) for n in owners):
            raise ValueError("Wall leaves its owner boundary")
        host = data["host"]
        if host not in {"shared_wall", "exterior_wall"} or len(owners) != (2 if host == "shared_wall" else 1):
            raise ValueError("Wall host mismatch")
        walls[data["wall_id"]] = (line, thickness, owners, host)
    if not walls:
        raise ValueError("No walls generated")
    access = defaultdict(set)
    openings = []
    cuts = []
    front = []
    by_wall = defaultdict(list)
    for data in raw["openings"]:
        line = _line(data["reference_line"], q, "opening")
        host_id = data["wall_id"]
        wall, thick, owners, host = walls[host_id]
        owner, target = data["owner_room_id"], data.get("target_room_id")
        kind = data["type"]
        if owner not in owners or not wall.buffer(TOL).covers(line) or data["host"] != host:
            raise ValueError("Opening has no matching wall")
        if abs(float(data["width_m"])-line.length) > .01:
            raise ValueError("Opening width disagrees with geometry")
        if any(line.intersection(other).length > TOL for other in by_wall[host_id]):
            raise ValueError("Overlapping openings")
        by_wall[host_id].append(line)
        if kind == "window":
            if host != "exterior_wall" or target is not None:
                raise ValueError("Window is not exterior")
        elif kind in {"door", "front_door"}:
            if line.length < (.8 if kind == "front_door" else .70):
                raise ValueError("Door narrower than experimental concept gate")
            if kind == "front_door":
                if host != "exterior_wall" or target is not None:
                    raise ValueError("Front door not external")
                front.append((owner, line, thick))
            else:
                if target not in owners or target == owner or host != "shared_wall":
                    raise ValueError("Interior access has no two-sided host")
                access[owner].add(target)
                access[target].add(owner)
        else:
            raise ValueError("Unsupported opening")
        cuts.append(line.buffer(thick/2+TOL, cap_style="flat"))
        openings.append((line, kind, thick, owner, target))
    if len(front) != 1:
        raise ValueError("Exactly one front door required")
    reached = {front[0][0]}
    pending = deque(reached)
    while pending:
        for node in access[pending.popleft()] - reached:
            reached.add(node)
            pending.append(node)
    if reached != set(rooms):
        raise ValueError("Disconnected rooms")
    # Use continuous walls to measure usable room areas; subtract openings only
    # from the drawn wall fabric, never count their width twice as net room area.
    fabric = unary_union([line.buffer(t/2, cap_style="square", join_style="mitre")
                          for line, t, _, _ in walls.values()])
    material = fabric.difference(unary_union(cuts))
    clear = {n: (role, p.difference(fabric)) for n, (role, p) in rooms.items()}
    for role, p in clear.values():
        if p.geom_type != "Polygon" or not p.is_valid or p.area < 0.5:
            raise ValueError(f"Invalid usable room: {role}")
    # Windows from a model are geometry, not daylight certification.
    railings = [_line(x["reference_line"], q, "railing") for x in raw["railings"]]
    boundary_lines = unary_union([*(line for line, *_ in walls.values()), *railings])
    for role, region in rooms.values():
        if region.boundary.difference(boundary_lines.buffer(TOL)).length > TOL:
            raise ValueError(f"Room boundary has unaccounted segments: {role}")
    footprint = unary_union([*(p for _, p in rooms.values()), fabric,
                             *(l.buffer(.025) for l in railings)])
    if footprint.geom_type != "Polygon" or not footprint.is_valid:
        raise ValueError("Footprint is disconnected or invalid")
    return {"rooms": clear, "walls": material, "openings": openings, "railings": railings,
            "footprint": footprint, "front": front[0]}


def verify_placement(parcel, plan):
    """Verify final position independently of search; no cropping or area rescaling."""
    from shapely.geometry import LineString
    from shapely.ops import unary_union

    parts = [plan["footprint"], plan["walls"], *(p for _, p in plan["rooms"].values()),
             *(l for l, *_ in plan["openings"]), *plan["railings"]]
    if not parcel.is_valid or not parcel.covers(unary_union(parts)):
        raise ValueError("Plan extends outside confirmed parcel")
    # Independently recompute the exterior straight approach from the actual
    # transformed front opening. This is not a full accessibility assessment.
    _, front, thickness = plan["front"]
    entry = plan.get("placement", {}).get("requested_entry_m")
    if entry is not None:
        path = LineString([(front.centroid.x, front.centroid.y-thickness/2-.025), entry])
        if not parcel.buffer(1e-7).covers(path) or path.intersects(plan["footprint"]):
            raise ValueError("Direct exterior entrance approach is not clear inside parcel")
    return {"status": "CONCEPT_GEOMETRY_PASS", "parcel_area_m2": parcel.area,
            "footprint_area_m2": plan["footprint"].area,
            "clear_area_m2": sum(p.area for _, p in plan["rooms"].values()),
            "room_areas_m2": [{"type": role, "area_m2": p.area} for role, p in plan["rooms"].values()],
            "direct_exterior_approach": "PASS" if entry is not None else "UNVERIFIED",
            "professional_approval": False, "regulatory_approval": False,
            "daylight_approval": False, "scope": "geometry, program, wall-host and door graph only"}
