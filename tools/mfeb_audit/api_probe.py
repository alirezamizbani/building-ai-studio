"""Real loopback DXF upload → detailed plan job → file download, traced.

The runtime-only wrapper adds profiling to the existing confined worker launch;
no product geometry, status or verification is replaced. No LLM is requested.
"""

import argparse
import io
import json
import shutil
import sys
import threading
import time
from http.client import HTTPConnection
from pathlib import Path

import ezdxf
from independent_eval import AREA_EPS, evaluate, polygon, requirements_from_brief
from run_baseline import FIXTURES, HERE, digest, write
from shapely.geometry import Polygon
from trace_worker import Trace


def dxf_check(path, plan):
    doc = ezdxf.readfile(path)
    msp = doc.modelspace()
    layers = {"SITE": [polygon(plan["site_boundary"])],
              "ROOMS": [polygon(s["boundary"]) for s in plan["floor"]["spaces"]],
              "OPENINGS": [polygon(a["opening"]) for a in plan["floor"]["accesses"]]}
    matches = {}
    for layer, expected in layers.items():
        entities = list(msp.query(f'LWPOLYLINE[layer=="{layer}"]'))
        found = [Polygon(e.get_points("xy")) for e in entities if e.closed]
        ok = len(entities) == len(expected) == len(found)
        for p in expected:
            index = next((i for i, q in enumerate(found) if q.is_valid and p.symmetric_difference(q).area <= AREA_EPS), None)
            if index is None:
                ok = False
            else:
                found.pop(index)
        matches[layer] = ok and not found
    return {"status": "PASS" if doc.units == 6 and all(matches.values()) else "FAIL", "layers": matches,
            "scope": "local metre DXF site/room/opening polygons; not complete CAD validation"}


def probe(source, out):
    sys.path[:0] = [str(source), str(source / "src")]
    from gateway import plan_service
    from gateway.dxf_web_app import create_server

    trace = Trace(source)
    original = plan_service.PlanProcess
    launches = []

    def traced_launch(command, **kwargs):
        # Preserve the product's process confinement and actual CLI arguments.
        if command[1:3] != ["-m", "gateway.plan_worker"]:
            raise ValueError("unexpected worker command in detailed route")
        target = out / f"worker-trace-{len(launches)}.json"
        launches.append({"original_module": command[2], "trace": target.name})
        return original([command[0], str(HERE / "trace_worker.py"), str(target), *command[3:]], **kwargs)

    exchanges = []
    plan_service.PlanProcess = traced_launch
    threading.setprofile(trace.profile)
    sys.setprofile(trace.profile)
    try:
        with create_server(0, plan_studio=True) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                def request(method, path, *, data=None, headers=None, expected=200):
                    conn = HTTPConnection("127.0.0.1", server.server_port, timeout=30)
                    try:
                        conn.request(method, path, body=data, headers=headers or {})
                        resp = conn.getresponse()
                        body = resp.read()
                        exchanges.append({"method": method, "path": path, "status": resp.status, "bytes": len(body)})
                        if resp.status != expected:
                            (out / "http-error.txt").write_bytes(body)
                            raise RuntimeError(f"HTTP {resp.status} at {path}, expected {expected}")
                        return body
                    finally:
                        conn.close()

                (out / "studio.html").write_bytes(request("GET", "/plan/"))
                (out / "studio.js").write_bytes(request("GET", "/plan/app.js"))
                csrf = json.loads(request("GET", "/session"))["csrf"]
                headers = {"Origin": f"http://127.0.0.1:{server.server_port}", "X-CSRF-Token": csrf}
                doc = ezdxf.new()
                doc.units = 6
                doc.modelspace().add_lwpolyline([(100, 200), (110, 200), (110, 208), (100, 208)], close=True)
                stream = io.StringIO()
                doc.write(stream)
                raw = stream.getvalue().encode()
                (out / "site.dxf").write_bytes(raw)
                upload = json.loads(request("POST", "/plan/inputs", data=raw, headers={**headers,
                    "Content-Type": "application/octet-stream", "X-Input-Filename": b"site.dxf".hex()}))
                write(out / "upload.json", upload)
                brief = json.loads((FIXTURES / "brief.json").read_bytes())
                req = requirements_from_brief(brief)
                req["windows_required"] = False
                write(out / "requirements.json", req)
                brief["site_ref"] = upload["site_candidate"]["site_ref"]
                write(out / "submitted.json", brief)
                start = json.loads(request("POST", "/plan/jobs", data=json.dumps(brief),
                                          headers={**headers, "Content-Type": "application/json"}, expected=202))
                deadline = time.monotonic() + 70
                ident = start["id"]
                while True:
                    job = json.loads(request("GET", f"/plan/jobs/{ident}"))
                    if job["state"] not in {"QUEUED", "RUNNING"} or time.monotonic() >= deadline:
                        break
                    time.sleep(.15)
                write(out / "job.json", job)
                if job["state"] != "COMPLETED":
                    raise RuntimeError(f"job did not complete: {job['state']}")
                if job["site_binding"]["source_sha256"] != digest(out / "site.dxf"):
                    raise ValueError("source hash mismatch")
                results = []
                for option in job["options"]:
                    name = f"option-{option['option']}"
                    path = out / name
                    path.mkdir()
                    for file in ("model.json", "plan.svg", "plan.dxf"):
                        (path / file).write_bytes(request("GET", f"/plan/jobs/{ident}/files/{name}/{file}"))
                    plan = json.loads((path / "model.json").read_bytes())
                    results.append({"option": name, "geometry": evaluate(plan, req), "dxf": dxf_check(path / "plan.dxf", plan)})
                shutil.copytree(server.plan_service.root / ident, out / "raw-worker")
                status = "PASS" if results and all(r["geometry"]["status"] == r["dxf"]["status"] == "PASS" for r in results) else "FAIL"
                write(out / "API-RESULT.json", {"status": status, "results": results, "source_sha256": digest(out / "site.dxf"),
                                                "llm": "not requested", "browser_click": "NOT_TESTED", "dwg": "NOT_TESTED"})
                return status == "PASS"
            finally:
                server.shutdown()
                thread.join()
    finally:
        sys.setprofile(None)
        threading.setprofile(None)
        plan_service.PlanProcess = original
        write(out / "API-TRACE.json", {"calls": trace.records(), "launches": launches, "http": exchanges,
                                     "instrumentation": "actual API; confined subprocess command wrapped only for tracing"})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    return 0 if probe(args.source.resolve(), out) else 1


if __name__ == "__main__":
    raise SystemExit(main())
