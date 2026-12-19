"""H0/H2 area-budget slice: bounded CP-SAT, not a floorplan generator."""

from building_ai.building_model.spatial_program import SpatialProgram


def solve_allocation(program: SpatialProgram, strategy: str = "BALANCED"):
    from ortools.sat.python import cp_model

    if strategy not in {"BALANCED", "GROUPED"}:
        raise ValueError("Unknown allocation strategy")
    model = cp_model.CpModel()
    floors, groups = program.floors, program.groups
    area = {g.group_id: int(g.area_each_m2 * 100) for g in groups}
    total = sum(area[g.group_id] * g.count for g in groups)
    assignment = {}
    presence = {}
    for g in groups:
        counts = []
        for f in floors:
            allowed = not g.allowed_levels or f.level in g.allowed_levels
            x = model.NewIntVar(0, g.count if allowed else 0, f"{g.group_id}_{f.level}")
            assignment[g.group_id, f.level] = x
            counts.append(x)
            used = model.NewBoolVar(f"used_{g.group_id}_{f.level}")
            model.Add(x >= used)
            model.Add(x <= g.count * used)
            presence[g.group_id, f.level] = used
        model.Add(sum(counts) == g.count)
    for relation in program.relations:
        for f in floors:
            a = presence[relation.source, f.level]
            b = presence[relation.target, f.level]
            if relation.kind in {"REQUIRES_SAME_LEVEL", "REQUIRES_ADJACENCY"}:
                model.Add(a <= b)
            else:
                model.Add(a + b <= 1)
    deviations = []
    capacity = {}
    for f in floors:
        cap = int((f.gross_limit_m2 - f.reserved_m2) * 100)
        used = sum(area[g.group_id] * assignment[g.group_id, f.level] for g in groups)
        model.Add(used <= cap)
        capacity[f.level] = cap
        # Exact scaled deviation from equal total usable-area allocation.
        dev = model.NewIntVar(0, len(floors) * max(cap, total), f"dev_{f.level}")
        model.AddAbsEquality(dev, len(floors) * used - total)
        deviations.append(dev)
    if program.gross_total_limit_m2 is not None:
        model.Add(total + sum(int(f.reserved_m2 * 100) for f in floors)
                  <= int(program.gross_total_limit_m2 * 100))
    model.Minimize(sum(deviations) if strategy == "BALANCED" else sum(presence.values()))
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 0
    solver.parameters.max_time_in_seconds = 2
    status = solver.Solve(model)
    outcome = solver.StatusName(status)
    report = {"problem_hash": program.digest(), "strategy": strategy, "solver_status": outcome,
              "scope": "area_budget_only", "geometry_status": "NOT_RUN", "regulatory_approval": False,
              "wall_time_seconds": solver.WallTime(), "floors": []}
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        report["status"] = "INFEASIBLE_IN_SCOPE" if status == cp_model.INFEASIBLE else outcome
        from building_ai.verification.program_check import capacity_conflicts

        report["capacity_conflicts"] = capacity_conflicts(program)
        report["diagnosis_scope"] = "Necessary arithmetic bounds only; absent conflict is not a proof of feasibility"
        return report
    report["floors"] = [
        {"level": f.level, "counts": {g.group_id: solver.Value(assignment[g.group_id, f.level])
                                      for g in groups}}
        for f in floors
    ]
    from building_ai.verification.program_check import verify_allocation

    checked = verify_allocation(program, report)
    report["verification"] = checked
    report["status"] = "ALLOCATION_PASS" if checked["status"] == "PASS" else "INVALID"
    if report["status"] != "ALLOCATION_PASS":
        report["floors"] = []
    return report
