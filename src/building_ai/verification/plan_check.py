"""Geometric and physical access checks from the canonical model, not solver state."""

import hashlib
from collections import deque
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


def _portal_dimensions(bounds, first, second, exterior):
    """Full opposing rectangular faces, not total perimeter or max side."""
    if bounds is None or second is None:
        return None
    x0, y0, x1, y1 = bounds
    a, b, c, d = second
    if exterior:
        if y0 == 0 and b == y1 and a <= x0 < x1 <= c:
            return x1 - x0, y1 - y0
        return None
    if first is None:
        return None
    e, f, g, h = first
    if (
        ((g == x0 and a == x1) or (c == x0 and e == x1))
        and max(f, b) <= y0 < y1 <= min(h, d)
    ):
        return y1 - y0, x1 - x0
    if (
        ((h == y0 and b == y1) or (d == y0 and f == y1))
        and max(e, a) <= x0 < x1 <= min(g, c)
    ):
        return x1 - x0, y1 - y0
    return None


def verify_plan(model: BuildingPlan, brief: PlanBrief):
    from shapely.geometry import Point, box
    from shapely.ops import unary_union

    errors, schedule = [], []
    site, floor = shape(model.site_boundary), shape(model.floor.boundary)
    if (
        model.brief_sha256
        != hashlib.sha256(brief.model_dump_json().encode()).hexdigest()
    ):
        errors.append("Model is not bound to the supplied brief")
    if model.floor.elevation_m != brief.floor_elevation_m:
        errors.append("Floor elevation differs from the brief")
    expected_site = box(
        0, 0, float(brief.project.site.width_m), float(brief.project.site.length_m)
    )
    if site.symmetric_difference(expected_site).area > TOL:
        errors.append("Site/floor boundary differs from the brief")
    width, height = brief.project.site.width_m, brief.project.site.length_m
    if brief.footprint_policy == "VARIABLE_RECTANGLE":
        floor_bounds = rectangular_bounds(model.floor.boundary)
        if floor_bounds is None or floor_bounds[:2] != (0, 0):
            errors.append("Footprint must be an origin-anchored rectangle")
        else:
            _, _, fw, fh = floor_bounds
            if (
                fw > width or fh > height
                or fw % brief.grid_m or fh % brief.grid_m
                or not expected_site.covers(floor)
            ):
                errors.append("Footprint exceeds the confirmed site or grid")
            width, height = fw, fh
    elif floor.symmetric_difference(site).area > TOL:
        errors.append("Site/floor boundary differs from the brief")
    if model.project != brief.project:
        errors.append("Project identity or site differs from the brief")
    spaces = {s.element.element_id: shape(s.boundary) for s in model.floor.spaces}
    roles = {s.element.element_id: s.role for s in model.floor.spaces}
    bounds = {s.element.element_id: rectangular_bounds(s.boundary) for s in model.floor.spaces}
    if set(roles.values()) != {r.role for r in brief.spaces}:
        errors.append("Required room program is incomplete")
    for space in model.floor.spaces:
        p = spaces[space.element.element_id]
        rule = brief.rule(space.role)
        if not p.is_valid or p.is_empty or not floor.covers(p):
            errors.append(f"{space.role}: invalid or outside geometry")
        x0, y0, x1, y1 = p.bounds
        short = min(x1 - x0, y1 - y0)
        exact = bounds[space.element.element_id]
        if exact is None or p.symmetric_difference(box(x0, y0, x1, y1)).area > TOL:
            errors.append(f"{space.role}: unsupported nonrectangular clear space")
        if not rule.min_area_m2 <= space.area_m2() <= rule.max_area_m2:
            errors.append(f"{space.role}: actual area outside brief limits")
        if exact is not None:
            sx, sy, ex, ey = exact
            short_exact, long_exact = sorted((ex - sx, ey - sy))
            if (
                short_exact < rule.min_side_m
                or long_exact > short_exact * rule.max_aspect
            ):
                errors.append(f"{space.role}: actual width/aspect outside brief limits")
            if space.role == "circulation" and brief.corridor_clear_width_m not in (
                ex - sx, ey - sy
            ):
                errors.append("Circulation clear width differs from the brief")
        if abs(p.area - float(space.area_m2())) > TOL:
            errors.append(f"{space.role}: independent shoelace area mismatch")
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
            errors.append(f"Rooms overlap: {roles[a]} / {roles[b]}")
    thickness = brief.exterior_wall_m
    exterior_strips = {
        (0, 0, thickness, height),
        (width - thickness, 0, width, height),
        (thickness, 0, width - thickness, thickness),
        (thickness, height - thickness, width - thickness, height),
    }
    observed_walls = [rectangular_bounds(w) for w in model.floor.walls]
    for strip in exterior_strips:
        if observed_walls.count(strip) != 1:
            errors.append("Exterior wall strip/thickness differs from the brief")
    for rect in observed_walls:
        if rect in exterior_strips:
            continue
        if rect is None:
            errors.append("Unsupported nonrectangular wall strip")
            continue
        x0, y0, x1, y1 = rect
        if (
            brief.partition_m not in (x1 - x0, y1 - y0)
            or not thickness <= x0 < x1 <= width - thickness
            or not thickness <= y0 < y1 <= height - thickness
        ):
            errors.append("Interior wall strip/thickness differs from the brief")
    raw_walls = unary_union([shape(w) for w in model.floor.walls])
    for p in spaces.values():
        if p.intersection(raw_walls).area > TOL:
            errors.append("Clear space overlaps a declared wall")
    if not floor.covers(raw_walls):
        errors.append("Declared wall leaves the floor")
    doors = [shape(a.opening) for a in model.floor.accesses]
    if any(a.intersection(b).area > TOL for a, b in combinations(doors, 2)):
        errors.append("Access apertures overlap")
    net_walls = raw_walls.difference(unary_union(doors))
    coverage = unary_union([*spaces.values(), raw_walls])
    if coverage.symmetric_difference(floor).area > TOL:
        errors.append("Unaccounted floor area or material outside floor")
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
            errors.append("Access aperture is not contained in a real wall")
        x0, y0, x1, y1 = opening.bounds
        if opening.symmetric_difference(box(x0, y0, x1, y1)).area > TOL:
            errors.append("Access aperture must be an explicit rectangular opening")
        exact_width = (
            brief.entry_clear_width_m if access.exterior else brief.door_clear_width_m
        )
        required = float(exact_width)
        dims = _portal_dimensions(
            rectangular_bounds(access.opening),
            bounds.get(source),
            bounds.get(target),
            access.exterior and source == brief.project.site.site_id,
        )
        actual_width = float(dims[0]) if dims else 0.0
        expected_depth = brief.exterior_wall_m if access.exterior else brief.partition_m
        if (
            dims is None
            or dims[0] != exact_width
            or dims[0] != access.clear_width_m
            or dims[1] != expected_depth
        ):
            errors.append("Access clear width is invalid or has no opposing host faces")
        if opening.intersection(net_walls).area > TOL:
            errors.append("Opening is blocked by wall material")
        contacts = []
        for node in (source, target):
            if node == brief.project.site.site_id and access.exterior:
                exterior_count += 1
                boundary_contact = opening.boundary.intersection(site.boundary).length
                center = brief.entry_center
                aperture_bounds = rectangular_bounds(access.opening)
                if (
                    aperture_bounds is None
                    or aperture_bounds[0] + aperture_bounds[2] != 2 * center.x
                    or not opening.covers(Point(float(center.x), float(center.y)))
                ):
                    errors.append("Entrance is not at the brief's entry point")
            elif node in spaces:
                boundary_contact = opening.boundary.intersection(
                    spaces[node].boundary
                ).length
            else:
                boundary_contact = 0
            contacts.append(boundary_contact)
        if dims is None or any(length < required - TOL for length in contacts):
            errors.append(
                "Access has point-only/short contact or misses its target space"
            )
        else:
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
        errors.append("Exactly one exterior entry is required")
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
        errors.append("A required space is unreachable from the entrance")
    # Independent continuous clearance test. An explicit exterior approach is a test
    # assumption, not land ownership or a space added to the model/area schedule.
    entry = next((a for a in model.floor.accesses if a.exterior), None)
    clearance_ok = False
    if entry:
        cx = float(brief.entry_center.x)
        half = float(brief.entry_clear_width_m) / 2
        approach = box(
            cx - half,
            -float(brief.outside_approach_depth_m),
            cx + half,
            float(brief.exterior_wall_m),
        )
        walkable = unary_union([*spaces.values(), *doors, approach])
        safe = walkable.buffer(
            -float(brief.passage_probe_diameter_m) / 2, join_style="mitre"
        )
        seed = Point(cx, -float(brief.outside_approach_depth_m) / 2)
        components = list(safe.geoms) if hasattr(safe, "geoms") else [safe]
        connected = next((p for p in components if p.covers(seed)), None)
        clearance_ok = connected is not None and all(
            connected.covers(p.centroid) for p in spaces.values()
        )
    if not clearance_ok:
        errors.append("Positive-diameter passage probe cannot reach all space centres")
    # Adjacency must have facing line contacts with both clear-space boundaries.
    adjacency_report = []
    for adjacency in model.floor.adjacencies:
        interface = shape(adjacency.interface)
        face_lengths = []
        if interface.difference(raw_walls).area > TOL:
            errors.append("Adjacency interface does not lie in a declared wall")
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
                errors.append(
                    "Adjacency is only a point or has no facing wall interface"
                )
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
