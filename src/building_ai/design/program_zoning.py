"""H3 bounded rectangle realization from an independently accepted allocation."""
from time import monotonic

from building_ai.verification.program_check import verify_allocation
from building_ai.verification.zoning_check import verify_zoning


def expected_instances(program, allocation, level, envelope=None):
    row = next(r for r in allocation["floors"] if r["level"] == level)
    items = {f"{g.group_id}:{i+1}": (g.group_id, g.area_each_m2)
             for g in program.groups for i in range(row["counts"][g.group_id])}
    capacity = program.floors[level - 1]
    remaining = capacity.reserved_m2
    if envelope is not None and envelope.core is not None:
        core_area = envelope.core.width_m * envelope.core.length_m
        items["@core"] = ("@core", core_area)
        remaining -= core_area
    if remaining > 0:
        items["@reserve"] = ("@reserve", remaining)
    return items


def _require_contact(model, source, target, tag):
    """Enforce positive-length shared boundary in at least one direction."""
    _, x, y, w, h = source
    _, a, b, u, v = target
    choices = []
    for i, (edge, other, lo, hi, other_lo, other_hi) in enumerate((
        (x+w, a, y, y+h, b, b+v), (a+u, x, y, y+h, b, b+v),
        (y+h, b, x, x+w, a, a+u), (b+v, y, x, x+w, a, a+u),
    )):
        active = model.NewBoolVar(f"{tag}_{i}")
        model.Add(edge == other).OnlyEnforceIf(active)
        model.Add(lo + 1 <= other_hi).OnlyEnforceIf(active)
        model.Add(other_lo + 1 <= hi).OnlyEnforceIf(active)
        choices.append(active)
    return choices


def solve_zoning(program, allocation, envelope, *, core_anchor="CENTER", seconds_per_floor=1.0, deadline=None):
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
        if deadline is not None and monotonic() >= deadline:
            return {**report, "status": "UNKNOWN", "reason": "SEARCH_BUDGET_EXHAUSTED", "failed_level": f.level}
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
        for relation in program.relations:
            if relation.kind != "REQUIRES_ADJACENCY":
                continue
            sources = [(i, z) for i, z in variables.items() if z[0] == relation.source]
            targets = [(i, z) for i, z in variables.items() if z[0] == relation.target]
            for i, source in sources:
                choices = []
                for j, target in targets:
                    choices.extend(_require_contact(model, source, target, f"{relation.relation_id}_{i}_{j}"))
                model.AddBoolOr(choices)
        solver = cp_model.CpSolver()
        solver.parameters.num_search_workers = 1
        solver.parameters.random_seed = 0
        solver.parameters.max_time_in_seconds = seconds_per_floor if deadline is None else min(seconds_per_floor, max(0.001, deadline - monotonic()))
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


def _zone_signature(report):
    return tuple((f["level"], tuple(sorted((z["group_id"], z["x"], z["y"], z["w"], z["h"])
                                           for z in f["zones"]))) for f in report["floors"])


def search_zoning(program, allocation, envelope, *, deadline=None):
    """Bounded same-problem strategy exploration, not a general repair loop."""
    if envelope.core is None:
        return solve_zoning(program, allocation, envelope, deadline=deadline)
    deadline = monotonic() + 10.0 if deadline is None else deadline
    accepted, trace, signatures = [], [], set()
    first_failure = None
    for anchor in ("CENTER", "WEST", "NORTH"):
        if monotonic() >= deadline:
            trace.append({"anchor": anchor, "status": "NOT_RUN", "reason": "SEARCH_BUDGET_EXHAUSTED"})
            continue
        result = solve_zoning(program, allocation, envelope, core_anchor=anchor,
                              seconds_per_floor=0.75, deadline=deadline)
        attempt = {"anchor": anchor, "status": result["status"], "reason": result.get("reason")}
        if result["status"] == "ZONING_PASS":
            signature = _zone_signature(result)
            if signature in signatures:
                attempt["status"] = "VALID_REPEAT"
            else:
                signatures.add(signature)
                result["metrics"] = {"sum_zone_perimeter_m": sum(
                    z["w"] + z["h"] for f in result["floors"] for z in f["zones"]),
                    "scope": "rectangular_zone_boundary_length_only"}
                accepted.append(result)
        elif first_failure is None:
            first_failure = result
        trace.append(attempt)
    if not accepted:
        result = dict(first_failure or solve_zoning(program, allocation, envelope, deadline=deadline))
        if any(a["status"] in {"UNKNOWN", "NOT_RUN"} for a in trace):
            result.update(status="UNKNOWN", reason="SEARCH_BUDGET_EXHAUSTED")
        result.update(search_trace=trace, alternatives=[])
        return result
    accepted.sort(key=lambda r: (r["metrics"]["sum_zone_perimeter_m"], r["core_anchor"]))
    return {**accepted[0], "search_trace": trace, "alternatives": accepted}


def realize_with_backtracking(program, selected, alternatives, envelope):
    """Scoped H2 reallocation after failed H3, keeping the original program and envelope."""
    deadline = monotonic() + 10.0
    candidates = [selected]
    for alternative in alternatives:
        if (alternative["floors"] != selected["floors"]
                and verify_allocation(program, alternative)["status"] == "PASS"):
            candidates.append(alternative)
            break
    trace = []
    first = None
    for i, allocation in enumerate(candidates):
        if monotonic() >= deadline:
            break
        attempt_deadline = min(deadline, monotonic() + 5.0) if i == 0 and len(candidates) > 1 else deadline
        result = search_zoning(program, allocation, envelope, deadline=attempt_deadline)
        trace.append({"strategy": allocation.get("strategy"), "status": result["status"],
                      "reason": result.get("reason"), "allocation": allocation["floors"]})
        if first is None:
            first = result
        if result["status"] == "ZONING_PASS":
            return {**result, "allocation_strategy_used": allocation.get("strategy"),
                    "backtracking_status": "REALLOCATION_PASS" if i else "NOT_NEEDED", "allocation_trace": trace}
        if result["status"] not in {"UNKNOWN", "INFEASIBLE_IN_SCOPE"}:
            break
    # Failure of a bounded shortlist is not proof of global infeasibility.
    if first is None:
        first = {"problem_hash": program.digest(), "envelope": envelope.model_dump(mode="json"),
                 "floors": [], "architectural_plan": False, "reason": "SEARCH_BUDGET_EXHAUSTED", "status": "UNKNOWN"}
    if first["status"] in {"UNKNOWN", "INFEASIBLE_IN_SCOPE"} and (len(trace) < len(candidates) or any(a["status"] == "UNKNOWN" for a in trace)):
        first = {**first, "status": "UNKNOWN", "reason": "SEARCH_BUDGET_EXHAUSTED"}
    return {**first, "backtracking_status": "NO_ACCEPTED_REALIZATION",
            "allocation_trace": trace, "allocation_strategy_used": None,
            "failure_scope": "tested allocation and anchor shortlist only"}
