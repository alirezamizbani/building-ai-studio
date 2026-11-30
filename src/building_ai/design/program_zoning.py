"""H3 bounded rectangle realization from an independently accepted allocation."""
from building_ai.verification.program_check import verify_allocation
from building_ai.verification.zoning_check import expected_instances, verify_zoning


def solve_zoning(program, allocation, envelope, *, core_anchor="CENTER", seconds_per_floor=1.0):
    from ortools.sat.python import cp_model

    report = {"problem_hash": program.digest(), "envelope": envelope.model_dump(mode="json"),
              "allocation": allocation.get("floors"), "status": "BLOCKED",
              "scope": "rectangular_zones_only", "floors": [], "attempts": [],
              "grid_m": "0.5", "architectural_plan": False}
    if verify_allocation(program, allocation)["status"] != "PASS":
        return {**report, "reason": "ALLOCATION_INVALID"}
    if len(program.floors) > 8 or sum(g.count for g in program.groups) > 60:
        return {**report, "reason": "PROFILE_LIMIT"}
    width, length = envelope.grid_size
    if any(envelope.width_m * envelope.length_m > min(f.gross_limit_m2, program.site_area_m2) for f in program.floors):
        return {**report, "reason": "ENVELOPE_CAPACITY_EXCEEDED"}
    if envelope.core and any(envelope.core.width_m * envelope.core.length_m > f.reserved_m2 for f in program.floors):
        return {**report, "reason": "CORE_RESERVE_EXCEEDED"}
    if core_anchor not in {"CENTER", "WEST", "NORTH"}:
        raise ValueError("Unknown core anchor")
    report["core_anchor"] = core_anchor if envelope.core else None
    completed = []
    for f in program.floors:
        model = cp_model.CpModel()
        entries = expected_instances(program, allocation, f.level, envelope)
        variables = {}
        ix, iy = [], []
        last_x = {}
        for ident, (group, area) in entries.items():
            cells = area * 4
            if cells != cells.to_integral_value():
                return {**report, "reason": "AREA_NOT_ON_GRID", "failed_level": f.level}
            n = int(cells)
            shapes = [(w, n // w) for w in range(1, min(width, n) + 1)
                      if n % w == 0 and n // w <= length
                      and (group in {"@reserve", "@core"} or (min(w, n // w) >= 2 and max(w, n // w) <= 4 * min(w, n // w)))]
            if not shapes:
                return {**report, "status": "INFEASIBLE_IN_SCOPE", "reason": "NO_RECTANGLE_IN_PROFILE", "failed_level": f.level}
            x = model.NewIntVar(0, width - 1, ident + "_x")
            y = model.NewIntVar(0, length - 1, ident + "_y")
            w = model.NewIntVar(1, width, ident + "_w")
            h = model.NewIntVar(1, length, ident + "_h")
            ex = model.NewIntVar(1, width, ident + "_ex")
            ey = model.NewIntVar(1, length, ident + "_ey")
            model.AddAllowedAssignments([w, h], shapes)
            if group == "@core":
                cw, ch = int(envelope.core.width_m * 2), int(envelope.core.length_m * 2)
                cx = 0 if core_anchor == "WEST" else (width - cw) // 2
                cy = length - ch if core_anchor == "NORTH" else (length - ch) // 2
                model.Add(w == cw)
                model.Add(h == ch)
                model.Add(x == cx)
                model.Add(y == cy)
            ix.append(model.NewIntervalVar(x, w, ex, ident + "_ix"))
            iy.append(model.NewIntervalVar(y, h, ey, ident + "_iy"))
            if group in last_x:
                model.Add(last_x[group] <= x)
            last_x[group] = x
            variables[ident] = group, x, y, w, h
        model.AddNoOverlap2D(ix, iy)
        solver = cp_model.CpSolver()
        solver.parameters.num_search_workers = 1
        solver.parameters.random_seed = 0
        solver.parameters.max_time_in_seconds = seconds_per_floor
        status = solver.Solve(model)
        report["attempts"].append({"level": f.level, "solver_status": solver.StatusName(status)})
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return {**report, "status": "INFEASIBLE_IN_SCOPE" if status == cp_model.INFEASIBLE else solver.StatusName(status),
                    "reason": "FLOOR_PACKING_NOT_ACCEPTED", "failed_level": f.level}
        completed.append({"level": f.level, "zones": [
            {"id": ident, "group_id": group, **dict(zip(("x", "y", "w", "h"), (solver.Value(n) for n in (x, y, w, h)), strict=True))}
            for ident, (group, x, y, w, h) in variables.items()]})
    report["floors"] = completed
    checked = verify_zoning(program, allocation, envelope, report)
    report["verification"] = checked
    report["status"] = "ZONING_PASS" if checked["status"] == "PASS" else "INVALID"
    if report["status"] != "ZONING_PASS":
        report["floors"] = []
    return report
