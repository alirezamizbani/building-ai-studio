"""Independent integer-grid geometric witness; no solver dependencies."""
from decimal import Decimal
from itertools import combinations

from .program_check import verify_allocation


def expected_instances(program, allocation, level):
    row = next(r for r in allocation["floors"] if r["level"] == level)
    items = {f"{g.group_id}:{i+1}": (g.group_id, g.area_each_m2)
             for g in program.groups for i in range(row["counts"][g.group_id])}
    capacity = program.floors[level - 1]
    if capacity.reserved_m2:
        items["@reserve"] = ("@reserve", capacity.reserved_m2)
    return items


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
    for row, floor in zip(rows, program.floors, strict=True):
        if envelope.width_m * envelope.length_m > min(floor.gross_limit_m2, program.site_area_m2):
            errors.append("ENVELOPE_CAPACITY_EXCEEDED")
        expected = expected_instances(program, allocation, floor.level)
        boxes = row.get("zones")
        if not isinstance(boxes, list) or not all(isinstance(b, dict) for b in boxes):
            errors.append("ZONE_MATRIX_INVALID")
            continue
        ids = [b.get("id") for b in boxes]
        if not all(isinstance(i, str) for i in ids) or len(ids) != len(expected) or set(ids) != set(expected):
            errors.append("ZONE_IDENTITY_MISMATCH")
            continue
        valid = []
        for box in boxes:
            group, area = expected[box["id"]]
            coords = tuple(box.get(k) for k in ("x", "y", "w", "h"))
            if not all(type(n) is int for n in coords):
                errors.append("NONINTEGER_ZONE")
                continue
            x, y, w, h = coords
            if box.get("group_id") != group or min(w, h) <= 0 or x < 0 or y < 0 or x + w > width or y + h > length:
                errors.append("ZONE_DOMAIN_INVALID")
                continue
            if Decimal(w * h) / 4 != area:
                errors.append("ZONE_AREA_MISMATCH")
            if group != "@reserve" and (min(w, h) < 2 or max(w, h) > 4 * min(w, h)):
                errors.append("ZONE_PROFILE_INVALID")
            valid.append(coords)
        for (x, y, w, h), (a, b, u, v) in combinations(valid, 2):
            if max(x, a) < min(x + w, a + u) and max(y, b) < min(y + h, b + v):
                errors.append("ZONE_OVERLAP")
    return {"status": "FAIL" if errors else "PASS", "issues": sorted(set(errors)),
            "scope": "exact_rectangular_zones_only", "circulation_checked": False,
            "vertical_alignment_checked": False, "regulatory_approval": False}
