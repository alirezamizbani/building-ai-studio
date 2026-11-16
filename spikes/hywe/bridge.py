"""SPIKE-HYWE-01: bounded subprocess bridge, isolated from public contracts."""

import argparse
import hashlib
import json
import os
import resource
import subprocess
import time
from decimal import Decimal
from pathlib import Path

PIN = "e7f394c50c3e924cd7d879ab2f0121c45bc03dd0"
HERE = Path(__file__).resolve().parent
SCALE = Decimal("0.5")  # Explicit experimental logical-grid mapping, not a HYWE SI claim.


def grid(metres):
    value = Decimal(str(metres)) / SCALE
    if not value.is_finite() or value != value.to_integral_value():
        raise ValueError("SI input must lie exactly on the 0.5 m experimental grid")
    return int(value)


def metres(value):
    return str(Decimal(value) * SCALE)


def scenarios():
    w, h = grid(10), grid(8)
    rect = f"Q=VRCCNE/L=0/X=0/W={w}/H={h}/E=10,8/T=3"
    courtyard = ",".join(str(grid(v)) for v in (4, 3, 6, 3, 6, 5, 4, 5, 4, 3))
    return [
        {"name": "rectangle", "site_m": ["10", "8"], "courtyard_m": None,
         "hywe": f"L0({rect})(1/12/Lobby)(1.1/28/Living)(1.2/20/Bedroom)(1.3/20/Service)"},
        {"name": "courtyard_multilevel", "site_m": ["10", "8"],
         "courtyard_m": ["4", "3", "6", "5"],
         "hywe": f"L0({rect.replace('E=10,8', 'E=4,8')}/O=0,0,0,16,20,16,20,0/I={courtyard})"
                 "(1/12/Entry)(1.1/28/Living)(1.2/20/Studio)(1.3/16/Service)"
                 "L1(Q=VRCCNE/L=3/X=0/E=1/T=3)"
                 "(1/32/UpperHall)(1.1/24/RoomA)(1.2/20/RoomB)"},
    ]


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def execute(command, folder, name, payload=None):
    start = time.monotonic()
    try:
        proc = subprocess.run(command, input=payload, text=True, capture_output=True,
                              timeout=120, check=False)
    except subprocess.TimeoutExpired as exc:
        (folder / f"{name}.stdout").write_bytes(exc.stdout or b"")
        (folder / f"{name}.stderr").write_bytes(exc.stderr or b"")
        save(folder / f"{name}.execution.json", {"command": command, "timeout_seconds": 120})
        raise
    (folder / f"{name}.stdout").write_text(proc.stdout)
    (folder / f"{name}.stderr").write_text(proc.stderr)
    save(folder / f"{name}.execution.json", {
        "command": command, "returncode": proc.returncode,
        "elapsed_seconds": round(time.monotonic() - start, 4),
    })
    if proc.returncode:
        raise RuntimeError(f"{name} failed; inspect saved stdout/stderr")
    return proc.stdout


def validate(raw, case):
    assert raw["engine"] == "Hywe.Core" and raw["upstream"] == PIN
    rooms = raw["rooms"]
    assert len(rooms) == (4 if case["name"] == "rectangle" else 7)
    ids = [r["id"] for r in rooms]
    assert len(ids) == len(set(ids))
    assert raw["elevations"] == ([0, 3] if len(rooms) == 4 else [0, 3, 6])
    perimeter_outside, cell_outside, courtyard_cells, shortfalls = [], [], [], []
    geometry = []
    entry_anchors = []
    occupied = set()
    for room in rooms:
        assert room["cellsGrid"] and len(room["perimeterGrid"]) >= 4
        assert room["perimeterGrid"][0] == room["perimeterGrid"][-1]
        level = room["baseGrid"][2]
        for p in room["cellsGrid"]:
            assert len(p) == 3 and all(type(v) is int for v in p)
            assert p[2] == level
            key = tuple(p)
            assert key not in occupied, "Overlapping occupied cells"
            occupied.add(key)
            x, y, _ = p
            if not (0 <= x < grid(10) and 0 <= y < grid(8)):
                cell_outside.append([room["id"], p])
            if case["courtyard_m"] and grid(4) <= x < grid(6) and grid(3) <= y < grid(5):
                courtyard_cells.append([room["id"], p])
        for point in room["cellsGrid"]:
            assert [grid(metres(v)) for v in point[:2]] == point[:2]
        if level > 0 and room["id"] == f"L{level}.1":
            previous = next(r for r in rooms if r["id"] == f"L{level - 1}.1")
            entry_anchors.append({"source": previous["id"], "target": room["id"],
                                  "same_xy": previous["baseGrid"][:2] == room["baseGrid"][:2],
                                  "basis": "Derived comparison of returned baseGrid and parsed E=1"})
        for x, y in room["perimeterGrid"]:
            if not (0 <= x <= grid(10) and 0 <= y <= grid(8)):
                perimeter_outside.append([room["id"], [x, y]])
        if len(room["cellsGrid"]) != room["reportedCellCount"]:
            shortfalls.append({"id": room["id"], "reported": room["reportedCellCount"],
                               "actual": len(room["cellsGrid"])})
        geometry.append({"id": room["id"], "level_index": level,
                         "z_m": str(raw["elevations"][level]),
                         "cells_xy_m": [[metres(p[0]), metres(p[1])] for p in room["cellsGrid"]],
                         "perimeter_xy_m": [[metres(v) for v in p] for p in room["perimeterGrid"]]})
    assert not cell_outside and not courtyard_cells
    for adjacency in raw["adjacency"]:
        matrix, names = adjacency["matrix"], adjacency["ids"]
        assert len(matrix) == len(names) and set(names) <= set(ids)
        for i, row in enumerate(matrix):
            assert len(row) == len(names) and not row[i]
            assert all(type(v) is bool for v in row)
            assert all(v == matrix[j][i] for j, v in enumerate(row))
    expected_outer = [[0, 0], [0, 16], [20, 16], [20, 0]]
    for bounds in raw["boundariesGrid"]:
        assert bounds[0] == expected_outer
        if case["courtyard_m"]:
            assert bounds[1] == [[8, 6], [12, 6], [12, 10], [8, 10], [8, 6]]
    return {
        "bridge_status": "PASS", "room_count": len(rooms),
        "cell_count": len(occupied), "cell_centres_inside_site": not cell_outside,
        "courtyard_cell_centres_excluded": not courtyard_cells,
        "perimeter_vertices_outside_site": perimeter_outside,
        "reported_cell_count_differences": shortfalls,
        "geometry_acceptance": "LIMITED" if perimeter_outside or shortfalls else "EXTRACTED",
        "units": {"logical_grid_unit_m": str(SCALE), "z": "elevations[level_index] in m"},
        "geometry_si": geometry,
        "entry_anchor_evidence": entry_anchors,
        "vertical_connection": "Entry reference only; no stair, opening or circulation verification",
        "limitations": ["Perimeters are upstream integer midpoint traces, not certified CAD polygons",
                        "Area inputs are relative integer weights; requested areas are not guaranteed",
                        "SI mapping is experimental; no Web renderer parity correction is applied"],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--dotnet", default="dotnet")
    parser.add_argument("--output", type=Path, default=HERE / "runs")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    revision = subprocess.check_output(["git", "-C", str(args.upstream), "rev-parse", "HEAD"], text=True).strip()
    if revision != PIN:
        raise ValueError(f"Wrong upstream revision: {revision}")
    if subprocess.check_output(["git", "-C", str(args.upstream), "status", "--porcelain"], text=True):
        raise ValueError("Upstream checkout must be unmodified")
    started = time.monotonic()
    try:
        for name, project in [("core", args.upstream / "src/Hywe.Core/Hywe.Core.fsproj"),
                              ("tree", args.upstream / "src/Hywe.Tree/Hywe.Tree.fsproj"),
                              ("runner", HERE / "Runner/Runner.fsproj")]:
            execute([args.dotnet, "build", str(project), "-c", "Release", "--nologo",
                     f"-p:HyweRoot={args.upstream.resolve()}", "-m:2"], args.output, f"build-{name}")
        results = []
        for case in scenarios():
            save(args.output / f"{case['name']}.input.json", case)
            payload = json.dumps({"hywe": case["hywe"]})
            outputs = [execute([args.dotnet, str(HERE / "Runner/bin/Release/net10.0/Runner.dll")],
                               args.output, f"{case['name']}.{i}", payload) for i in range(2)]
            assert outputs[0] == outputs[1], "Non-deterministic runner output"
            raw = json.loads(outputs[0])
            save(args.output / f"{case['name']}.raw.json", raw)
            checked = validate(raw, case)
            checked["repeat_identical"] = True
            checked["stdout_sha256"] = hashlib.sha256(outputs[0].encode()).hexdigest()
            save(args.output / f"{case['name']}.validated.json", checked)
            results.append({k: v for k, v in checked.items() if k != "geometry_si"})
        # Negative probe: W/H alone with an upper-level parent loses the upper boundary.
        probe = scenarios()[1].copy()
        probe["hywe"] = probe["hywe"].replace("/O=0,0,0,16,20,16,20,0", "")
        save(args.output / "implicit-boundary-probe.input.json", probe)
        probe_stdout = execute([args.dotnet, str(HERE / "Runner/bin/Release/net10.0/Runner.dll")],
                               args.output, "implicit-boundary-probe", json.dumps({"hywe": probe["hywe"]}))
        save(args.output / "implicit-boundary-probe.raw.json", json.loads(probe_stdout))
        save(args.output / "summary.json", {"status": "PASS", "upstream": revision, "scenarios": results})
        print(json.dumps({"status": "PASS", "output": str(args.output)}))
    finally:
        usage = resource.getrusage(resource.RUSAGE_CHILDREN)
        save(args.output / "resources.json", {
            "elapsed_seconds": round(time.monotonic() - started, 3),
            "child_user_seconds": usage.ru_utime, "child_system_seconds": usage.ru_stime,
            "child_max_rss_kib": usage.ru_maxrss, "cpu_count": os.cpu_count(),
            "note": "Linux child high-water RSS; not summed concurrent process memory or billing",
        })


if __name__ == "__main__":
    main()
