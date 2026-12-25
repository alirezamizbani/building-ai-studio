"""Geometric and physical access checks from the canonical model, not solver state."""

import hashlib
from collections import deque
from fractions import Fraction
from itertools import combinations

from building_ai.building_model.brief import PlanBrief
from building_ai.building_model.plan import BuildingPlan

TOL = 1e-8


def shape(boundary):
    from shapely.geometry import Polygon

    return Polygon([(float(p.x), float(p.y)) for p in boundary.polygon.vertices])


def rectangular_bounds(boundary):
    """Exact SI bounds for the supported four-corner rectangular profile."""
    points = [(p.x, p.y) for p in boundary.polygon.vertices]
    if len(points) != 4:
        return None
    x0, y0 = min(x for x, _ in points), min(y for _, y in points)
    x1, y1 = max(x for x, _ in points), max(y for _, y in points)
    if x0 >= x1 or y0 >= y1:
        return None
    if set(points) != {(x0, y0), (x0, y1), (x1, y0), (x1, y1)}:
        return None
    if any(
        a[0] != b[0] and a[1] != b[1]
        for a, b in zip(points, points[1:] + points[:1], strict=True)
    ):
        return None
    return x0, y0, x1, y1


def aperture_faces(opening, room):
    """Identify exact facing contact on the supported rectangular profile."""
    if opening is None or room is None:
        return set()
    a, b, c, d = opening
    x, y, u, v = room
    faces = set()
    if max(a, x) < min(c, u):
        if d == y:
            faces.add("north")
        if b == v:
            faces.add("south")
    if max(b, y) < min(d, v):
        if c == x:
            faces.add("east")
        if a == u:
            faces.add("west")
    return faces


def verify_plan(model: BuildingPlan, brief: PlanBrief):
    from shapely.geometry import Point, Polygon, box
    from shapely.ops import unary_union

    errors, schedule, issues = [], [], []

    def reject(code, message, **subject):
        errors.append(message)
        issues.append({"code": code, **subject})

    site, floor = shape(model.site_boundary), shape(model.floor.boundary)
    if (
        model.brief_sha256
        != hashlib.sha256(brief.model_dump_json().encode()).hexdigest()
    ):
        reject("BRIEF_HASH_MISMATCH", "Model is not bound to the supplied brief")
    if model.floor.elevation_m != brief.floor_elevation_m:
        reject("FLOOR_ELEVATION_MISMATCH", "Floor elevation differs from the brief")
    expected_site = box(
        0, 0, float(brief.project.site.width_m), float(brief.project.site.length_m)
    )
    polygon = brief.layout_strategy == "POLYGON_SEARCH"
    if polygon:
        expected_site = Polygon([(float(x), float(y)) for x, y in brief.site_binding.parcel_vertices_m])
    compact = brief.layout_strategy in {"COMPACT_SEARCH", "POLYGON_SEARCH"}
    bounds = rectangular_bounds(model.floor.boundary)
    floor_valid = (bounds is not None and bounds[1] == brief.entry_center.y and (polygon or bounds[0] == 0) and floor.area > 0
                   and expected_site.covers(floor)) if compact else floor.symmetric_difference(site).area <= TOL
    if (
        site.symmetric_difference(expected_site).area > TOL
        or not floor_valid
    ):
        reject("SITE_BOUNDARY_MISMATCH", "Site/floor boundary differs from the brief")
    if model.project != brief.project:
        reject("PROJECT_MISMATCH", "Project identity or site differs from the brief")
    spaces = {s.element.element_id: shape(s.boundary) for s in model.floor.spaces}
    roles = {s.element.element_id: s.role for s in model.floor.spaces}
    if set(roles.values()) != {r.role for r in brief.spaces}:
        reject("PROGRAM_MISMATCH", "Required room program is incomplete")
    for space in model.floor.spaces:
        p = spaces[space.element.element_id]
        if space.role not in {r.role for r in brief.spaces}:
            reject("UNEXPECTED_SPACE_ROLE", f"{space.role}: unexpected role", role=space.role, element_id=space.element.element_id)
            continue
        rule = brief.rule(space.role)
        if space.role == "circulation":
            bounds = rectangular_bounds(space.boundary)
            if bounds is None or min(bounds[2] - bounds[0], bounds[3] - bounds[1]) != brief.corridor_clear_width_m:
                reject("CORRIDOR_WIDTH_MISMATCH", "Corridor clear width differs from the original Brief", element_id=space.element.element_id, role=space.role)
        if not p.is_valid or p.is_empty or not floor.covers(p):
            reject("SPACE_GEOMETRY_INVALID", f"{space.role}: invalid or outside geometry", role=space.role, element_id=space.element.element_id)
        x0, y0, x1, y1 = p.bounds
        short = min(x1 - x0, y1 - y0)
        if short <= 0:
            reject("SPACE_DEGENERATE", f"{space.role}: zero width", role=space.role, element_id=space.element.element_id)
            continue
        if p.symmetric_difference(box(x0, y0, x1, y1)).area > TOL:
            reject("SPACE_NONRECTANGULAR", f"{space.role}: unsupported nonrectangular clear space", role=space.role, element_id=space.element.element_id)
        exact = rectangular_bounds(space.boundary)
        if exact is None:
            reject("SPACE_RECTANGLE_REQUIRED", "Exact supported room rectangle missing", role=space.role, element_id=space.element.element_id)
        else:
            a, b, c, d = map(Fraction, exact)
            exact_short, exact_long = sorted((c - a, d - b))
            exact_area = (c - a) * (d - b)
            if not Fraction(rule.min_area_m2) <= exact_area <= Fraction(rule.max_area_m2):
                reject("SPACE_AREA_INVALID", f"{space.role}: actual area outside brief limits", role=space.role, element_id=space.element.element_id)
            if exact_short < Fraction(rule.min_side_m) or exact_long > exact_short * Fraction(rule.max_aspect):
                reject("SPACE_DIMENSIONS_INVALID", f"{space.role}: actual width/aspect outside brief limits", role=space.role, element_id=space.element.element_id)
        if abs(p.area - float(space.area_m2())) > TOL:
            reject("SPACE_AREA_CHECK_MISMATCH", f"{space.role}: independent shoelace area mismatch", role=space.role, element_id=space.element.element_id)
        schedule.append(
            {
                "element_id": space.element.element_id,
                "role": space.role,
                "measured_area_m2": str(space.area_m2()),
                "min_side_m": short,
                "min_area_m2": str(rule.min_area_m2),
                "max_area_m2": str(rule.max_area_m2),
            }
        )
    for a, b in combinations(spaces, 2):
        if spaces[a].intersection(spaces[b]).area > TOL:
            reject("SPACES_OVERLAP", f"Rooms overlap: {roles[a]} / {roles[b]}", element_ids=[a, b], roles=[roles[a], roles[b]])
    raw_walls = unary_union([shape(w) for w in model.floor.walls])
    # Scoped orthogonal wall-strip profile: verify declared thickness against
    # the confirmed brief rather than treating solver construction as evidence.
    for wall in model.floor.walls:
        bounds = rectangular_bounds(wall)
        external = shape(wall).boundary.intersection(floor.boundary).length > TOL
        required = brief.exterior_wall_m if external else brief.partition_m
        if bounds is None or min(bounds[2] - bounds[0], bounds[3] - bounds[1]) != required:
            reject("WALL_THICKNESS_MISMATCH", "Wall strip thickness differs from the original Brief", element_id=wall.element.element_id)

    for element_id, p in spaces.items():
        if p.intersection(raw_walls).area > TOL:
            reject("SPACE_WALL_OVERLAP", "Clear space overlaps a declared wall", element_id=element_id, role=roles[element_id])
    if not floor.covers(raw_walls):
        reject("WALL_OUTSIDE_FLOOR", "Declared wall leaves the floor")
    doors = [shape(a.opening) for a in model.floor.accesses]
    for i, j in combinations(range(len(doors)), 2):
        if doors[i].intersection(doors[j]).area > TOL:
            reject("ACCESS_OVERLAP", "Distinct access apertures overlap", opening_ids=[
                model.floor.accesses[i].opening.element.element_id,
                model.floor.accesses[j].opening.element.element_id])
    net_walls = raw_walls.difference(unary_union(doors))
    room_bounds = {space.element.element_id: rectangular_bounds(space.boundary) for space in model.floor.spaces}
    coverage = unary_union([*spaces.values(), raw_walls])
    if coverage.symmetric_difference(floor).area > TOL:
        reject("FLOOR_COVERAGE_INVALID", "Unaccounted floor area or material outside floor")
    graph = {key: set() for key in [*spaces, brief.project.site.site_id]}
    access_report = []
    exterior_count = 0
    for access, opening in zip(model.floor.accesses, doors, strict=True):
        source, target = (
            access.relation.source_element_id,
            access.relation.target_element_id,
        )
        if (
            not opening.is_valid
            or opening.is_empty
            or opening.difference(raw_walls).area > TOL
        ):
            reject("ACCESS_OUTSIDE_WALL", "Access aperture is not contained in a real wall", relation_id=access.relation.relation_id, opening_id=access.opening.element.element_id)
        x0, y0, x1, y1 = opening.bounds
        if opening.symmetric_difference(box(x0, y0, x1, y1)).area > TOL:
            reject("ACCESS_NONRECTANGULAR", "Access aperture must be an explicit rectangular opening", relation_id=access.relation.relation_id, opening_id=access.opening.element.element_id)
        bounds = rectangular_bounds(access.opening)
        faces = [
            {"south"} if node == brief.project.site.site_id and access.exterior and bounds is not None and bounds[1] == brief.entry_center.y
            else aperture_faces(bounds, room_bounds.get(node))
            for node in (source, target)
        ]
        opposite = {frozenset((a, b)) for a in faces[0] for b in faces[1]}
        horizontal = frozenset(("north", "south")) in opposite
        vertical = frozenset(("east", "west")) in opposite
        exact_width = None
        if bounds is not None and horizontal != vertical:
            exact_width = bounds[2] - bounds[0] if horizontal else bounds[3] - bounds[1]
        else:
            reject("ACCESS_HOST_FACE_INVALID", "Opening must connect opposite wall faces", relation_id=access.relation.relation_id, opening_id=access.opening.element.element_id)
        actual_width = float(exact_width) if exact_width is not None else 0.0
        required_exact = brief.entry_clear_width_m if access.exterior else brief.door_clear_width_m
        required = float(required_exact)
        if exact_width is None or exact_width < required_exact or exact_width != access.clear_width_m:
            reject("ACCESS_CLEAR_WIDTH_INVALID", "Access clear width is invalid", relation_id=access.relation.relation_id, opening_id=access.opening.element.element_id)
        if opening.intersection(net_walls).area > TOL:
            reject("ACCESS_BLOCKED", "Opening is blocked by wall material", relation_id=access.relation.relation_id, opening_id=access.opening.element.element_id)
        contacts = []
        for node in (source, target):
            if node == brief.project.site.site_id and access.exterior:
                exterior_count += 1
                boundary_contact = opening.boundary.intersection(floor.boundary if polygon else site.boundary).length
                center = brief.entry_center
                if not opening.covers(Point(float(center.x), float(center.y))):
                    reject("ENTRY_POSITION_MISMATCH", "Entrance is not at the brief's entry point", relation_id=access.relation.relation_id, opening_id=access.opening.element.element_id)
            elif node in spaces:
                boundary_contact = opening.boundary.intersection(
                    spaces[node].boundary
                ).length
            else:
                boundary_contact = 0
            contacts.append(boundary_contact)
        if any(length < required - TOL for length in contacts):
            reject("ACCESS_CONTACT_INVALID", "Access has point-only/short contact or misses its target space", relation_id=access.relation.relation_id, opening_id=access.opening.element.element_id)
        elif exact_width is not None and exact_width >= required_exact:
            graph[source].add(target)
            graph[target].add(source)
        access_report.append(
            {
                "relation_id": access.relation.relation_id,
                "source": source,
                "target": target,
                "actual_width_m": actual_width,
                "face_contacts_m": contacts,
                "exterior": access.exterior,
            }
        )
    if exterior_count != 1:
        reject("ENTRY_COUNT_INVALID", "Exactly one exterior entry is required")
    reached, pending = {brief.project.site.site_id}, deque([brief.project.site.site_id])
    while pending:
        for node in graph[pending.popleft()]:
            if node not in reached:
                reached.add(node)
                pending.append(node)
    if any(
        r.required_access and not any(roles[n] == r.role for n in reached if n in roles)
        for r in brief.spaces
    ):
        reject("REQUIRED_SPACE_UNREACHABLE", "A required space is unreachable from the entrance")
    # Independent continuous clearance test. An explicit exterior approach is a test
    # assumption, not land ownership or a space added to the model/area schedule.
    entry = next((a for a in model.floor.accesses if a.exterior), None)
    clearance_ok = False
    if entry:
        cx = float(brief.entry_center.x)
        half = float(brief.entry_clear_width_m) / 2
        cy = float(brief.entry_center.y)
        approach = box(
            cx - half,
            cy - float(brief.outside_approach_depth_m),
            cx + half,
            cy + float(brief.exterior_wall_m),
        )
        walkable = unary_union([*spaces.values(), *doors, approach])
        safe = walkable.buffer(
            -float(brief.passage_probe_diameter_m) / 2, join_style="mitre"
        )
        seed = Point(cx, cy - float(brief.outside_approach_depth_m) / 2)
        components = list(safe.geoms) if hasattr(safe, "geoms") else [safe]
        connected = next((p for p in components if p.covers(seed)), None)
        clearance_ok = connected is not None and all(
            connected.covers(p.centroid) for p in spaces.values()
        )
    if not clearance_ok:
        reject("PASSAGE_CLEARANCE_INVALID", "Positive-diameter passage probe cannot reach all space centres")
    # Adjacency must have facing line contacts with both clear-space boundaries.
    adjacency_report = []
    for adjacency in model.floor.adjacencies:
        interface = shape(adjacency.interface)
        face_lengths = []
        if interface.difference(raw_walls).area > TOL:
            reject("ADJACENCY_OUTSIDE_WALL", "Adjacency interface does not lie in a declared wall", relation_id=adjacency.relation.relation_id)
        for node in (
            adjacency.relation.source_element_id,
            adjacency.relation.target_element_id,
        ):
            length = (
                interface.boundary.intersection(spaces[node].boundary).length
                if node in spaces
                else 0
            )
            face_lengths.append(length)
            if length <= TOL:
                reject("ADJACENCY_CONTACT_INVALID", "Adjacency is only a point or has no facing wall interface", relation_id=adjacency.relation.relation_id)
        adjacency_report.append(
            {
                "relation_id": adjacency.relation.relation_id,
                "source": adjacency.relation.source_element_id,
                "target": adjacency.relation.target_element_id,
                "face_contacts_m": face_lengths,
                "meaning": "Facing boundaries across an explicit wall strip; passage requires Access",
            }
        )
    return {
        "status": "GEOMETRY_PASS" if not errors else "INVALID",
        "errors": errors,
        "issues": issues,
        "areas": schedule,
        "accesses": access_report,
        "adjacencies": adjacency_report,
        "reachable_space_count": len(reached & set(spaces)),
        "passage_probe_pass": clearance_ok,
        "floor_area_m2": floor.area,
        "net_spaces_area_m2": sum(p.area for p in spaces.values()),
        "wall_material_area_m2": net_walls.area,
        "aperture_floor_area_m2": unary_union(doors).area,
        "regulatory_approval": False,
        "professional_architectural_quality_approval": False,
    }

