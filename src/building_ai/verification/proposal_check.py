"""Independent geometry gate for imported research proposals, never CAD approval."""

import math

from building_ai.building_model.proposal import ArchitecturalProposal


def verify_proposal(proposal: ArchitecturalProposal) -> dict:
    from shapely.geometry import LineString, Polygon

    tolerance_m = (
        1e-6  # metric float conversion/host alignment; not architectural tolerance
    )
    issues = []
    spaces = {s.element.element_id: s for s in proposal.spaces}
    walls = {w.source_id: w for w in proposal.walls}
    if not spaces or len(spaces) != len(proposal.spaces):
        issues.append("Missing/duplicate spaces")
    if not walls or len(walls) != len(proposal.walls):
        issues.append("Missing/duplicate walls")
    if len({o.source_id for o in proposal.openings}) != len(proposal.openings):
        issues.append("Duplicate opening ID")

    def xy(p):
        return float(p.x), float(p.y)

    def line(v):
        return LineString([xy(v.start), xy(v.end)])

    polygons = {
        key: Polygon([xy(p) for p in s.boundary.polygon.vertices])
        for key, s in spaces.items()
    }
    for key, polygon in polygons.items():
        if not polygon.is_valid or polygon.area <= 0 or not math.isfinite(polygon.area):
            issues.append(f"Invalid polygon: {key}")
    if issues:
        return {"status": "REJECTED", "issues": issues, "building_plan_accepted": False}
    keys = list(polygons)
    overlap = sum(
        polygons[a].intersection(polygons[b]).area
        for i, a in enumerate(keys)
        for b in keys[i + 1 :]
    )
    if overlap > tolerance_m**2:
        issues.append("Room polygons overlap")
    for wall in proposal.walls:
        if (
            not wall.owner_ids
            or len(set(wall.owner_ids)) != len(wall.owner_ids)
            or any(i not in spaces for i in wall.owner_ids)
        ):
            issues.append(f"Unknown/duplicate wall owner: {wall.source_id}")
    graph = {key: set() for key in spaces}
    outside = set()
    max_host_error = 0.0
    for opening in proposal.openings:
        wall = walls.get(opening.wall_id)
        if (
            not wall
            or opening.owner_id not in spaces
            or (opening.target_id is not None and opening.target_id not in spaces)
        ):
            issues.append(f"Dangling opening reference: {opening.source_id}")
            continue
        owners = {opening.owner_id} | (
            {opening.target_id} if opening.target_id else set()
        )
        if not owners <= set(wall.owner_ids):
            issues.append(f"Opening owners disagree with wall: {opening.source_id}")
        segment, host = line(opening.line), line(wall.line)
        error = max(
            host.distance(segment.boundary.geoms[0]),
            host.distance(segment.boundary.geoms[1]),
        )
        max_host_error = max(max_host_error, error)
        if (
            error > tolerance_m
            or abs(segment.length - float(opening.width_m)) > tolerance_m
        ):
            issues.append(f"Opening width/host mismatch: {opening.source_id}")
        if opening.kind in {"door", "front_door"}:
            if opening.kind == "front_door" and opening.target_id is None:
                outside.add(opening.owner_id)
            elif opening.target_id:
                graph[opening.owner_id].add(opening.target_id)
                graph[opening.target_id].add(opening.owner_id)
    reachable = set(outside)
    todo = list(outside)
    while todo:
        for node in graph[todo.pop()] - reachable:
            reachable.add(node)
            todo.append(node)
    if len(reachable) != len(spaces):
        issues.append(
            "Door graph does not reach every room from an exterior front door"
        )
    return {
        "status": "PROPOSAL_GEOMETRY_PASS" if not issues else "REJECTED",
        "building_plan_accepted": False,
        "cad_export_allowed": False,
        "issues": issues,
        "gaps": list(proposal.gaps),
        "tolerance_m": tolerance_m,
        "source_sha256": proposal.source_sha256,
        "room_count": len(spaces),
        "wall_count": len(walls),
        "opening_count": len(proposal.openings),
        "rooms": [
            {"label": spaces[k].label, "element_id": k, "polygon_area_m2": p.area}
            for k, p in polygons.items()
        ],
        "overlap_area_m2": overlap,
        "max_opening_host_error_m": max_host_error,
        "reachable_room_count": len(reachable),
        "site_containment": "NOT_TESTED_NO_SITE_BOUNDARY",
        "regulatory_approval": False,
    }
