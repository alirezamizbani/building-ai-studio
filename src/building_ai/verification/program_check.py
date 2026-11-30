"""Independent exact accounting for the floor allocation profile."""

from decimal import Decimal


def verify_allocation(program, report):
    errors = []
    if report.get("problem_hash") != program.digest():
        errors.append("PROBLEM_HASH_MISMATCH")
    rows = report.get("floors", [])
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows) or [r.get("level") for r in rows] != [f.level for f in program.floors]:
        return {"status": "FAIL", "issues": [*errors, "LEVEL_MATRIX_MISMATCH"], "floors": []}
    totals = {g.group_id: 0 for g in program.groups}
    measures = []
    gross = Decimal(0)
    relation_failures = []
    for f, row in zip(program.floors, rows, strict=True):
        counts = row.get("counts")
        if not isinstance(counts, dict) or counts.keys() != totals.keys():
            return {"status": "FAIL", "issues": [*errors, "GROUP_MATRIX_MISMATCH"], "floors": []}
        used = Decimal(0)
        for g in program.groups:
            n = counts[g.group_id]
            if type(n) is not int or not 0 <= n <= g.count:
                return {"status": "FAIL", "issues": [*errors, "INVALID_COUNT"], "floors": []}
            if n and g.allowed_levels and f.level not in g.allowed_levels:
                errors.append("LEVEL_RESTRICTION")
            totals[g.group_id] += n
            used += n * g.area_each_m2
        for relation in program.relations:
            a, b = counts[relation.source] > 0, counts[relation.target] > 0
            invalid = (a and not b if relation.kind in {"REQUIRES_SAME_LEVEL", "REQUIRES_ADJACENCY"} else a and b)
            if invalid:
                errors.append("FLOOR_RELATION_VIOLATION")
                relation_failures.append({"relation_id": relation.relation_id, "level": f.level})
        occupied = used + f.reserved_m2
        gross += occupied
        if occupied > f.gross_limit_m2:
            errors.append("FLOOR_CAPACITY_EXCEEDED")
        measures.append({"level": f.level, "used_m2": str(used),
                         "reserved_m2": str(f.reserved_m2), "gross_used_m2": str(occupied),
                         "remaining_m2": str(f.gross_limit_m2 - occupied)})
    if any(totals[g.group_id] != g.count for g in program.groups):
        errors.append("GROUP_COUNT_MISMATCH")
    if program.gross_total_limit_m2 is not None and gross > program.gross_total_limit_m2:
        errors.append("TOTAL_GROSS_LIMIT_EXCEEDED")
    return {"status": "FAIL" if errors else "PASS", "issues": errors,
            "floors": measures, "totals": totals, "gross_used_m2": str(gross),
            "relation_failures": relation_failures,
            "scope": "area_budget_only", "geometry_checked": False}


def capacity_conflicts(program):
    """Necessary bounds only, recomputed from confirmed P, never guessed causes."""
    issues = []
    demand = sum((g.area_each_m2 * g.count for g in program.groups), Decimal(0))
    reserves = sum((f.reserved_m2 for f in program.floors), Decimal(0))
    available = sum((f.gross_limit_m2 - f.reserved_m2 for f in program.floors), Decimal(0))
    if demand > available:
        issues.append({"code": "NET_CAPACITY_SHORTFALL", "required_m2": str(demand),
                       "available_m2": str(available)})
    if program.gross_total_limit_m2 is not None and demand + reserves > program.gross_total_limit_m2:
        issues.append({"code": "GROSS_LIMIT_SHORTFALL", "required_m2": str(demand + reserves),
                       "available_m2": str(program.gross_total_limit_m2)})
    for g in program.groups:
        eligible = [f for f in program.floors if not g.allowed_levels or f.level in g.allowed_levels]
        slots = sum(int((f.gross_limit_m2 - f.reserved_m2) // g.area_each_m2) for f in eligible)
        if slots < g.count:
            issues.append({"code": "GROUP_CAPACITY_SHORTFALL", "group_id": g.group_id,
                           "required_count": g.count, "maximum_count": slots})
    return issues
