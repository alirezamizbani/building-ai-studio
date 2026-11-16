"""Fresh headless evidence, native Web geometry comparison and bounded reconstruction."""

import argparse
import hashlib
import json
import resource
import time
from pathlib import Path

import shapely
from shapely.geometry import shape

from spikes.hywe.bridge import PIN, execute, save, scenarios
from spikes.hywe_geometry.audit import audit, trace_audit
from spikes.hywe_geometry.geometry import VR_NEIGHBOURS, owned_graph, reconstruct
from spikes.hywe_geometry.native import strict_native_repair

HERE = Path(__file__).resolve().parent


def prepare_web(upstream):
    """Compile the exact pure geometry tail from upstream; do not reimplement the renderer."""
    source = (upstream / "src/Hywe.Web/Rendering/Graphics.fs").read_text()
    marker = "let (|SvgCollinear|SvgTurning|)"
    tail = source[source.index(marker):]
    generated = HERE / "Runner/obj"
    generated.mkdir(parents=True, exist_ok=True)
    (generated / "WebGeometry.fs").write_text("module WebGeometry\nopen Hywe.Core\n\n" + tail)
    (generated / "Hywe-LICENSE").write_text((upstream / "LICENSE").read_text())
    return {"source": "src/Hywe.Web/Rendering/Graphics.fs", "sha256": hashlib.sha256(source.encode()).hexdigest(),
            "method": "Compile exact pure geometry tail beginning at SvgCollinear; no browser or Bolero required"}


def svg(collection, raw, case, native):
    # SVG presentation is separate from metric coordinates (Y flip for a Z-up CAD plane).
    colours = ["#2563eb", "#f59e0b", "#10b981", "#a855f7"]
    levels = sorted({r["baseGrid"][2] for r in raw["rooms"]})
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1620 {len(levels)*360+70}">',
             '<rect width="100%" height="100%" fill="#f8fafc"/>',
             '<text x="20" y="25" font-family="sans-serif" font-size="16">SPIKE-HYWE-02 | UNSUITABLE as standalone plan engine | native repair REJECTED | cell model is diagnostic only</text>']
    for level in levels:
        for col, title in enumerate(("Core integer outline", "Actual HYWE Web outline", "Native repair: REJECTED", "Cell model: diagnostic only")):
            ox, oy = 35 + 400 * col, 90 + level * 360
            parts.append(f'<text x="{ox}" y="{oy-20}" font-family="sans-serif" font-size="14">L{level}: {title}</text>')
            parts.append(f'<g transform="translate({ox} {oy+250}) scale(30 -30)">')
            if col < 2:
                key = "perimeterGrid" if col == 0 else "webPerimeterGrid"
                for i, room in enumerate(r for r in raw["rooms"] if r["baseGrid"][2] == level):
                    points = " ".join(f"{x*0.5},{y*0.5}" for x, y in room[key])
                    parts.append(f'<polygon points="{points}" fill="{colours[i%4]}" fill-opacity="0.3" stroke="{colours[i%4]}" stroke-width="0.04"/>')
            else:
                for i, feature in enumerate(f for f in (native if col == 2 else collection)["features"] if f["properties"]["level_index"] == level):
                    geo = feature["geometry"]
                    polygons = [geo["coordinates"]] if geo["type"] == "Polygon" else geo["coordinates"]
                    paths = []
                    for polygon in polygons:
                        for ring in polygon:
                            paths.append("M " + " L ".join(f"{x},{y}" for x, y in ring) + " Z")
                    path = " ".join(paths)
                    parts.append(f'<path d="{path}" fill="{colours[i%4]}" fill-rule="evenodd" fill-opacity="0.35" stroke="{colours[i%4]}" stroke-width="0.04"/>')
            parts.append('<rect x="0" y="0" width="10" height="8" fill="none" stroke="#0f172a" stroke-width="0.08"/>')
            if case["courtyard_m"]:
                parts.append('<rect x="4" y="3" width="2" height="2" fill="none" stroke="#dc2626" stroke-width="0.08"/>')
            parts.append('</g>')
            for i, room in enumerate(r for r in raw["rooms"] if r["baseGrid"][2] == level):
                label = room["id"]  # Stable IDs cannot inject arbitrary SVG markup.
                colour = colours[i % 4]
                parts.append(f'<text x="{ox+i*90}" y="{oy+285}" fill="{colour}" font-family="sans-serif" font-size="11">{label}</text>')
    parts.append('</svg>')
    return "\n".join(parts) + "\n"


def diagnostics(raw, case):
    owners = {tuple(p): r["id"] for r in raw["rooms"] for p in r["cellsGrid"]}
    records = []
    nodes = {n["id"]: n for n in raw["requestedNodes"]}
    for room in raw["rooms"]:
        n = nodes[room["id"]]
        level = room["baseGrid"][2]
        valid = {(x, y, level) for y in range(0, 16, 2) for x in range((y // 2) % 2, 20, 2)
                 if not case["courtyard_m"] or not (8 <= x < 12 and 6 <= y < 10)}
        occupied = {tuple(p) for other in raw["rooms"] for p in other["cellsGrid"] if p[2] == level}
        own = {tuple(p) for p in room["cellsGrid"]}
        free, visited, stack = valid - occupied, set(own), list(own)
        while stack:
            x, y, z = stack.pop()
            for dx, dy in VR_NEIGHBOURS:
                point = (x + dx, y + dy, z)
                if point in free and point not in visited:
                    visited.add(point)
                    stack.append(point)
        records.append({"id": room["id"], "unassigned_legal_centres_on_level": len(free),
                        "unassigned_centres_reachable_without_crossing_another_room": len(visited - own), "requested_weight": n["weight"],
                        "scaled_target_cells": round(n["weight"] * raw["ratios"][level]),
                        "reported_size": room["reportedCellCount"], "owned_hxls_count": len(room["cellsGrid"]),
                        "base_owner": owners.get(tuple(room["baseGrid"])),
                        "base_in_own_hxls": room["baseGrid"] in room["cellsGrid"]})
    return records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--dotnet", default="dotnet")
    parser.add_argument("--output", type=Path, default=HERE / "runs")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    revision = execute(["git", "-C", str(args.upstream), "rev-parse", "HEAD"], args.output, "upstream-revision").strip()
    if revision != PIN:
        raise ValueError("Wrong upstream revision")
    if execute(["git", "-C", str(args.upstream), "status", "--porcelain"], args.output, "upstream-clean").strip():
        raise ValueError("Modified upstream source")
    start = time.monotonic()
    provenance = prepare_web(args.upstream)
    execute([args.dotnet, "build", str(HERE / "Runner/Runner.fsproj"), "-c", "Release", "--nologo",
             f"-p:HyweRoot={args.upstream.resolve()}", "-m:2"], args.output, "build")
    command = [args.dotnet, str(HERE / "Runner/bin/Release/net10.0/Runner.dll")]
    results = []
    for case in scenarios():
        name = case["name"]
        save(args.output / f"{name}.input.json", case)
        outputs = [execute(command, args.output, f"{name}.{i}", json.dumps({"hywe": case["hywe"]})) for i in range(2)]
        assert outputs[0] == outputs[1]
        raw = json.loads(outputs[0])
        save(args.output / f"{name}.raw.json", raw)
        baseline = json.loads((HERE.parent / f"hywe/evidence/{name}.raw.json").read_text())
        for old, fresh in zip(baseline["rooms"], raw["rooms"], strict=True):
            assert old == {key: fresh[key] for key in old}, "SPIKE-01 Core output changed"
        for key in ("boundariesGrid", "elevations", "ratios", "adjacency"):
            assert baseline[key] == raw[key], "SPIKE-01 Core output changed"
        first, second = reconstruct(raw, case), reconstruct(raw, case)
        core_edges = set()
        for group in raw["adjacency"]:
            for i, row in enumerate(group["matrix"]):
                for j, adjacent in enumerate(row):
                    if adjacent:
                        core_edges.add(tuple(sorted((group["ids"][i], group["ids"][j]))))
        assert core_edges == set(owned_graph(raw["rooms"]))
        assert core_edges == {tuple(e) for e in first["polygon_graph_after"]}
        assert json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)
        checked = audit(first, case, raw)
        assert checked["topology_and_accounting_pass"], checked["errors"]
        assert first["candidate_gate"] == "MODEL_CHECKS_PASS"
        native = strict_native_repair(raw, case)
        assert json.dumps(native, sort_keys=True) == json.dumps(strict_native_repair(raw, case), sort_keys=True)
        assert native["candidate_gate"] == "REJECTED" and native["monotone_repair_impossibility_witnesses"]
        source_shapes = {f["properties"]["id"]: f["properties"]["source_svg_fill_geometry"] for f in native["features"]}
        metric_comparison = {f["properties"]["id"]: {
            "diagnostic_cell_model_area_outside_native_svg_fill_m2":
                shape(f["geometry"]).difference(shape(source_shapes[f["properties"]["id"]])).area,
            "accepted_as_native_repair": False,
        } for f in first["features"]}
        save(args.output / f"{name}.geometry.json", first)
        save(args.output / f"{name}.native-repair.geometry.json", native)
        (args.output / f"{name}.comparison.svg").write_text(svg(first, raw, case, native))
        before = {"core": trace_audit(raw, case, "perimeterGrid"),
                  "web": trace_audit(raw, case, "webPerimeterGrid")}
        report = {"decision": "UNSUITABLE", "before": before, "after_diagnostic_cell_model": checked,
                  "strict_native_repair": {k: v for k, v in native.items() if k != "features"},
                  "metric_comparison": metric_comparison, "count_diagnostics": diagnostics(raw, case), "boundary_probe": raw["boundaryProbe"],
                  "count_probes": raw["countProbes"], "repeat_identical": True,
                  "core_and_owned_and_reconstructed_contacts_identical": True,
                  "spike01_core_output_unchanged": True,
                  "native_stdout_sha256": hashlib.sha256(outputs[0].encode()).hexdigest(),
                  "geometry_sha256": hashlib.sha256(json.dumps(first, sort_keys=True).encode()).hexdigest()}
        save(args.output / f"{name}.comparison.json", report)
        results.append({"name": name, "decision": "UNSUITABLE", "after_diagnostic_cell_model": checked, "strict_native_repair_gate": native["candidate_gate"]})
    implicit = scenarios()[1]
    implicit["hywe"] = implicit["hywe"].replace("/O=0,0,0,16,20,16,20,0", "")
    probe = execute(command, args.output, "implicit-upper-boundary", json.dumps({"hywe": implicit["hywe"]}))
    save(args.output / "implicit-upper-boundary.raw.json", json.loads(probe))
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    save(args.output / "resources.json", {"elapsed_seconds": time.monotonic() - start,
                                         "child_user_seconds": usage.ru_utime,
                                         "child_system_seconds": usage.ru_stime,
                                         "child_max_rss_kib": usage.ru_maxrss,
                                         "note": "Linux child high-water RSS, excludes persistent build servers and setup; not workflow billing"})
    save(args.output / "summary.json", {"mission": "SPIKE-HYWE-02", "decision": "UNSUITABLE", "upstream": revision,
                                       "web_source": provenance, "shapely": shapely.__version__,
                                       "geos": shapely.geos_version_string,
                                       "decision_scope": "Pinned HYWE as a standalone architectural plan engine under area-monotone repair constraints", "scenarios": results,
                                       "elapsed_seconds": time.monotonic() - start})
    print(json.dumps({"decision": "UNSUITABLE", "evidence": str(args.output)}))


if __name__ == "__main__":
    main()
