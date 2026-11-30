"""Independent integer-grid geometric witness; no solver dependencies."""
from decimal import Decimal
from itertools import combinations

from .program_check import verify_allocation


def _touch(a, b):
    x, y, w, h = a
    u, v, p, q = b
    return ((x + w == u or u + p == x) and max(y, v) < min(y + h, v + q)
            or (y + h == v or v + q == y) and max(x, u) < min(x + w, u + p))


def verify_zoning(program, allocation, envelope, report):
    errors = []
    if verify_allocation(program, allocation)["status"] != "PASS":
        return {"status": "FAIL", "issues": ["ALLOCATION_INVALID"]}
    if report.get("problem_hash") != program.digest() or report.get("envelope") != envelope.model_dump(mode="json"):
        errors.append("SUBJECT_MISMATCH")
    if report.get("allocation") != allocation["floors"]:
        errors.append("ALLOCATION_MISMATCH")
    rows = report.get("floors")
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows) or [r.get("level") for r in rows] != [f.level for f in program.floors]:
        return {"status": "FAIL", "issues": [*errors, "LEVEL_MATRIX_MISMATCH"]}
    width, length = envelope.grid_size
    cores = []
    adjacency_failures = []
    for row, floor in zip(rows, program.floors, strict=True):
        if envelope.width_m * envelope.length_m > min(floor.gross_limit_m2, program.site_area_m2):
            errors.append("ENVELOPE_CAPACITY_EXCEEDED")
        if envelope.core and envelope.core.width_m * envelope.core.length_m > floor.reserved_m2:
            errors.append("CORE_RESERVE_EXCEEDED")
        counts = allocation["floors"][floor.level - 1]["counts"]
        required_counts = {g.group_id: counts[g.group_id] for g in program.groups}
        required_areas = {g.group_id: g.area_each_m2 for g in program.groups}
        core_area = envelope.core.width_m * envelope.core.length_m if envelope.core else Decimal(0)
        if envelope.core:
            required_counts["@core"] = 1
            required_areas["@core"] = core_area
        residual = floor.reserved_m2 - core_area
        if residual > 0:
            required_counts["@reserve"] = 1
            required_areas["@reserve"] = residual
        boxes = row.get("zones")
        if not isinstance(boxes, list) or not all(isinstance(b, dict) for b in boxes):
            errors.append("ZONE_MATRIX_INVALID")
            continue
        ids = [b.get("id") for b in boxes]
        if not all(isinstance(i, str) for i in ids) or len(ids) != len(set(ids)):
            errors.append("ZONE_IDENTITY_MISMATCH")
            continue
        expected_ids = {f"{g}:{i}" if not g.startswith("@") else g
                        for g, count in required_counts.items() for i in range(1, count + 1)}
        if set(ids) != expected_ids:
            errors.append("ZONE_IDENTITY_MISMATCH")
            continue
        valid = []
        by_group = {}
        for box in boxes:
            group = box["group_id"] if isinstance(box.get("group_id"), str) else ""
            ident = box["id"]
            expected_group = ident if ident.startswith("@") else ident.rsplit(":", 1)[0]
            if group != expected_group or group not in required_areas:
                errors.append("ZONE_GROUP_MISMATCH")
                continue
            area = required_areas[group]
            coords = tuple(box.get(k) for k in ("x", "y", "w", "h"))
            if not all(type(n) is int for n in coords):
                errors.append("NONINTEGER_ZONE")
                continue
            x, y, w, h = coords
            if min(w, h) <= 0 or x < 0 or y < 0 or x + w > width or y + h > length:
                errors.append("ZONE_DOMAIN_INVALID")
                continue
            if Decimal(w * h) / 4 != area:
                errors.append("ZONE_AREA_MISMATCH")
            if group == "@core":
                if (Decimal(w) / 2, Decimal(h) / 2) != (envelope.core.width_m, envelope.core.length_m):
                    errors.append("CORE_DIMENSIONS_MISMATCH")
                cores.append(coords)
            if group not in {"@reserve", "@core"} and (min(w, h) < 2 or max(w, h) > 4 * min(w, h)):
                errors.append("ZONE_PROFILE_INVALID")
            valid.append(coords)
            by_group.setdefault(group, []).append((box['id'], coords))
        for relation in program.relations:
            if relation.kind != "REQUIRES_ADJACENCY":
                continue
            for ident, source in by_group.get(relation.source, []):
                if not any(_touch(source, target) for _, target in by_group.get(relation.target, [])):
                    errors.append("REQUIRED_ADJACENCY_MISSING")
                    adjacency_failures.append({"relation_id": relation.relation_id, "level": floor.level, "zone_id": ident})
        for (x, y, w, h), (a, b, u, v) in combinations(valid, 2):
            if max(x, a) < min(x + w, a + u) and max(y, b) < min(y + h, b + v):
                errors.append("ZONE_OVERLAP")
    if envelope.core and (len(cores) != len(program.floors) or len(set(cores)) != 1):
        errors.append("CORE_ALIGNMENT_MISMATCH")
    return {"status": "FAIL" if errors else "PASS", "issues": sorted(set(errors)),
            "scope": "exact_rectangular_zones_only", "circulation_checked": False,
            "adjacency_failures": adjacency_failures, "adjacency_checked": True,
            "vertical_alignment_checked": envelope.core is not None, "regulatory_approval": False}
