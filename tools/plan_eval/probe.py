"""Isolated capability probes. External planner code is never imported by the product."""

import argparse
import json
import os
import resource
import sys
import time
from itertools import combinations


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("engine", choices=["floorplan6", "floorplan6-house", "cpsat"])
    parser.add_argument("--upstream")
    args = parser.parse_args()
    if hasattr(os, "sched_setaffinity"):
        os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:2])
    start = time.monotonic()
    message = ""
    from shapely.geometry import Polygon, box

    if args.engine.startswith("floorplan6"):
        sys.path.insert(0, args.upstream)
        if args.engine == "floorplan6-house":
            from core.house_layout import generate_house

            result = generate_house(
                box(0, 0, 10, 8), (5.5, 0), num_storeys=1, time_limit_s=5
            )
            status, native_rooms = str(result.ok), result.parter_rooms
            message = result.message
        else:
            from core.boundary_analyzer import analyze_boundary
            from core.cpsat_solver import solve_cpsat
            from core.template_selector import load_all_templates

            template = next(t for t in load_all_templates() if t.id == "M3_standard")
            result = solve_cpsat(
                template, analyze_boundary(box(0, 0, 10, 8), (5.5, 0)), time_limit_s=5
            )
            status, native_rooms = result.status, result.rooms
        rooms = [
            {
                "id": r.spec.id,
                "area_m2": r.polygon.area,
                "polygon": list(r.polygon.exterior.coords),
            }
            for r in native_rooms
        ]
    else:
        # Independent public CP-SAT capability fixture, not a third-party planner implementation.
        from ortools.sat.python import cp_model

        m = cp_model.CpModel()
        north, south = m.NewIntVar(28, 36, "north"), m.NewIntVar(26, 34, "south")
        m.Add(north + south + 14 == 76)
        specs = [
            ("living", south, 20, 28, 30),
            ("kitchen", south, 8, 14, 24),
            ("bedroom_a", north, 10, 16, 28),
            ("bedroom_b", north, 10, 16, 28),
            ("bathroom", north, 4, 6, 16),
        ]
        widths = []
        for name, height, lo, hi, minimum in specs:
            width = m.NewIntVar(minimum, 96, name)
            area = m.NewIntVar(lo * 100, hi * 100, name + "area")
            m.AddMultiplicationEquality(area, [width, height])
            widths.append(width)
        m.Add(widths[0] + widths[1] + 1 == 96)
        m.Add(sum(widths[2:]) + 2 == 96)
        m.Add(widths[0] >= 58)
        solver = cp_model.CpSolver()
        solver.parameters.num_search_workers = 1
        solver.parameters.max_time_in_seconds = 5
        result = solver.Solve(m)
        status, rooms = solver.StatusName(result), []
        if result in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            yy = [
                2,
                2,
                solver.Value(south) + 16,
                solver.Value(south) + 16,
                solver.Value(south) + 16,
            ]
            xx = [
                2,
                solver.Value(widths[0]) + 3,
                2,
                solver.Value(widths[2]) + 3,
                solver.Value(widths[2]) + solver.Value(widths[3]) + 4,
            ]
            for i, (name, height, *_) in enumerate(specs):
                p = box(
                    xx[i] / 10,
                    yy[i] / 10,
                    (xx[i] + solver.Value(widths[i])) / 10,
                    (yy[i] + solver.Value(height)) / 10,
                )
                rooms.append(
                    {"id": name, "area_m2": p.area, "polygon": list(p.exterior.coords)}
                )
    polygons = [Polygon(r["polygon"]) for r in rooms]
    data = {
        "engine": args.engine,
        "native_status": status,
        "native_message": message,
        "rooms": rooms,
        "independent_valid_polygons": bool(polygons)
        and all(p.is_valid for p in polygons),
        "independent_inside_site": bool(polygons)
        and all(box(0, 0, 10, 8).covers(p) for p in polygons),
        "positive_overlaps": sum(
            a.intersection(b).area > 1e-8 for a, b in combinations(polygons, 2)
        ),
        "elapsed_seconds": time.monotonic() - start,
        "max_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "acceptance_note": "Capability benchmark only; native status is not MVP brief acceptance",
    }
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
