"""Actual loopback API/solver/download and resource enforcement acceptance."""

import json
import os
import signal
import subprocess
import sys
import threading
import time
from decimal import Decimal
from http.client import HTTPConnection
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True, scope="module")
def dependencies():
    pytest.importorskip("ortools", reason="Planner acceptance requires --extra plan")
    pytest.importorskip("shapely")


@pytest.fixture
def server(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT))
    from gateway.dxf_web_app import create_server

    with create_server(0, plan_studio=True) as instance:
        thread = threading.Thread(target=instance.serve_forever, daemon=True)
        thread.start()
        try:
            yield instance
        finally:
            if os.environ.get("STUDIO_TEST_EVIDENCE"):
                import shutil
                from uuid import uuid4

                destination = Path(os.environ["STUDIO_TEST_EVIDENCE"]) / uuid4().hex
                shutil.copytree(instance.plan_service.root, destination)
            instance.shutdown()
            thread.join()


def request(server, method, path, data=None, headers=None):
    c = HTTPConnection("127.0.0.1", server.server_port, timeout=25)
    try:
        c.request(method, path, body=data, headers=headers or {})
        r = c.getresponse()
        return r.status, dict(r.getheaders()), r.read()
    finally:
        c.close()


def payload(server):
    return json.loads(request(server, "GET", "/plan/brief")[2])["brief"]


def headers(server):
    token = json.loads(request(server, "GET", "/session")[2])["csrf"]
    return {
        "Origin": f"http://127.0.0.1:{server.server_port}",
        "X-CSRF-Token": token,
        "Content-Type": "application/json",
    }


def submit(server, brief):
    status, _, data = request(
        server, "POST", "/plan/jobs", json.dumps(brief), headers(server)
    )
    return status, json.loads(data)


def terminal(server, ident):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        status, _, raw = request(server, "GET", f"/plan/jobs/{ident}")
        assert status == 200
        job = json.loads(raw)
        if job["state"] not in {"QUEUED", "RUNNING"}:
            return job
        time.sleep(0.02)
    pytest.fail("Job failed to become terminal within test budget")


def test_existing_dxf_and_new_page_remain_same_gateway(server):
    assert server.server_address[0] == "127.0.0.1"
    assert b"/plan/" in request(server, "GET", "/")[2]
    for path in ("/plan/", "/plan/app.js", "/plan/style.css", "/app.js", "/style.css"):
        status, h, body = request(server, "GET", path)
        assert status == 200 and body
        assert "Access-Control-Allow-Origin" not in h
        assert h["Cross-Origin-Resource-Policy"] == "same-origin"
    assert request(server, "GET", "/plan/brief")[0] == 200
    assert request(server, "GET", "/plan/?utm_source=chatgpt.com")[0] == 200
    assert request(server, "GET", "/?utm_source=chatgpt.com")[0] == 200
    assert request(server, "GET", "/plan/brief?unexpected=1")[0] == 404


def test_actual_api_solver_models_all_downloads_and_version_views(server, tmp_path):
    from building_ai.building_model.brief import PlanBrief
    from building_ai.building_model.plan import BuildingPlan
    from building_ai.verification.plan_check import verify_plan
    from building_ai.verification.plan_dxf import verify_dxf

    brief = payload(server)
    status, start = submit(server, brief)
    assert status == 202 and start["state"] == "QUEUED"
    job = terminal(server, start["id"])
    assert job["state"] == "COMPLETED", json.dumps(job, ensure_ascii=False)
    assert job["transitions"] == ["QUEUED", "RUNNING", "COMPLETED"]
    from building_ai.contracts.jobs import JobRecord

    record = JobRecord.model_validate(job["job_record"])
    assert record.status == "COMPLETED" and record.max_model_calls == 0
    assert record.job_id.replace("-", "") == job["id"]
    assert job["result"]["status"] == "LOCAL_GEOMETRY_PASS"
    assert job["publication"]["status"] == "PASS"
    assert job["publication"]["accepted_count"] == 3
    assert job["publication"]["problem_hash"] == job["result"]["strategy"]["problem_hash"]
    assert len(job["options"]) == 3
    assert job["result"]["three_options_acceptance"] == "PASS"
    limits = job["limits"]
    assert limits["cpu_seconds"] == 45 and limits["solver_workers"] == 1
    if limits.get("mechanism") == "Windows Job Object":
        assert limits["job_memory_bytes"] == 4 * 1024**3
        assert limits["kill_on_job_close"] is True
        assert limits["address_space_bytes"] is None and limits["file_bytes"] is None
        usage = job["process_usage"]
        assert 0 < usage["peak_job_commit_bytes"] <= 4 * 1024**3
        assert usage["total_processes"] >= 1
    else:
        assert limits["address_space_bytes"] == 4 * 1024**3
        assert limits["file_bytes"] == 2 * 1024**2
    for option in job["options"]:
        assert len(option["rooms"]) == 6
        assert option["spatial_snapshot"]["scope"] == "detailed_single_floor"
        assert len(option["spatial_snapshot"]["levels"][0]["spaces"]) == 6
        downloaded = {}
        for name in option["files"]:
            code, _, body = request(
                server, "GET", f"/plan/jobs/{job['id']}/files/{name}"
            )
            assert code == 200
            downloaded[Path(name).name] = body
        model = BuildingPlan.model_validate_json(downloaded["model.json"])
        assert (
            verify_plan(model, PlanBrief.model_validate(brief))["status"]
            == "GEOMETRY_PASS"
        )
        cad = tmp_path / f"option-{option['option']}.dxf"
        cad.write_bytes(downloaded["plan.dxf"])
        assert verify_dxf(model, cad)["status"] == "DXF_PASS"
        assert [str(s.area_m2()) for s in model.floor.spaces] == [
            r["area_m2"] for r in option["rooms"]
        ]
    assert job["history"]["status"] == "DEFERRED"
    no_source_path = f"/plan/jobs/{job['id']}/files/option-1/plan-source-xy.dxf"
    assert request(server, "GET", no_source_path)[0] == 404
    assert job["result"]["undo_acceptance"] == "DEFERRED"
    assert job["result"]["acceptance_demo"] is False
    assert request(server, "GET", f"/plan/jobs/{job['id']}/files/version-2/model.json")[0] == 404
    assert job["interactive_undo"] == "DEFERRED"
    for bad in (
        "../../brief.json",
        "option-1/../model.json",
        "%2e%2e/secret",
        "stderr.log",
    ):
        assert request(server, "GET", f"/plan/jobs/{job['id']}/files/{bad}")[0] == 404
    assert (
        request(server, "POST", f"/plan/jobs/{job['id']}/undo", b"{}", headers(server))[
            0
        ]
        == 404
    )


@pytest.mark.parametrize("outcome", ["UNKNOWN", "INFEASIBLE"])
def test_native_no_solution_never_exposes_fake_views(server, outcome):
    b = payload(server)
    if outcome == "UNKNOWN":
        b["solve_seconds_per_family"] = 1e-9
    else:
        b["spaces"][0].update(
            min_area_m2="100", target_area_m2="100", max_area_m2="100"
        )
    status, start = submit(server, b)
    assert status == 202
    job = terminal(server, start["id"])
    assert job["state"] == "NO_SOLUTION" and job["options"] == []
    assert job["result"]["status"] == outcome
    assert (
        request(server, "GET", f"/plan/jobs/{job['id']}/files/option-1/plan.svg")[0]
        == 404
    )


@pytest.mark.parametrize("kind", ["dimensions", "grid", "budget", "areas"])
def test_invalid_brief_rejected_before_job_creation(server, kind):
    b = payload(server)
    if kind == "dimensions":
        b["project"]["site"]["width_m"] = "0"
    if kind == "grid":
        b["grid_m"] = "0.2"
    if kind == "budget":
        b["solve_seconds_per_family"] = 6
    if kind == "areas":
        b["spaces"][0]["target_area_m2"] = "99"
    assert submit(server, b)[0] == 400
    assert server.plan_service.jobs == {}


@pytest.mark.parametrize(
    ("key", "value", "code"),
    [
        ("Host", "localhost", 403),
        ("Origin", "https://external.test", 403),
        ("X-CSRF-Token", "wrong", 403),
        ("Content-Type", "text/plain", 415),
        ("Content-Length", "65537", 413),
        ("Transfer-Encoding", "chunked", 400),
    ],
)
def test_boundary_security(server, key, value, code):
    h = headers(server)
    h[key] = value
    assert request(server, "POST", "/plan/jobs", b"{}", h)[0] == code
    assert server.plan_service.jobs == {}


def test_malformed_json_and_disabled_optional_routes(server):
    assert request(server, "POST", "/plan/jobs", b"[", headers(server))[0] == 400
    from gateway.dxf_web_app import create_server

    with create_server(0) as base:
        t = threading.Thread(target=base.serve_forever, daemon=True)
        t.start()
        try:
            assert request(base, "GET", "/plan/")[0] == 404
        finally:
            base.shutdown()
            t.join()


def test_single_job_slot_and_session_quota(server, monkeypatch):
    service = server.plan_service
    release = threading.Event()
    monkeypatch.setattr(service, "_execute", lambda ident: release.wait(3))
    try:
        assert submit(server, payload(server))[0] == 202
        assert submit(server, payload(server))[0] == 409
    finally:
        release.set()
        service.thread.join()
    with service.lock:
        service.active = None
        service.jobs = {str(i): {"state": "FAILED"} for i in range(8)}
    assert submit(server, payload(server))[0] == 429


def test_wall_timeout_kills_and_reaps_actual_child(server, monkeypatch):
    from gateway import plan_service

    monkeypatch.setattr(plan_service, "WALL_SECONDS", 0.001)
    original = plan_service.subprocess.Popen
    processes = []

    def spawn(*args, **kwargs):
        p = original(*args, **kwargs)
        processes.append(p)
        return p

    monkeypatch.setattr(plan_service.subprocess, "Popen", spawn)
    status, start = submit(server, payload(server))
    assert status == 202
    job = terminal(server, start["id"])
    assert job["state"] == "FAILED" and job["options"] == []
    assert job["error"] and processes[0].poll() is not None
    if os.name == "posix":
        with pytest.raises(ProcessLookupError):
            os.kill(processes[0].pid, 0)


@pytest.mark.parametrize("kind", ["memory", "file", "cpu"])
def test_real_os_resource_enforcement(kind, tmp_path):
    scripts = {
        "memory": "\ntry: bytearray(6*1024**3)\nexcept MemoryError: print('ENFORCED')",
        "file": f"\ntry: open({str(tmp_path / 'limit.bin')!r},'wb').write(b'x'*(3*1024**2))\nexcept OSError as e: assert e.errno == 27; print('ENFORCED')",
        "cpu": "\nimport resource\nresource.setrlimit(resource.RLIMIT_CPU,(1,1))\nwhile True: pass",
    }
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "from gateway.plan_worker import apply_limits; apply_limits()"
            + scripts[kind],
        ],
        cwd=ROOT,
        capture_output=True,
        check=False,
        timeout=8,
    )
    if kind == "cpu":
        assert result.returncode in {-signal.SIGKILL, -signal.SIGXCPU}
    else:
        assert b"ENFORCED" in result.stdout and result.returncode == 0
    if kind == "file":
        assert (tmp_path / "limit.bin").stat().st_size <= 2 * 1024**2


def test_changed_dimensions_are_solved_not_fixed_example_data(server):
    from building_ai.building_model.plan import BuildingPlan

    b = payload(server)
    b["project"]["site"]["width_m"] = "11"
    code, start = submit(server, b)
    assert code == 202
    job = terminal(server, start["id"])
    assert job["state"] == "COMPLETED" and job["options"], job
    option = job["options"][0]["option"]
    status, _, raw = request(
        server, "GET", f"/plan/jobs/{job['id']}/files/option-{option}/model.json"
    )
    assert status == 200
    model = BuildingPlan.model_validate_json(raw)
    assert str(model.project.site.width_m) == "11"
    assert max(v.x for v in model.site_boundary.polygon.vertices) == 11
    executed = json.loads(
        request(server, "GET", f"/plan/jobs/{job['id']}/files/brief.json")[2]
    )
    assert executed["project"]["site"]["width_m"] == "11"


def test_failed_confinement_is_terminal_without_unrestricted_retry(server, monkeypatch):
    from gateway import plan_service
    from gateway.plan_process import ConfinementError

    attempts = []

    def denied(*args, **kwargs):
        attempts.append(args[0])
        raise ConfinementError("controlled native confinement denial")

    monkeypatch.setattr(plan_service, "PlanProcess", denied)
    code, start = submit(server, payload(server))
    assert code == 202
    job = terminal(server, start["id"])
    assert job["state"] == "FAILED" and job["options"] == []
    assert "محدودسازی ایمن" in job["error"]
    assert len(attempts) == 1
    service = server.plan_service
    service.thread.join(timeout=2)
    assert service.active is None
    assert not list(service.root.rglob("model.json"))


def test_universal_input_validated_brief_and_pending_formats(server):
    assert request(server, "GET", "/plan/inputs/catalog")[0] == 200
    raw = (ROOT / "fixtures/plan_mvp/brief.json").read_bytes()
    h = headers(server)
    h["Content-Type"] = "application/octet-stream"
    h["X-Input-Filename"] = b"brief.json".hex()
    status, _, body = request(server, "POST", "/plan/inputs", raw, h)
    assert status == 200
    result = json.loads(body)
    assert result["status"] == "BRIEF_READY"
    assert result["brief"]["project"]["site"]["width_m"] == "10"
    assert len(result["source"]["sha256"]) == 64
    h["X-Input-Filename"] = b"sample.pdf".hex()
    status, _, body = request(server, "POST", "/plan/inputs", b"%PDF-1.7", h)
    assert status == 200 and json.loads(body)["status"] == "ADAPTER_REQUIRED"
    h["X-Input-Filename"] = b"../bad.txt".hex()
    assert request(server, "POST", "/plan/inputs", b"text", h)[0] == 400
    h["X-Input-Filename"] = b"notes.txt".hex()
    status, _, body = request(server, "POST", "/plan/inputs", b"explicit notes", h)
    assert status == 200 and json.loads(body)["evidence"]["text_preview"] == "explicit notes"
    h["X-CSRF-Token"] = "wrong"
    assert request(server, "POST", "/plan/inputs", b"text", h)[0] == 403

@pytest.mark.parametrize(("width", "factor", "units"), [(10, 1, 6), (10, 100, 5), (11, 1000, 4)])
def test_bound_site_rejects_mismatch_and_keeps_cad_provenance(server, tmp_path, monkeypatch, width, factor, units):
    import io

    import ezdxf
    from shapely.geometry import Polygon

    from building_ai.building_model.plan import BuildingPlan
    from building_ai.verification.plan_dxf import verify_dxf

    doc = ezdxf.new()
    doc.units = units
    x, y = 100 * factor, 200 * factor
    right, top = x + width * factor, y + 8 * factor
    site_points = [(x, y), (right, y), (right, top), (x, top)]
    doc.modelspace().add_lwpolyline(site_points, close=True)
    doc.modelspace().add_line((x + factor, y + factor), (x + 2 * factor, y + factor))
    stream = io.StringIO()
    doc.write(stream)
    h = headers(server)
    h.update({"Content-Type": "application/octet-stream", "X-Input-Filename": b"site.dxf".hex()})
    status, _, raw = request(server, "POST", "/plan/inputs", stream.getvalue().encode(), h)
    assert status == 200
    report = json.loads(raw)
    candidate = report["site_candidate"]
    data = payload(server)
    data["floor_elevation_m"] = "1.25"
    data["site_ref"] = candidate["site_ref"]
    data["project"]["site"]["width_m"] = str(width + 1)
    assert submit(server, data)[0] == 400
    data["project"]["site"]["width_m"] = str(width)
    data["site_ref"] = "invented"
    assert submit(server, data)[0] == 400
    data["site_ref"] = candidate["site_ref"]
    code, start = submit(server, data)
    assert code == 202
    job = terminal(server, start["id"])
    assert job["state"] == "COMPLETED"
    assert job["site_binding"]["source_sha256"] == report["source"]["sha256"]
    assert job["site_binding"]["orientation"] == "NORTH_POSITIVE_Y"
    assert job["publication"]["status"] == "PASS"
    assert [Decimal(v) for v in job["site_binding"]["origin_raw"]] == [x, y]
    assert Decimal(job["site_binding"]["scale_to_m"]) == Decimal(1) / factor
    option_url = f"/plan/jobs/{job['id']}/files/option-{job['options'][0]['option']}"
    model_status, _, model_raw = request(server, "GET", option_url + "/model.json")
    cad_status, _, cad_raw = request(server, "GET", option_url + "/plan.dxf")
    assert model_status == cad_status == 200
    model = BuildingPlan.model_validate_json(model_raw)
    assert model.project.name == "Design from site.dxf"
    assert str(model.project.project_id) != data["project"]["project_id"]
    cad_path = tmp_path / "plan.dxf"
    cad_path.write_bytes(cad_raw)
    assert verify_dxf(model, cad_path)["status"] == "DXF_PASS"

    # Check the downloaded bytes directly, not the canonical model transformed below.
    exported = ezdxf.readfile(cad_path)
    assert exported.units == 6  # metres, even if the uploaded drawing declared millimetres
    (site_entity,) = exported.modelspace().query('LWPOLYLINE[layer=="SITE"]')
    assert site_entity.closed
    exported_site = Polygon(site_entity.get_points("xy"))
    assert exported_site.equals(Polygon([(0, 0), (width, 0), (width, 8), (0, 8)]))
    assert not exported_site.equals(Polygon(site_points))

    def in_source_frame(boundary):
        return Polygon([
            (float(vertex.x) * factor + x, float(vertex.y) * factor + y)
            for vertex in boundary.polygon.vertices
        ])

    source = Polygon(site_points)
    assert in_source_frame(model.site_boundary).equals(source)
    assert all(source.covers(in_source_frame(space.boundary)) for space in model.floor.spaces)

    derived_path = option_url + "/plan-source-xy.dxf"
    source_status, _, source_raw = request(server, "GET", derived_path)
    assert source_status == 200
    assert request(server, "GET", option_url + "/plan.dxf")[2] == cad_raw
    assert request(server, "GET", derived_path.replace(f"/option-{job['options'][0]['option']}/", "/option-999/"))[0] == 404
    derived = ezdxf.read(io.StringIO(source_raw.decode("utf-8"), newline=None))
    audit = derived.audit()
    assert not audit.errors and not audit.fixes

    def assert_native_geometry(drawing):
        # Expected coordinates come directly from the independent local readback
        # and the fixture input, never from the route's transform or witness.
        assert drawing.header["$INSUNITS"] == units
        msp = drawing.modelspace()
        (native_site,) = msp.query('LWPOLYLINE[layer=="SITE"]')
        assert Polygon(native_site.get_points("xy")).equals(source)
        before, after = list(exported.modelspace()), list(msp)
        assert len(after) == len(before)
        assert {e.dxftype() for e in after} == {"LWPOLYLINE", "TEXT", "HATCH", "LINE", "ARC"}

        def expected(point):
            return (point[0] * factor + x, point[1] * factor + y)

        for original, native in zip(before, after, strict=True):
            entity = original.dxftype()
            assert (native.dxftype(), native.dxf.layer) == (entity, original.dxf.layer)
            if entity in {"LWPOLYLINE", "HATCH"}:
                appid = "BUILDING_AI_PLAN"
                assert native.get_xdata(appid) == original.get_xdata(appid)
            if entity == "LWPOLYLINE":
                assert native.closed
                assert len(native) == len(original)
                for point, raw_point in zip(original.get_points("xy"), native.get_points("xy"), strict=True):
                    assert tuple(raw_point) == pytest.approx(expected(point), abs=1e-6, rel=0)
                elevation = 0 if native.dxf.layer == "SITE" else 1.25 * factor
                assert native.dxf.elevation == pytest.approx(elevation)
            elif entity == "HATCH":
                assert native.dxf.elevation.z == pytest.approx(1.25 * factor)
                assert len(native.paths) == len(original.paths)
                for ring, raw_ring in zip(original.paths, native.paths, strict=True):
                    assert raw_ring.path_type_flags == ring.path_type_flags
                    assert raw_ring.is_closed
                    for point, raw_point in zip(ring.vertices, raw_ring.vertices, strict=True):
                        assert tuple(raw_point[:2]) == pytest.approx(expected(point), abs=1e-6, rel=0)
                        assert raw_point[2] == 0
            elif entity == "LINE":
                for name in ("start", "end"):
                    assert tuple(native.dxf.get(name)) == pytest.approx((*expected(original.dxf.get(name)), 1.25 * factor), abs=1e-6, rel=0)
            elif entity == "ARC":
                assert tuple(native.dxf.center) == pytest.approx((*expected(original.dxf.center), 1.25 * factor), abs=1e-6, rel=0)
                assert native.dxf.radius == pytest.approx(original.dxf.radius * factor)
                assert (native.dxf.start_angle - original.dxf.start_angle + 180) % 360 - 180 == pytest.approx(0, abs=1e-8)
                assert (native.dxf.end_angle - original.dxf.end_angle + 180) % 360 - 180 == pytest.approx(0, abs=1e-8)
            else:
                assert native.dxf.text == original.dxf.text
                assert tuple(native.dxf.insert) == pytest.approx(
                    (*expected(original.dxf.insert), 1.25 * factor), abs=1e-6, rel=0
                )
                assert native.dxf.height == pytest.approx(original.dxf.height * factor)

    assert_native_geometry(derived)

    # Moving SITE alone or changing INSUNITS alone could satisfy a weak test.
    # Normalize line endings like ezdxf.readfile: canonical Windows DXF uses CRLF.
    shifted_site_only = ezdxf.read(io.StringIO(cad_raw.decode("utf-8"), newline=None))
    shifted_site_only.units = units
    (fake_site,) = shifted_site_only.modelspace().query('LWPOLYLINE[layer=="SITE"]')
    fake_site.set_points(site_points, format="xy")
    with pytest.raises(AssertionError):
        assert_native_geometry(shifted_site_only)
    derived.units = 4 if units != 4 else 6
    with pytest.raises(AssertionError):
        assert_native_geometry(derived)

    if units == 4:
        # The real solver fixture has an exterior hatch ring but no holes.
        # Exercise the same export with a synthetic interior ring as well.
        from building_ai.building_model.brief import SiteBinding
        from building_ai.exporters import plan_files

        wall = Polygon(
            [(1, 1), (4, 1), (4, 4), (1, 4)],
            [[(2, 2), (3, 2), (3, 3), (2, 3)]],
        )
        monkeypatch.setattr(plan_files, "wall_material", lambda _: wall)
        binding = SiteBinding.model_validate(job["site_binding"])
        with_hole = ezdxf.read(io.StringIO(plan_files.render_source_frame_dxf(
            model, binding, units
        ).decode("utf-8")))
        (hatch,) = with_hole.modelspace().query('HATCH[layer=="WALLS"]')
        outer, hole = hatch.paths
        assert outer.path_type_flags & 1 and not hole.path_type_flags & 1
        assert outer.is_closed and hole.is_closed
        assert hatch.dxf.elevation.z == 1250
        assert Polygon([(a, b) for a, b, _ in outer.vertices]).bounds == (
            101000, 201000, 104000, 204000,
        )
        assert Polygon([(a, b) for a, b, _ in hole.vertices]).bounds == (
            102000, 202000, 103000, 203000,
        )
        # A corrupt archived/live witness must not silently produce a derivative.
        witness = server.plan_service.jobs[job["id"]]["site_scale_witness"]
        monkeypatch.setitem(witness, "insunits", 6)
        assert request(server, "GET", derived_path)[0] == 409
        assert request(server, "GET", option_url + "/plan.dxf")[2] == cad_raw



def test_bound_lot_shape_changes_the_downloaded_room_layout(server, tmp_path):
    import io

    import ezdxf
    from shapely.geometry import Polygon, box

    from building_ai.building_model.brief import PlanBrief
    from building_ai.building_model.plan import BuildingPlan
    from building_ai.verification.plan_check import verify_plan
    from building_ai.verification.plan_dxf import verify_dxf

    def published_layouts(label, width, depth, origin):
        x, y = origin
        brief = payload(server)
        brief["project"]["site"].update(width_m=str(width), length_m=str(depth))
        validated = PlanBrief.model_validate(brief)
        half_entry = validated.entry_clear_width_m / 2
        assert half_entry < validated.entry_center.x < width - half_entry
        wall = 2 * validated.exterior_wall_m
        assert (width - wall) * (depth - wall) > sum(
            room.min_area_m2 for room in validated.spaces
        )

        doc = ezdxf.new()
        doc.units = 6
        doc.modelspace().add_lwpolyline(
            [(x, y), (x + width, y), (x + width, y + depth), (x, y + depth)],
            close=True,
        )
        stream = io.StringIO()
        doc.write(stream)
        h = headers(server)
        h.update(
            {
                "Content-Type": "application/octet-stream",
                "X-Input-Filename": f"{label}.dxf".encode().hex(),
            }
        )
        code, _, raw = request(
            server, "POST", "/plan/inputs", stream.getvalue().encode(), h
        )
        assert code == 200, raw
        upload = json.loads(raw)
        brief["site_ref"] = upload["site_candidate"]["site_ref"]
        code, start = submit(server, brief)
        assert code == 202, start
        job = terminal(server, start["id"])
        # Successful publication and independent verification establish feasibility.
        assert job["state"] == "COMPLETED" and job["options"], (label, job)
        assert job["site_binding"]["source_sha256"] == upload["source"]["sha256"]
        assert [Decimal(v) for v in job["site_binding"]["origin_raw"]] == [x, y]

        binding = {
            key: value
            for key, value in upload["site_candidate"].items()
            if key not in {"status", "site_ref"}
        }
        binding.update(
            source_sha256=upload["source"]["sha256"],
            filename=upload["source"]["filename"],
        )
        assert job["site_binding"] == binding
        brief_code, _, accepted_raw = request(server, "GET", f"/plan/jobs/{job['id']}/files/brief.json")
        assert brief_code == 200
        bound_brief = PlanBrief.model_validate_json(accepted_raw)
        assert bound_brief.site_binding.model_dump(mode="json") == binding
        assert bound_brief.project.project_id != validated.project.project_id
        assert bound_brief.project.name == f"Design from {label}.dxf"
        lot = box(0, 0, width, depth)
        layouts = []
        roles = {space.role for space in validated.spaces}
        for option in job["options"]:
            base = f"/plan/jobs/{job['id']}/files/option-{option['option']}"
            model_code, _, model_raw = request(server, "GET", base + "/model.json")
            cad_code, _, cad_raw = request(server, "GET", base + "/plan.dxf")
            assert model_code == cad_code == 200
            model = BuildingPlan.model_validate_json(model_raw)
            assert verify_plan(model, bound_brief)["status"] == "GEOMETRY_PASS"
            cad_path = tmp_path / f"{label}-{option['option']}.dxf"
            cad_path.write_bytes(cad_raw)
            assert verify_dxf(model, cad_path)["status"] == "DXF_PASS"

            downloaded = ezdxf.readfile(cad_path)
            assert downloaded.units == 6
            msp = downloaded.modelspace()
            (site,) = msp.query('LWPOLYLINE[layer=="SITE"]')
            assert site.closed and lot.equals(Polygon(site.get_points("xy")))
            id_to_role = {
                space.element.element_id: space.role for space in model.floor.spaces
            }
            rooms = msp.query('LWPOLYLINE[layer=="ROOMS"]')
            assert len(rooms) == len(roles)
            layout = {}
            for room in rooms:
                assert room.closed
                (identity,) = room.get_xdata("BUILDING_AI_PLAN")
                polygon = Polygon(room.get_points("xy"))
                assert polygon.is_valid and polygon.area > 0 and lot.covers(polygon)
                layout[id_to_role[identity.value]] = polygon
            assert set(layout) == roles
            layouts.append(layout)
        return lot, layouts

    def require_adaptation(a, b):
        assert a.keys() == b.keys()
        assert any(not a[role].equals(b[role]) for role in a), (
            "room geometry was reused"
        )

    # Different origins are deliberately ignored for layout comparisons. Both
    # lots have 1 m of entry width around the same local x coordinate.
    wide_lot, wide = published_layouts("wide", 11, 8, (110, 220))
    deep_lot, deep = published_layouts("deep", 9, 10, (340, 570))
    for a in wide:
        for b in deep:
            require_adaptation(a, b)
    # Swapping layouts at the same local origin must fail in both directions.
    # Otherwise a plan fitting both lots could mask a stale-layout regression.
    assert all(any(not deep_lot.covers(room) for room in a.values()) for a in wide)
    assert all(any(not wide_lot.covers(room) for room in b.values()) for b in deep)
    with pytest.raises(AssertionError, match="room geometry was reused"):
        require_adaptation(wide[0], wide[0].copy())


def test_assistant_proposal_validated_and_local_unavailable(server, monkeypatch):
    from gateway import architect_assistant

    def fake(path, body=None, timeout=5):
        if path == "/api/tags":
            return {"models": [{"name": "qwen3:8b"}]}
        return {"model": "qwen3:8b", "done": True, "response": json.dumps({
            "reply": "عرض پیشنهادی", "questions": [], "updates": {"width_m": "11"},
            "generate": True,
        })}

    monkeypatch.setattr(architect_assistant, "ollama", fake)
    draft = payload(server)
    data = {"message": "عرض را ۱۱ متر کن", "draft": draft, "site_mode": "manual", "history": []}
    status, _, raw = request(server, "POST", "/plan/assistant", json.dumps(data), headers(server))
    assert status == 200
    result = json.loads(raw)
    assert result["proposal"]["project"]["site"]["width_m"] == "11"
    assert result["generate"] is True
    data["site_mode"] = "bound"
    status, _, raw = request(server, "POST", "/plan/assistant", json.dumps(data), headers(server))
    assert status == 200 and json.loads(raw)["proposal"] is None
    data["site_mode"] = "pending"
    status, _, raw = request(server, "POST", "/plan/assistant", json.dumps(data), headers(server))
    assert status == 200 and json.loads(raw)["generate"] is False
    assert request(server, "POST", "/plan/assistant", json.dumps(data))[0] == 403


def test_generic_program_api_keeps_scope_and_checks_authority(server):
    program = {"site_area_m2": "3000", "gross_total_limit_m2": "3000",
               "floors": [{"level": i, "gross_limit_m2": "600", "reserved_m2": "60"}
                          for i in range(1, 6)],
               "groups": [{"group_id": "unit", "label": "Unit", "count": 26, "area_each_m2": "90"}]}
    body = {"program": program, "site_ref": None}
    code, _, raw = request(server, "POST", "/plan/program", json.dumps(body), headers(server))
    assert code == 200
    result = json.loads(raw)
    assert result["status"] == "AREA_STUDY_ONLY" and result["geometry_status"] == "NOT_RUN"
    assert len(result["results"]) == 2
    assert result["execution"]["worker_pid"] != os.getpid()
    assert result["execution"]["limits"]["cpu_seconds"] == 45
    assert result["execution"]["readback"] == "PASS"
    assert len(result["execution"]["request_hash"]) == 64
    assert all(r["verification"]["totals"]["unit"] == 26 for r in result["results"])
    assert request(server, "POST", "/plan/program", json.dumps(body), {})[0] == 403
    body["site_ref"] = "invented"
    assert request(server, "POST", "/plan/program", json.dumps(body), headers(server))[0] == 400


def test_large_uploaded_site_program_and_mismatch(server):
    import io

    import ezdxf

    doc = ezdxf.new()
    doc.units = 6
    doc.modelspace().add_lwpolyline([(0, 0), (60, 0), (60, 50), (0, 50)], close=True)
    stream = io.StringIO()
    doc.write(stream)
    h = headers(server)
    h.update({"Content-Type": "application/octet-stream", "X-Input-Filename": b"large.dxf".hex()})
    code, _, raw = request(server, "POST", "/plan/inputs", stream.getvalue().encode(), h)
    assert code == 200
    candidate = json.loads(raw)["site_candidate"]
    program = {"site_area_m2": "3000", "floors": [{"level": 1, "gross_limit_m2": "1000", "reserved_m2": "100"}],
               "groups": [{"group_id": "classroom", "label": "Classroom", "count": 12, "area_each_m2": "50"}]}
    body = {"program": program, "site_ref": candidate["site_ref"]}
    code, _, raw = request(server, "POST", "/plan/program", json.dumps(body), headers(server))
    assert code == 200
    import hashlib
    assert json.loads(raw)["program"]["source_sha256"] == hashlib.sha256(stream.getvalue().encode()).hexdigest()
    program["site_area_m2"] = "3001"
    assert request(server, "POST", "/plan/program", json.dumps(body), headers(server))[0] == 400


def test_zoning_api_requires_verified_server_study(server):
    program = {"site_area_m2": "3000",
               "floors": [{"level": i, "gross_limit_m2": "600", "reserved_m2": "60"} for i in range(1, 6)],
               "groups": [{"group_id": "unit", "label": "Unit", "count": 26, "area_each_m2": "90"}]}
    status, _, raw = request(server, "POST", "/plan/program", json.dumps({"program": program, "site_ref": None}), headers(server))
    assert status == 200
    study = json.loads(raw)
    payload = {"study_ref": study["study_ref"], "strategy": "BALANCED",
               "envelope": {"width_m": "30", "length_m": "20"}}
    status, _, raw = request(server, "POST", "/plan/program/zoning", json.dumps(payload), headers(server))
    assert status == 200
    result = json.loads(raw)
    assert result["status"] == "ZONING_PASS"
    assert result["problem_hash"] == study["problem_hash"]
    assert result["verification"]["vertical_alignment_checked"] is False
    assert result["site_scope"] == "MANUAL_ENVELOPE_ONLY"
    assert result["execution"]["worker_pid"] != os.getpid()
    snapshot = result["spatial_snapshot"]
    assert snapshot["scope"] == "rectangular_zoning"
    assert len(snapshot["levels"]) == 5
    nodes = [n["node_id"] for f in snapshot["levels"] for n in f["spaces"]]
    assert len(set(nodes)) == len(nodes)
    zone = next(z for z in result["floors"][0]["zones"] if z["group_id"] == "unit")
    child = {"zoning_ref": result["zoning_ref"], "alternative": 0, "level": 1, "zone_id": zone["id"],
             "groups": [{"group_id": "room", "label": "Room", "count": 2, "area_each_m2": "4"}],
             "relations": [], "reserved_m2": "0"}
    status, _, raw = request(server, "POST", "/plan/program/subdivide", json.dumps(child), headers(server))
    assert status == 200
    subdivided = json.loads(raw)
    assert subdivided["status"] == "ZONING_PASS" and subdivided["parent"]["zone"] == zone
    assert subdivided["scope"] == "child_rectangular_zones_only"
    assert subdivided["verification"]["status"] == "PASS"
    parent_id = next(n["node_id"] for n in snapshot["levels"][0]["spaces"] if n["source_key"] == zone["id"])
    assert subdivided["spatial_snapshot"]["parent_zone_id"] == parent_id
    placement = subdivided["spatial_snapshot"]["parent_placement"]
    assert placement == subdivided["parent"]["placement"]
    assert placement["parent_source_digest"] == snapshot["source_digest"]
    assert placement["parent_problem_hash"] == snapshot["problem_hash"]
    assert placement["parent_root_id"] == snapshot["root_id"]
    assert placement["parent_level_id"] == snapshot["levels"][0]["node_id"]
    assert placement["parent_level"] == 1
    assert placement["parent_zone_id"] == parent_id
    assert Decimal(placement["origin_x_m"]) == Decimal(zone["x"]) / 2
    assert Decimal(placement["origin_y_m"]) == Decimal(zone["y"]) / 2
    forged = {**child, "parent_placement": {**placement, "origin_x_m": "999"}}
    assert request(server, "POST", "/plan/program/subdivide", json.dumps(forged), headers(server))[0] == 400

    child["zone_id"] = "@reserve"
    assert request(server, "POST", "/plan/program/subdivide", json.dumps(child), headers(server))[0] == 400
    assert request(server, "POST", "/plan/program/zoning", json.dumps(payload), {})[0] == 403
    payload["study_ref"] = "invented"
    assert request(server, "POST", "/plan/program/zoning", json.dumps(payload), headers(server))[0] == 400


def test_generic_program_assistant_proposes_not_executes(server, monkeypatch):
    from gateway import architect_assistant

    proposed = {"site_area_m2": "3000",
                "floors": [{"level": i, "gross_limit_m2": "600", "reserved_m2": "60"} for i in range(1, 6)],
                "groups": [{"group_id": "unit", "label": "Unit", "count": 26, "area_each_m2": "90"}]}

    def fake(path, body=None, timeout=5):
        if path == "/api/tags":
            return {"models": [{"name": "qwen3:8b"}]}
        return {"model": "qwen3:8b", "done": True, "response": json.dumps({
            "reply": "Proposed", "questions": [], "program": proposed,
        })}

    monkeypatch.setattr(architect_assistant, "ollama", fake)
    data = {"message": "26 units over five floors", "draft": {"site_area_m2": "3000"},
            "site_mode": "bound", "history": []}
    code, _, raw = request(server, "POST", "/plan/program/assistant", json.dumps(data), headers(server))
    assert code == 200
    result = json.loads(raw)
    assert result["proposal"]["groups"][0]["count"] == 26
    assert "study_ref" not in result and "source_sha256" not in result["proposal"]
    data["draft"]["site_area_m2"] = "2000"
    code, _, raw = request(server, "POST", "/plan/program/assistant", json.dumps(data), headers(server))
    assert code == 200 and json.loads(raw)["proposal"] is None
    data["site_mode"] = "pending"
    code, _, raw = request(server, "POST", "/plan/program/assistant", json.dumps(data), headers(server))
    assert code == 200 and json.loads(raw)["status"] == "INPUT_REQUIRED"


def test_general_study_admission_and_confinement_fail_closed(server, monkeypatch):
    from gateway import program_execution
    from gateway.plan_process import ConfinementError

    program = {"site_area_m2": "100", "floors": [{"level": 1, "gross_limit_m2": "100", "reserved_m2": "0"}],
               "groups": [{"group_id": "room", "label": "Room", "count": 1, "area_each_m2": "16"}]}
    data = json.dumps({"program": program, "site_ref": None})
    with program_execution.admit_study(server.plan_service):
        assert request(server, "POST", "/plan/program", data, headers(server))[0] == 409
        assert submit(server, payload(server))[0] == 409
        assert request(server, "GET", "/plan/brief")[0] == 200

    def fail(*args, **kwargs):
        raise ConfinementError("injected failure")

    monkeypatch.setattr(program_execution, "PlanProcess", fail)
    assert request(server, "POST", "/plan/program", data, headers(server))[0] == 503
    assert not server.plan_service.program_studies
    assert server.plan_service.active is None


def test_opt_in_archive_survives_server_restart_and_rejects_corruption(tmp_path, monkeypatch):
    import sqlite3

    monkeypatch.syspath_prepend(str(ROOT))
    from gateway.plan_service import PlanError, PlanService

    path = tmp_path / "project.sqlite3"
    program = {"site_area_m2": "100", "floors": [{"level": 1, "gross_limit_m2": "100", "reserved_m2": "0"}],
               "groups": [{"group_id": "room", "label": "Room", "count": 1, "area_each_m2": "16"}]}
    first = PlanService(project_store=path)
    try:
        result = first.allocate_program({"program": program, "site_ref": None})
        ident = result["archive"]["id"]
        assert result["archive"]["status"] == "SAVED"
    finally:
        first.close()
    second = PlanService(project_store=path)
    try:
        assert second.archive_list()["studies"][0]["id"] == ident
        snapshot = second.archive_read(ident)["snapshot"]["result"]
        assert snapshot["problem_hash"] == result["problem_hash"]
        assert snapshot["execution"]["readback"] == "PASS"
        db = sqlite3.connect(path)
        try:
            db.execute("UPDATE study_snapshot SET payload=? WHERE id=?", (b"{}", ident))
            db.commit()
        finally:
            db.close()
        with pytest.raises(PlanError) as failure:
            second.archive_read(ident)
        assert failure.value.status == 500
    finally:
        second.close()


def test_publication_gate_rejects_tampered_worker_evidence():
    from copy import deepcopy

    from building_ai.building_model.spatial_program import SpatialProgram
    from building_ai.design.program_allocation import solve_allocation
    from gateway.program_contract import REQUEST, check_publication

    program = SpatialProgram.model_validate({
        "site_area_m2": "100", "floors": [{"level": 1, "gross_limit_m2": "100", "reserved_m2": "0"}],
        "groups": [{"group_id": "room", "label": "Room", "count": 1, "area_each_m2": "16"}],
    })
    typed = REQUEST.validate_python({"kind": "allocation", "program": program})
    report = {"results": [solve_allocation(program, strategy) for strategy in ("BALANCED", "GROUPED")]}
    check_publication(typed, report)
    corrupted = deepcopy(report)
    corrupted["results"][0]["verification"]["totals"]["room"] = 0
    with pytest.raises(ValueError):
        check_publication(typed, corrupted)
    corrupted = deepcopy(report)
    corrupted["results"][0]["floors"][0]["counts"]["room"] = 0
    with pytest.raises(ValueError):
        check_publication(typed, corrupted)


def test_publication_gate_rejects_tampered_plan_artifacts(server):
    from copy import deepcopy

    from building_ai.building_model.brief import PlanBrief
    from gateway.plan_publication import check_plan_publication

    brief = PlanBrief.model_validate(payload(server))
    status, start = submit(server, brief.model_dump(mode="json"))
    assert status == 202
    job = terminal(server, start["id"])
    assert job["state"] == "COMPLETED"
    root = server.plan_service.root / job["id"] / "product"
    report = job["result"]
    assert check_plan_publication(root, report, brief)["accepted_count"] == 3

    forged = deepcopy(report)
    forged["accepted_plan_count"] += 1
    with pytest.raises(ValueError, match="count"):
        check_plan_publication(root, forged, brief)
    forged = deepcopy(report)
    forged["options"][0]["verification"]["model_digest"] = "0" * 64
    with pytest.raises(ValueError, match="subject"):
        check_plan_publication(root, forged, brief)
    svg = root / "option-1/plan.svg"
    original = svg.read_bytes()
    try:
        svg.write_text('<svg xmlns="http://www.w3.org/2000/svg"/>', encoding="utf-8")
        with pytest.raises(ValueError, match="preview"):
            check_plan_publication(root, report, brief)
    finally:
        svg.write_bytes(original)


def test_gateway_denies_publication_when_independent_readback_fails(server, monkeypatch):
    from gateway import plan_service

    def reject(*args):
        raise ValueError("injected independent rejection")

    monkeypatch.setattr(plan_service, "check_plan_publication", reject)
    status, start = submit(server, payload(server))
    assert status == 202
    job = terminal(server, start["id"])
    assert job["state"] == "FAILED"
    assert job["options"] == []
    assert "بازخوانی مستقل" in job["error"]
    assert request(server, "GET", f"/plan/jobs/{start['id']}/files/option-1/plan.dxf")[0] == 409


def test_saved_plan_restores_exact_accepted_files_after_restart(tmp_path, monkeypatch):
    from gateway.plan_service import PlanError, PlanService, default_brief

    monkeypatch.syspath_prepend(str(ROOT))
    path = tmp_path / "revisions.sqlite3"
    first = PlanService(project_store=path)
    try:
        submitted = first.submit(default_brief())
        first.thread.join(timeout=20)
        job = first.get(submitted["id"])
        assert job["state"] == "COMPLETED"
        saved = first.save_plan({"job_id": job["id"], "option": 2})
        assert saved["kind"] == "plan_revision"
        assert saved["parent_id"] is None
        child = first.save_plan({"job_id": job["id"], "option": 3, "parent_id": saved["id"]})
        assert child["parent_id"] == saved["id"]
        before = {name: first.file(job["id"], name)[0] for name in job["options"][1]["files"]}
        share_name = "option-2/plan-share.svg"
        shared_before, share_media = first.file(job["id"], share_name)
        assert share_media == "image/svg+xml"
        assert b"Geographic north unverified" in shared_before
        assert b"Geographic north unverified" not in before["option-2/plan.svg"]
        job_brief = json.loads(first.file(job["id"], "brief.json")[0])
        with pytest.raises(PlanError):
            first.save_plan({"job_id": job["id"], "option": 999})
        with pytest.raises(PlanError):
            first.save_plan({"job_id": job["id"], "option": 1, "parent_id": "0" * 32})
    finally:
        first.close()
    second = PlanService(project_store=path)
    try:
        restored = second.restore_plan({"id": saved["id"]})
        assert restored["job"]["id"] == job["id"]
        assert restored["selected"] == 2
        assert restored["children"] == [child["id"]]
        following = second.restore_plan({"id": child["id"]})
        assert following["selected"] == 3
        assert following["parent_id"] == saved["id"]
        assert second.restore_plan({"id": following["parent_id"]})["selected"] == 2
        assert restored["job"]["publication"]["status"] == "PASS"
        assert restored["source_file_restored"] is False
        assert restored["brief"] == job_brief
        assert {name: second.file(job["id"], name)[0] for name in before} == before
        assert second.file(job["id"], share_name) == (shared_before, share_media)
        assert share_name not in restored["job"]["options"][1]["files"]
        with pytest.raises(PlanError) as unknown:
            second.file(job["id"], "option-6/plan-share.svg")
        assert unknown.value.status == 404
        model_path = second.root / job["id"] / "product" / "option-2" / "model.json"
        original_model = model_path.read_bytes()
        modified_model = json.loads(original_model)
        modified_model["floor"]["spaces"][0]["label"] += " changed"
        try:
            model_path.write_text(json.dumps(modified_model), encoding="utf-8")
            with pytest.raises(PlanError) as tampered:
                second.file(job["id"], share_name)
            assert tampered.value.status == 409
        finally:
            model_path.write_bytes(original_model)
        # A repeat open must not duplicate or mutate a live result.
        assert second.restore_plan({"id": saved["id"]})["selected"] == 2
        assert len(second.jobs) == 1
        # The live slot can be reclaimed without deleting the durable snapshot.
        assert second.release_saved_plan({"id": saved["id"]})["status"] == "RELEASED"
        assert not second.jobs
        assert second.release_saved_plan({"id": saved["id"]})["status"] == "ALREADY_RELEASED"
        assert second.restore_plan({"id": saved["id"]})["selected"] == 2
        assert {name: second.file(job["id"], name)[0] for name in before} == before
        with pytest.raises(PlanError):
            second.restore_plan({"id": "../etc/passwd"})
    finally:
        second.close()


def test_revision_routes_require_csrf_and_enabled_store(server):
    body = json.dumps({"job_id": "0" * 32, "option": 1})
    assert request(server, "POST", "/plan/revisions/save", body, {})[0] == 403
    assert request(server, "POST", "/plan/revisions/save", body, headers(server))[0] == 409
    restore = json.dumps({"id": "0" * 32})
    assert request(server, "POST", "/plan/revisions/restore", restore, {})[0] == 403
    assert request(server, "POST", "/plan/revisions/restore", restore, headers(server))[0] == 404
    assert request(server, "POST", "/plan/revisions/release", restore, {})[0] == 403
    assert request(server, "POST", "/plan/revisions/release", restore, headers(server))[0] == 404


def test_divider_edit_changes_real_geometry_and_preserves_parent(server, tmp_path):
    from building_ai.building_model.brief import PlanBrief
    from building_ai.building_model.history import ChangeSet
    from building_ai.building_model.plan import BuildingPlan
    from building_ai.design.wall_edit import DividerMove, move_divider
    from building_ai.verification.plan_check import rectangular_bounds, verify_plan
    from gateway.plan_archive import pack, unpack

    brief = PlanBrief.model_validate(payload(server))
    code, start = submit(server, brief.model_dump(mode="json"))
    assert code == 202
    parent_job = terminal(server, start["id"])
    assert parent_job["state"] == "COMPLETED"
    selected = None
    for option in parent_job["options"]:
        root = server.plan_service.root / parent_job["id"] / "product" / f"option-{option['option']}"
        parent = BuildingPlan.model_validate_json((root / "model.json").read_bytes())
        snapshot = option["spatial_snapshot"]["levels"][0]
        assert len(snapshot["physical_elements"]) == len(parent.floor.walls) + len(parent.floor.accesses) + len(parent.floor.adjacencies)
        assert len(snapshot["relations"]) == len(parent.floor.accesses) + len(parent.floor.adjacencies)
        for wall in option["editable_dividers"]:
            for delta in ("0.1", "-0.1"):
                command = DividerMove(parent_digest=parent.digest(), wall_id=wall["wall_id"], delta_m=delta)
                expected, _ = move_divider(parent, brief, command)
                if expected is not None:
                    selected = (parent, option, wall, command, expected)
                    break
            if selected:
                break
        if selected:
            break
    assert selected is not None, "At least one real bounded edit must be feasible in the fixture"
    parent, option, wall, command, expected = selected
    body = {"job_id": parent_job["id"], "option": option["option"], "command": command.model_dump(mode="json")}
    stale = {**body, "command": {**body["command"], "parent_digest": "0"*64}}
    assert request(server, "POST", "/plan/edit/divider", json.dumps(stale), headers(server))[0] == 409
    assert request(server, "POST", "/plan/edit/divider", json.dumps(body), {})[0] == 403
    for delta in ("0", "0.01", "3"):
        invalid = {**body, "command": {**body["command"], "delta_m": delta}}
        assert request(server, "POST", "/plan/edit/divider", json.dumps(invalid), headers(server))[0] == 400
    assert len(server.plan_service.jobs) == 1
    code, _, raw = request(server, "POST", "/plan/edit/divider", json.dumps(body), headers(server))
    assert code == 200, raw
    result = json.loads(raw)
    assert result["status"] == "EDIT_ACCEPTED"
    job = result["job"]
    assert job["publication"]["status"] == "PASS"
    assert job["parent_job_id"] == parent_job["id"]
    child = BuildingPlan.model_validate_json(request(
        server, "GET", f"/plan/jobs/{job['id']}/files/option-1/model.json")[2])
    assert child == expected
    assert child.digest() != parent.digest()
    assert child.brief_sha256 == parent.brief_sha256
    assert child.design_version.parent_version_id == parent.design_version.version_id
    assert verify_plan(child, brief)["status"] == "GEOMETRY_PASS"
    affected = {wall["low_space_id"], wall["high_space_id"]}
    for old, new in zip(parent.floor.spaces, child.floor.spaces, strict=True):
        assert old.element == new.element
        assert (old != new) == (old.element.element_id in affected)
    for old, new in zip(parent.floor.walls, child.floor.walls, strict=True):
        assert old.element == new.element
        if old.element.element_id == command.wall_id:
            axis = 0 if wall["axis"] == "x" else 1
            assert rectangular_bounds(new)[axis] - rectangular_bounds(old)[axis] == command.delta_m
        else:
            assert old == new
    assert ChangeSet.between(parent, child).apply(child, undo=True) == parent
    assert request(server, "GET", f"/plan/jobs/{job['id']}/files/option-1/plan.dxf")[0] == 200
    assert request(server, "GET", f"/plan/jobs/{job['id']}/files/edit-evidence.json")[0] == 200
    original = request(server, "GET", f"/plan/jobs/{parent_job['id']}/files/option-{option['option']}/model.json")[2]
    assert BuildingPlan.model_validate_json(original) == parent
    archived = pack(server.plan_service.root / job["id"] / "product", job, brief, 1)
    restored, restored_brief, publication, selection = unpack(archived, tmp_path / "restored-edit")
    assert restored["id"] == job["id"] and restored_brief == brief and selection == 1
    assert publication["status"] == "PASS"
    assert BuildingPlan.model_validate_json((tmp_path / "restored-edit/option-1/model.json").read_bytes()) == child
    for delta in ("2", "-2"):
        rejected = {**body, "command": {**body["command"], "delta_m": delta}}
        code, _, raw = request(server, "POST", "/plan/edit/divider", json.dumps(rejected), headers(server))
        assert code == 200
        outcome = json.loads(raw)
        if outcome["status"] == "EDIT_REJECTED":
            assert outcome["evidence"]["issues"]
            assert "job" not in outcome
            break
    else:
        pytest.fail("The fixture must exercise a rejected constrained edit")


def test_room_position_swap_real_api_and_replay(server, tmp_path):
    from building_ai.building_model.brief import PlanBrief
    from building_ai.building_model.plan import BuildingPlan
    from building_ai.verification.plan_check import verify_plan
    from gateway.plan_archive import pack, unpack

    brief = PlanBrief.model_validate(payload(server))
    code, start = submit(server, brief.model_dump(mode="json"))
    assert code == 202
    parent_job = terminal(server, start["id"])
    assert parent_job["state"] == "COMPLETED"
    option = parent_job["options"][0]
    parent = BuildingPlan.model_validate_json(request(
        server, "GET", f"/plan/jobs/{start['id']}/files/option-{option['option']}/model.json")[2])
    ids = {space.role: space.element.element_id for space in parent.floor.spaces}
    pair = {ids["bedroom_a"], ids["bedroom_b"]}
    assert any(set(item.values()) == pair for item in option["swappable_rooms"])
    command = {"parent_digest": parent.digest(), "first_space_id": ids["bedroom_a"],
               "second_space_id": ids["bedroom_b"]}
    body = {"job_id": start["id"], "option": option["option"], "command": command}
    stale = {**body, "command": {**command, "parent_digest": "0"*64}}
    assert request(server, "POST", "/plan/edit/room-swap", json.dumps(stale), headers(server))[0] == 409
    forbidden = {**body, "command": {**command, "second_space_id": ids["circulation"]}}
    assert request(server, "POST", "/plan/edit/room-swap", json.dumps(forbidden), headers(server))[0] == 400
    assert request(server, "POST", "/plan/edit/room-swap", json.dumps(body), {})[0] == 403
    code, _, raw = request(server, "POST", "/plan/edit/room-swap", json.dumps(body), headers(server))
    assert code == 200, raw
    result = json.loads(raw)
    assert result["status"] == "EDIT_ACCEPTED", result
    job = result["job"]
    assert job["publication"]["status"] == "PASS"
    assert job["result"]["mission"] == "ROOM-SWAP-01"
    child = BuildingPlan.model_validate_json(request(
        server, "GET", f"/plan/jobs/{job['id']}/files/option-1/model.json")[2])
    assert child.brief_sha256 == parent.brief_sha256
    assert child.design_version.parent_version_id == parent.design_version.version_id
    assert child.floor.walls == parent.floor.walls
    assert verify_plan(child, brief)["status"] == "GEOMETRY_PASS"
    before = {s.element.element_id: s for s in parent.floor.spaces}
    after = {s.element.element_id: s for s in child.floor.spaces}
    assert before.keys() == after.keys()
    assert after[ids["bedroom_a"]].boundary.polygon == before[ids["bedroom_b"]].boundary.polygon
    assert after[ids["bedroom_b"]].boundary.polygon == before[ids["bedroom_a"]].boundary.polygon
    assert all(after[sid] == before[sid] for sid in before if sid not in pair)
    assert request(server, "GET", f"/plan/jobs/{job['id']}/files/edit-evidence.json")[0] == 200
    snapshot = pack(server.plan_service.root / job["id"] / "product", job, brief, 1)
    restored, restored_brief, publication, selection = unpack(snapshot, tmp_path / "restored-swap")
    assert restored["id"] == job["id"] and restored_brief == brief and selection == 1
    assert publication["status"] == "PASS"
    assert BuildingPlan.model_validate_json((tmp_path / "restored-swap/option-1/model.json").read_bytes()) == child


def test_bound_room_swap_dxf_retains_source_xy_after_restart(tmp_path, monkeypatch):
    import io
    from contextlib import contextmanager

    import ezdxf
    from shapely.affinity import affine_transform
    from shapely.geometry import Polygon

    from building_ai.building_model.plan import BuildingPlan
    from gateway.dxf_web_app import create_server

    monkeypatch.syspath_prepend(str(ROOT))
    database = tmp_path / "revisions.sqlite3"

    @contextmanager
    def open_studio():
        with create_server(0, plan_studio=True, project_store=database) as instance:
            worker = threading.Thread(target=instance.serve_forever, daemon=True)
            worker.start()
            try:
                yield instance
            finally:
                instance.shutdown()
                worker.join()

    def post(instance, path, body, expected_status):
        status, _, raw = request(instance, "POST", path, json.dumps(body), headers(instance))
        assert status == expected_status, raw
        return json.loads(raw)

    def download(instance, option, name):
        status, _, raw = request(instance, "GET", f"{option}/{name}")
        assert status == 200, raw
        return raw

    corners = [(100000, 200000), (111000, 200000), (111000, 208000), (100000, 208000)]
    source_site = Polygon(corners)
    local_site = Polygon([(0, 0), (11, 0), (11, 8), (0, 8)])
    fixture = ezdxf.new()
    fixture.units = 4
    fixture.modelspace().add_lwpolyline(corners, close=True)
    stream = io.StringIO()
    fixture.write(stream)

    def room_polygon(raw, *, native, element_id):
        drawing = ezdxf.read(io.StringIO(raw.decode("utf-8"), newline=None))
        assert drawing.header["$INSUNITS"] == (4 if native else 6)
        (site,) = drawing.modelspace().query('LWPOLYLINE[layer=="SITE"]')
        assert site.closed
        assert Polygon(site.get_points("xy")).equals(source_site if native else local_site)
        (room,) = (
            entity for entity in drawing.modelspace().query('LWPOLYLINE[layer=="ROOMS"]')
            if entity.get_xdata("BUILDING_AI_PLAN")[0].value == element_id
        )
        assert room.closed
        return Polygon(room.get_points("xy"))

    def assert_room_matches(local, native):
        # This transform comes from the test fixture, not the gateway witness.
        expected = affine_transform(local, [1000, 0, 0, 1000, 100000, 200000])
        assert native.is_valid and source_site.covers(native)
        assert native.normalize().equals_exact(expected.normalize(), 1e-6)

    with open_studio() as studio:
        upload_headers = {
            **headers(studio), "Content-Type": "application/octet-stream",
            "X-Input-Filename": b"offset-mm.dxf".hex(),
        }
        code, _, raw = request(studio, "POST", "/plan/inputs", stream.getvalue().encode(), upload_headers)
        assert code == 200, raw
        upload = json.loads(raw)
        brief = payload(studio)
        brief["project"]["site"]["width_m"] = "11"
        brief["site_ref"] = upload["site_candidate"]["site_ref"]
        code, start = submit(studio, brief)
        assert code == 202, start
        parent = terminal(studio, start["id"])
        assert parent["state"] == "COMPLETED", parent
        option = parent["options"][0]["option"]
        parent_url = f"/plan/jobs/{parent['id']}/files/option-{option}"
        parent_model = download(studio, parent_url, "model.json")
        model = BuildingPlan.model_validate_json(parent_model)
        rooms = {space.role: space.element.element_id for space in model.floor.spaces}
        a, b = rooms["bedroom_a"], rooms["bedroom_b"]
        parent_local = download(studio, parent_url, "plan.dxf")
        before_a = room_polygon(parent_local, native=False, element_id=a)
        before_b = room_polygon(parent_local, native=False, element_id=b)
        assert not before_a.equals(before_b)
        parent_native_a = room_polygon(
            download(studio, parent_url, "plan-source-xy.dxf"), native=True, element_id=a,
        )
        assert_room_matches(before_a, parent_native_a)
        saved_parent = post(studio, "/plan/revisions/save", {"job_id": parent["id"], "option": option}, 201)
        edit = post(studio, "/plan/edit/room-swap", {
            "job_id": parent["id"], "option": option, "command": {
                "parent_digest": model.digest(), "first_space_id": a, "second_space_id": b,
            },
        }, 200)
        assert edit["status"] == "EDIT_ACCEPTED", edit
        child = edit["job"]
        assert child["parent_job_id"] == parent["id"]
        assert child["site_binding"] == parent["site_binding"]
        assert child["site_scale_witness"] == parent["site_scale_witness"]
        child_url = f"/plan/jobs/{child['id']}/files/option-1"
        child_local = download(studio, child_url, "plan.dxf")
        child_model = download(studio, child_url, "model.json")
        after_a = room_polygon(child_local, native=False, element_id=a)
        assert after_a.equals(before_b)
        assert room_polygon(child_local, native=False, element_id=b).equals(before_a)
        # An export that accidentally uses the parent's geometry must fail.
        with pytest.raises(AssertionError):
            assert_room_matches(after_a, parent_native_a)
        native = download(studio, child_url, "plan-source-xy.dxf")
        assert_room_matches(after_a, room_polygon(native, native=True, element_id=a))
        assert_room_matches(before_a, room_polygon(native, native=True, element_id=b))
        assert download(studio, parent_url, "plan.dxf") == parent_local
        assert download(studio, parent_url, "model.json") == parent_model
        saved_child = post(studio, "/plan/revisions/save", {
            "job_id": child["id"], "option": 1, "parent_id": saved_parent["id"],
        }, 201)

    with open_studio() as restarted:
        assert request(restarted, "GET", f"/plan/jobs/{child['id']}")[0] == 404
        restored = post(restarted, "/plan/revisions/restore", {"id": saved_child["id"]}, 200)
        assert restored["parent_id"] == saved_parent["id"]
        assert restored["job"]["site_scale_witness"] == parent["site_scale_witness"]
        assert restored["source_file_restored"] is False
        assert download(restarted, child_url, "plan.dxf") == child_local
        assert download(restarted, child_url, "model.json") == child_model
        restored_native = download(restarted, child_url, "plan-source-xy.dxf")
        assert_room_matches(after_a, room_polygon(restored_native, native=True, element_id=a))
        assert_room_matches(before_a, room_polygon(restored_native, native=True, element_id=b))


def test_design_tool_proposal_is_bound_to_verified_model_and_idempotent(server):
    code, start = submit(server, payload(server))
    assert code == 202
    parent = terminal(server, start["id"])
    assert parent["state"] == "COMPLETED"
    option = parent["options"][0]
    snap = option["spatial_snapshot"]
    space = next(s for s in snap["levels"][0]["spaces"] if s["source_key"] == "bedroom_a")
    context = {"job_id": parent["id"], "option": option["option"], "parent_digest": snap["source_digest"]}
    data = {"message": "جای خواب A و خواب B را عوض کن", "history": [],
            "selected_space_id": space["node_id"], **context}
    assert request(server, "POST", "/plan/assistant/tools/propose", json.dumps(data))[0] == 403
    forged = {**data, "selected_space_id": "not-in-plan"}
    assert request(server, "POST", "/plan/assistant/tools/propose", json.dumps(forged), headers(server))[0] == 400
    stale = {**data, "parent_digest": "0"*64}
    assert request(server, "POST", "/plan/assistant/tools/propose", json.dumps(stale), headers(server))[0] == 409
    code, _, raw = request(server, "POST", "/plan/assistant/tools/propose", json.dumps(data), headers(server))
    assert code == 200, raw
    proposed = json.loads(raw)
    assert proposed["status"] == "TOOL_PROPOSED"
    assert proposed["origin"] == "EXPLICIT_COMMAND"
    p = proposed["proposal"]
    assert p["tool"] == "ROOM_SWAP"
    assert p["preview_scope"] == "GEOMETRY_PASS_NOT_PUBLISHED"
    assert p["preview_snapshot"]["source_digest"] == p["preview_child_digest"]
    assert p["preview_snapshot"]["problem_hash"] == snap["problem_hash"]
    assert len(server.plan_service.jobs) == 1
    apply = {"proposal_id": p["id"], **context}
    forged = {**apply, "option": 999}
    assert request(server, "POST", "/plan/assistant/tools/apply", json.dumps(forged), headers(server))[0] == 409
    assert request(server, "POST", "/plan/assistant/tools/apply", json.dumps(apply))[0] == 403
    service = server.plan_service
    with service.lock:
        service.active = "injected-busy"
    try:
        assert request(server, "POST", "/plan/assistant/tools/apply", json.dumps(apply), headers(server))[0] == 409
        assert service.tool_proposals[p["id"]]["state"] == "PROPOSED"
    finally:
        with service.lock:
            service.active = None
    code, _, raw = request(server, "POST", "/plan/assistant/tools/apply", json.dumps(apply), headers(server))
    assert code == 200, raw
    edited = json.loads(raw)
    assert edited["status"] == "EDIT_ACCEPTED"
    assert edited["job"]["parent_job_id"] == parent["id"]
    assert edited["job"]["publication"]["status"] == "PASS"
    assert edited["job"]["options"][0]["spatial_snapshot"]["source_digest"] == p["preview_child_digest"]
    assert edited["operation"]["transitions"] == ["PROPOSED", "APPROVED", "EXECUTING", "VERIFIED", "COMMITTED"]
    assert edited["job"]["assistant_tool_trace"]["id"] == p["id"]
    assert edited["job"]["options"][0]["spatial_snapshot"] == p["preview_snapshot"]
    code, _, repeated = request(server, "POST", "/plan/assistant/tools/apply", json.dumps(apply), headers(server))
    assert code == 200 and json.loads(repeated) == edited
    assert len(server.plan_service.jobs) == 2


def test_local_model_intent_uses_real_divider_operator_not_model_coordinates(server, monkeypatch):
    from building_ai.building_model.brief import PlanBrief
    from building_ai.building_model.plan import BuildingPlan
    from building_ai.design.wall_edit import DividerMove, move_divider
    from gateway import architect_assistant

    brief = PlanBrief.model_validate(payload(server))
    code, start = submit(server, brief.model_dump(mode="json"))
    assert code == 202
    parent_job = terminal(server, start["id"])
    assert parent_job["state"] == "COMPLETED"
    witness = None
    for option in parent_job["options"]:
        path = f"/plan/jobs/{start['id']}/files/option-{option['option']}/model.json"
        parent = BuildingPlan.model_validate_json(request(server, "GET", path)[2])
        for divider in option["editable_dividers"]:
            for delta in ("0.1", "-0.1"):
                command = DividerMove(parent_digest=parent.digest(), wall_id=divider["wall_id"], delta_m=delta)
                child, _ = move_divider(parent, brief, command)
                if child is not None:
                    role = divider["low_role"]
                    old = next(s for s in parent.floor.spaces if s.role == role)
                    new = next(s for s in child.floor.spaces if s.role == role)
                    witness = (option, role, old.element.element_id, new.area_m2() - old.area_m2())
                    break
            if witness:
                break
        if witness:
            break
    assert witness is not None
    option, role, selected, delta_area = witness
    intent = {"kind": "resize", "role": role, "delta_area_m2": str(delta_area)}
    response = {"questions": [], "intent": intent}

    def fake(path, body=None, timeout=5):
        if path == "/api/tags":
            return {"models": [{"name": "qwen3:8b"}]}
        assert body["model"] == "qwen3:8b"
        assert '"selected": true' in body["prompt"]
        return {"model": "qwen3:8b", "done": True, "response": json.dumps(response)}

    monkeypatch.setattr(architect_assistant, "ollama", fake)
    context = {"job_id": parent_job["id"], "option": option["option"],
               "parent_digest": option["spatial_snapshot"]["source_digest"]}
    data = {"message": "مساحت فضای منتخب را به مقدار مشخص تغییر بده", "history": [],
            "selected_space_id": selected, **context}
    response["questions"] = ["مقدار دقیق؟"]
    code, _, raw = request(server, "POST", "/plan/assistant/tools/propose", json.dumps(data), headers(server))
    assert code == 200 and json.loads(raw)["status"] == "CLARIFY"
    response["questions"] = []
    response["intent"] = {**intent, "wall_id": "fabricated"}
    assert request(server, "POST", "/plan/assistant/tools/propose", json.dumps(data), headers(server))[0] == 502
    response["intent"] = intent
    code, _, raw = request(server, "POST", "/plan/assistant/tools/propose", json.dumps(data), headers(server))
    assert code == 200, raw
    result = json.loads(raw)
    assert result["origin"] == "LOCAL_MODEL"
    assert result["status"] == "TOOL_PROPOSED"
    proposal = result["proposal"]
    assert proposal["tool"] == "DIVIDER_MOVE"
    ranking = proposal["ranking"]
    assert ranking["policy"] == "PARETO_THEN_LEXICOGRAPHIC_GOAL_FIRST"
    assert 1 <= ranking["frontier_count"] <= ranking["verified"] <= ranking["attempted"] <= 12
    assert ranking["selected_digest"] == proposal["preview_child_digest"]
    frontier = [row for row in ranking["candidates"] if row["nondominated"]]
    chosen = next(row for row in frontier if row["child_digest"] == ranking["selected_digest"])
    assert tuple(map(Decimal, chosen["objectives"])) == min(tuple(map(Decimal, row["objectives"])) for row in frontier)
    assert proposal["command"]["wall_id"] in {w["wall_id"] for w in option["editable_dividers"]}
    changed = next(c for c in proposal["changes"] if c["role"] == role)
    assert Decimal(changed["delta_area_m2"]) == delta_area
    assert len(server.plan_service.jobs) == 1
    apply = {"proposal_id": proposal["id"], **context}
    code, _, raw = request(server, "POST", "/plan/assistant/tools/apply", json.dumps(apply), headers(server))
    assert code == 200, raw
    edited = json.loads(raw)
    assert edited["status"] == "EDIT_ACCEPTED"
    assert edited["job"]["publication"]["status"] == "PASS"
    assert edited["job"]["options"][0]["spatial_snapshot"]["source_digest"] == proposal["preview_child_digest"]


def test_assistant_atomic_ordered_edit_sequence(server, tmp_path):
    from building_ai.building_model.brief import PlanBrief
    from building_ai.building_model.plan import BuildingPlan
    from building_ai.design.edit_sequence import EditSequence, replay_sequence
    from building_ai.design.room_swap import RoomSwap, swap_rooms
    from building_ai.design.wall_edit import (
        DividerMove,
        editable_dividers,
        move_divider,
    )
    from gateway.design_tool_assistant import LABELS
    from gateway.plan_archive import pack, unpack
    from gateway.study_archive import StudyArchive

    store = tmp_path / "tool-experience.sqlite3"
    server.plan_service.archive = StudyArchive(store)
    brief = PlanBrief.model_validate(payload(server))
    code, start = submit(server, brief.model_dump(mode="json"))
    assert code == 202
    job = terminal(server, start["id"])
    assert job["state"] == "COMPLETED"
    witness = None
    for option in job["options"]:
        path = f"/plan/jobs/{start['id']}/files/option-{option['option']}/model.json"
        parent = BuildingPlan.model_validate_json(request(server, "GET", path)[2])
        ids = {s.role: s.element.element_id for s in parent.floor.spaces}
        swap = RoomSwap(parent_digest=parent.digest(), first_space_id=ids["bedroom_a"],
                        second_space_id=ids["bedroom_b"])
        middle, _ = swap_rooms(parent, brief, swap)
        if middle is None:
            continue
        for wall in editable_dividers(middle):
            for delta in ("0.1", "-0.1"):
                move = DividerMove(parent_digest=middle.digest(), wall_id=wall["wall_id"], delta_m=delta)
                child, _ = move_divider(middle, brief, move)
                if child is None:
                    continue
                role = wall["low_role"]
                before = next(s for s in middle.floor.spaces if s.role == role)
                after = next(s for s in child.floor.spaces if s.role == role)
                witness = (option, parent, swap, middle, role, after.area_m2() - before.area_m2())
                break
            if witness:
                break
        if witness:
            break
    assert witness is not None, "A real two-operation witness is required"
    option, parent, swap, middle, role, delta = witness
    context = {"job_id": job["id"], "option": option["option"], "parent_digest": parent.digest()}
    prefix = "جای خواب A و خواب B را عوض کن"
    data = {"message": prefix + "؛ سپس " + prefix, "history": [],
            "selected_space_id": None, **context}
    code, _, raw = request(server, "POST", "/plan/assistant/tools/propose", json.dumps(data), headers(server))
    assert code == 200 and json.loads(raw)["status"] == "NO_SCOPED_PROPOSAL"
    # The first swap is feasible, but the second operation is outside the profile.
    data["message"] = prefix + "؛ سپس جای خواب A و گردش را عوض کن"
    code, _, raw = request(server, "POST", "/plan/assistant/tools/propose", json.dumps(data), headers(server))
    assert code == 200 and json.loads(raw)["status"] == "NO_SCOPED_PROPOSAL"
    assert len(server.plan_service.jobs) == 1
    direction = "افزایش" if delta > 0 else "کاهش"
    data["message"] = f"{prefix}؛ سپس مساحت {LABELS[role]} را {abs(delta):f} مترمربع {direction} بده"
    code, _, raw = request(server, "POST", "/plan/assistant/tools/propose", json.dumps(data), headers(server))
    assert code == 200, raw
    proposed = json.loads(raw)
    assert proposed["origin"] == "EXPLICIT_COMMAND"
    assert proposed["status"] == "TOOL_PROPOSED"
    p = proposed["proposal"]
    assert p["tool"] == "EDIT_SEQUENCE"
    assert len(p["command"]["steps"]) == 2
    assert p["command"]["steps"][0]["command"] == swap.model_dump(mode="json")
    assert p["command"]["steps"][1]["command"]["parent_digest"] == middle.digest()
    assert len(p["planning"]) == 2
    assert p["search"]["policy"] == "local_edit_search_v2"
    assert 0 < p["search"]["attempted"] <= p["search"]["trial_limit"] == 48
    assert p["experience"] == "NEW_SEARCH"
    assert p["preview_snapshot"]["problem_hash"] == parent.brief_sha256
    assert len(server.plan_service.jobs) == 1
    command = EditSequence.model_validate(p["command"])
    expected, evidence = replay_sequence(parent, brief, command)
    assert expected is not None and expected.digest() == p["preview_child_digest"]
    broken = json.loads(command.model_dump_json())
    broken["steps"][1]["command"]["parent_digest"] = parent.digest()
    with pytest.raises(ValueError, match="step parent digest"):
        replay_sequence(parent, brief, EditSequence.model_validate(broken))
    assert len(server.plan_service.jobs) == 1
    apply = {"proposal_id": p["id"], **context}
    code, _, raw = request(server, "POST", "/plan/assistant/tools/apply", json.dumps(apply), headers(server))
    assert code == 200, raw
    outcome = json.loads(raw)
    assert outcome["status"] == "EDIT_ACCEPTED"
    assert outcome["operation"]["state"] == "COMMITTED"
    assert outcome["experience_storage"] == "STORED"
    server.plan_service.archive = StudyArchive(store)
    code, _, raw = request(server, "POST", "/plan/assistant/tools/propose", json.dumps(data), headers(server))
    assert code == 200, raw
    remembered = json.loads(raw)["proposal"]
    assert remembered["experience"] == "EXACT_CASE_REVALIDATED"
    assert remembered["preview_child_digest"] == p["preview_child_digest"]
    assert remembered["id"] != p["id"]
    assert remembered["command"] == p["command"]
    assert outcome["evidence"] == evidence
    child_job = outcome["job"]
    assert child_job["result"]["mission"] == "EDIT-SEQUENCE-01"
    assert child_job["parent_job_id"] == job["id"]
    assert child_job["options"][0]["spatial_snapshot"] == p["preview_snapshot"]
    assert child_job["publication"]["status"] == "PASS"
    assert len(server.plan_service.jobs) == 2  # one final child, no intermediate jobs
    assert request(server, "GET", f"/plan/jobs/{child_job['id']}/files/option-1/plan.dxf")[0] == 200
    snapshot = pack(server.plan_service.root / child_job["id"] / "product", child_job, brief, 1)
    restored, _, publication, _ = unpack(snapshot, tmp_path / "restored-sequence")
    assert restored["id"] == child_job["id"] and publication["status"] == "PASS"
    assert BuildingPlan.model_validate_json((tmp_path / "restored-sequence/option-1/model.json").read_bytes()) == expected
    assert BuildingPlan.model_validate_json(request(
        server, "GET", f"/plan/jobs/{job['id']}/files/option-{option['option']}/model.json")[2]) == parent


def test_joint_area_goals_require_every_final_tolerance(server):
    from building_ai.building_model.brief import PlanBrief
    from building_ai.building_model.plan import BuildingPlan
    from building_ai.design.wall_edit import (
        DividerMove,
        editable_dividers,
        move_divider,
    )
    from gateway.design_tool_assistant import LABELS

    brief = PlanBrief.model_validate(payload(server))
    code, start = submit(server, brief.model_dump(mode="json"))
    assert code == 202
    job = terminal(server, start["id"])
    witness = None
    for option in job["options"]:
        path = f"/plan/jobs/{start['id']}/files/option-{option['option']}/model.json"
        parent = BuildingPlan.model_validate_json(request(server, "GET", path)[2])
        for wall in editable_dividers(parent):
            for delta in ("0.1", "-0.1"):
                command = DividerMove(parent_digest=parent.digest(), wall_id=wall["wall_id"], delta_m=delta)
                child, _ = move_divider(parent, brief, command)
                if child is None:
                    continue
                old = {s.role: s.area_m2() for s in parent.floor.spaces}
                new = {s.role: s.area_m2() for s in child.floor.spaces}
                goals = [(role, new[role] - old[role]) for role in (wall["low_role"], wall["high_role"])]
                witness = (option, parent, goals)
                break
            if witness:
                break
        if witness:
            break
    assert witness is not None
    option, parent, goals = witness
    def phrase(role, delta):
        direction = "افزایش" if delta > 0 else "کاهش"
        return f"مساحت {LABELS[role]} را {abs(delta):f} مترمربع {direction} بده"

    context = {"job_id": job["id"], "option": option["option"], "parent_digest": parent.digest()}
    data = {"message": "همزمان " + "؛ ".join(phrase(role, delta) for role, delta in goals)
            + "؛ خطای مجاز ۰ مترمربع", "history": [], "selected_space_id": None, **context}
    code, _, raw = request(server, "POST", "/plan/assistant/tools/propose", json.dumps(data), headers(server))
    assert code == 200, raw
    proposal = json.loads(raw)["proposal"]
    assert proposal["intent"]["kind"] == "joint"
    search = proposal["search"]
    assert search["complete_paths"] >= 1
    assert 0 < search["attempted"] <= 48
    assert all(Decimal(goal["error_m2"]) == 0 for goal in search["joint_goals"])
    assert len(server.plan_service.jobs) == 1
    impossible = {**data, "message": "همزمان " + "؛ ".join(phrase(role, Decimal(20)) for role, _ in goals)
                  + "؛ خطای مجاز ۰ مترمربع"}
    code, _, raw = request(server, "POST", "/plan/assistant/tools/propose", json.dumps(impossible), headers(server))
    assert code == 200 and json.loads(raw)["status"] == "NO_SCOPED_PROPOSAL"
    assert len(server.plan_service.jobs) == 1
    apply = {"proposal_id": proposal["id"], **context}
    code, _, raw = request(server, "POST", "/plan/assistant/tools/apply", json.dumps(apply), headers(server))
    assert code == 200, raw
    outcome = json.loads(raw)
    assert outcome["status"] == "EDIT_ACCEPTED"
    assert outcome["job"]["publication"]["status"] == "PASS"
    assert outcome["job"]["options"][0]["spatial_snapshot"] == proposal["preview_snapshot"]
    assert len(server.plan_service.jobs) == 2


def test_compound_search_backtracks_when_first_branch_is_blocked(monkeypatch):
    """Controlled search-logic fixture; actual geometry is covered by API tests."""
    from types import SimpleNamespace

    from gateway import design_tool_assistant as assistant

    def model(name):
        return SimpleNamespace(floor=SimpleNamespace(model_dump_json=lambda: name), digest=lambda: name)

    root, blocked, alternative, final = map(model, ("root", "blocked", "alternative", "final"))
    first = assistant.ResizeIntent(kind="resize", role="bedroom_a", delta_area_m2="1")
    second = assistant.ResizeIntent(kind="resize", role="bedroom_b", delta_area_m2="-1")
    sequence = assistant.SequenceIntent(kind="sequence", steps=(first, second))
    branches = {
        ("root", "bedroom_a"): [("DIVIDER_MOVE", "first-choice", blocked, {}),
                                ("DIVIDER_MOVE", "alternative", alternative, {})],
        ("blocked", "bedroom_b"): [],
        ("alternative", "bedroom_b"): [("DIVIDER_MOVE", "finish", final, {})],
    }

    def candidates(parent, _brief, intent, limit):
        result = branches[(parent.digest(), intent.role)]
        assert limit > 0
        return result, max(1, len(result))

    def finish(_parent, _brief, path):
        assert [step[1] for step in path] == ["alternative", "finish"]
        return "EDIT_SEQUENCE", "verified-chain-fixture", path[-1][2], {}

    monkeypatch.setattr(assistant, "primitive_candidates", candidates)
    monkeypatch.setattr(assistant, "_finish_chain", finish)
    result = assistant.search_compound(root, None, sequence)
    assert result[2] is final
    assert result[3]["search"]["dead_ends"] == 1
    assert result[3]["search"]["alternatives_explored"] == 1
    assert result[3]["search"]["attempted"] == 4
    assert result[3]["planning"][0]["chosen_child_digest"] == "alternative"



@pytest.mark.parametrize("line_cycle", [False, True])
def test_chamfered_site_interior_envelope_and_native_export(server, line_cycle):
    import io

    import ezdxf
    from shapely.geometry import Polygon

    points = [(100000, 200000), (110000, 200000), (110000, 208000),
              (108000, 209000), (102000, 209000), (100000, 208000)]
    drawing = ezdxf.new()
    drawing.units = 4
    if line_cycle:
        for a, b in zip(points, points[1:] + points[:1], strict=True):
            drawing.modelspace().add_line(a, b)
    else:
        drawing.modelspace().add_lwpolyline(points, close=True)
    stream = io.StringIO()
    drawing.write(stream)
    h = headers(server)
    h.update({"Content-Type": "application/octet-stream", "X-Input-Filename": b"chamfered.dxf".hex()})
    status, _, raw = request(server, "POST", "/plan/inputs", stream.getvalue().encode(), h)
    assert status == 200
    report = json.loads(raw)
    candidate = report["site_candidate"]
    witness = report["evidence"]["site_scale_witness"]
    assert witness["status"] == "PASS"
    assert witness["scope"] == "INTERIOR_RECTANGLE_ONLY"
    assert Decimal(witness["parcel_area_m2"]) == Decimal(88)
    assert [Decimal(candidate[key]) for key in ("width_m", "length_m")] == [10, 8]
    from building_ai.drawing.site_scale_witness import inspect_scale_witness

    forged = dict(candidate, origin_raw=["95000", "200000"])
    assert inspect_scale_witness(stream.getvalue().encode(), forged, interior=True)["status"] != "PASS"
    draft = payload(server)
    draft["site_ref"] = candidate["site_ref"]
    status, start = submit(server, draft)
    assert status == 202
    job = terminal(server, start["id"])
    assert job["publication"]["status"] == "PASS"
    assert job["site_binding"]["source_sha256"] == report["source"]["sha256"]
    assert job["site_scale_witness"]["scope"] == "INTERIOR_RECTANGLE_ONLY"
    native = f"/plan/jobs/{job['id']}/files/option-{job['options'][0]['option']}/plan-source-xy.dxf"
    status, _, exported = request(server, "GET", native)
    assert status == 200
    readback = ezdxf.read(io.StringIO(exported.decode("utf-8")))
    (site,) = readback.modelspace().query('LWPOLYLINE[layer=="SITE"]')
    actual = Polygon(site.get_points("xy"))
    assert Polygon(points).covers(actual)
    assert actual.area == 80_000_000
    (source_parcel,) = readback.modelspace().query('LWPOLYLINE[layer=="PARCEL_SOURCE"]')
    assert Polygon(source_parcel.get_points("xy")).equals(Polygon(points))
    draft["layout_strategy"] = "COMPACT_SEARCH"
    draft["entry_center"]["x"] = "0.6"
    assert submit(server, draft)[0] == 400
    draft["entry_center"]["x"] = "5.5"
    status, start = submit(server, draft)
    assert status == 202
    compact = terminal(server, start["id"])
    assert compact["state"] == "COMPLETED"
    assert compact["publication"]["status"] == "PASS"
    assert compact["result"]["strategy"]["policy"] == "COMPACT_SEARCH"
    option = compact["options"][0]["option"]
    status, _, cad = request(server, "GET", f"/plan/jobs/{compact['id']}/files/option-{option}/plan-source-xy.dxf")
    assert status == 200
    doc = ezdxf.read(io.StringIO(cad.decode("utf-8")))
    assert not doc.audit().errors
    assert len(doc.modelspace().query('TEXT[layer=="DIMENSIONS"]')) == 2
    assert len(doc.modelspace().query('ARC[layer=="DOOR_SYMBOLS"]')) >= 1
    for room in doc.modelspace().query('LWPOLYLINE[layer=="ROOMS"]'):
        assert Polygon(points).covers(Polygon(room.get_points("xy")))
    candidate = report["polygon_candidate"]
    assert report["polygon_site_witness"]["scope"] == "POLYGON_DOMAIN"
    draft["site_ref"] = candidate["site_ref"]
    draft["layout_strategy"] = "POLYGON_SEARCH"
    draft["project"]["site"].update(width_m=candidate["width_m"], length_m=candidate["length_m"])
    draft["entry_center"] = {"x": candidate["suggested_entry_m"], "y": candidate["suggested_entry_y_m"]}
    status, start = submit(server, draft)
    assert status == 202
    polygon_job = terminal(server, start["id"])
    assert polygon_job["publication"]["status"] == "PASS"
    assert polygon_job["options"]
    assert polygon_job["site_scale_witness"]["scope"] == "POLYGON_DOMAIN"
    option = polygon_job["options"][0]["option"]
    status, _, cad = request(server, "GET", f"/plan/jobs/{polygon_job['id']}/files/option-{option}/plan-source-xy.dxf")
    assert status == 200
    doc = ezdxf.read(io.StringIO(cad.decode("utf-8")))
    (site,) = doc.modelspace().query('LWPOLYLINE[layer=="SITE"]')
    assert Polygon(site.get_points("xy")).equals(Polygon(points))
    if line_cycle:
        drawing.modelspace().delete_entity(list(drawing.modelspace())[-1])
        stream = io.StringIO()
        drawing.write(stream)
        status, _, raw = request(server, "POST", "/plan/inputs", stream.getvalue().encode(), h)
        assert status == 200 and json.loads(raw)["site_candidate"] is None


def test_learned_endpoint_requires_provider_and_csrf(server, monkeypatch):
    monkeypatch.delenv("BUILDING_AI_TEXT2FLOORPLAN", raising=False)
    status, _, data = request(server, "GET", "/plan/learned/status")
    assert status == 200 and json.loads(data)["status"] == "NOT_CONFIGURED"
    body = json.dumps({"site_ref": "unregistered", "entry_x_m": 2, "entry_y_m": 0})
    assert request(server, "POST", "/plan/learned", body, {"Content-Type": "application/json"})[0] == 403
    assert request(server, "POST", "/plan/learned", body, headers(server))[0] == 503
    assert not server.plan_service.learned_jobs and not server.plan_service.jobs


def test_reference_status_and_missing_index_block_submission(server, tmp_path, monkeypatch):
    from building_ai.design import resplan_reference

    monkeypatch.setattr(resplan_reference, "INDEX", tmp_path / "missing.json")
    status, _, data = request(server, "GET", "/plan/resplan/status")
    assert status == 200 and json.loads(data) == {"status": "NOT_CONFIGURED"}
    brief = payload(server)
    brief["layout_strategy"] = "RESPLAN_SEARCH"
    status, _ = submit(server, brief)
    assert status == 503
    assert not server.plan_service.jobs


def test_site_first_real_upload_native_download(server, monkeypatch):
    """Actual HTTP parcel -> native room search -> checked CAD, without ML."""
    import hashlib
    import io

    import ezdxf
    from shapely.geometry import Polygon

    from building_ai.providers import text2floorplan

    monkeypatch.setattr(text2floorplan, "configuration", lambda: None)
    points = [(100000, 200000), (120000, 200000), (120000, 210000),
              (115000, 214000), (105000, 214000), (100000, 210000)]
    drawing = ezdxf.new()
    drawing.units = 4
    drawing.modelspace().add_lwpolyline(points, close=True)
    stream = io.StringIO()
    drawing.write(stream)
    source = stream.getvalue().encode()
    status, _, data = request(server, "POST", "/plan/inputs", source, {
        **headers(server), "Content-Type": "application/octet-stream", "X-Input-Filename": b"site.dxf".hex()})
    assert status == 200
    site = json.loads(data)["polygon_candidate"]
    body = {"site_ref": site["site_ref"], "entry_x_m": site["suggested_entry_m"],
            "entry_y_m": site["suggested_entry_y_m"], "engine": "SITE_NATIVE",
            "program": {"target_clear_m2": 135, "bedrooms": 2, "bathrooms": 1, "balconies": 1}}
    status, _, data = request(server, "POST", "/plan/learned", json.dumps(body), headers(server))
    assert status == 202, data
    ident = json.loads(data)["id"]
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        _, _, data = request(server, "GET", f"/plan/learned/{ident}")
        job = json.loads(data)
        if job["state"] != "RUNNING":
            break
        time.sleep(.04)
    assert job["state"] == "COMPLETED", repr({"search": job.get("search"), "error": job.get("error")})
    report = job["report"]
    assert report["engine"] == "SITE_NATIVE" and report["model"] is None
    assert report["source_sha256"] == hashlib.sha256(source).hexdigest()
    assert report["site_design"]["parcel_geometry_used_before_room_generation"]
    assert report["furniture"]["placed_count"] >= 5
    assert not report["concept_review"]["rooms_requiring_bedroom_transit"]
    status, _, native = request(server, "GET", f"/plan/learned/{ident}/files/plan-source-xy.dxf")
    assert status == 200
    doc = ezdxf.read(io.StringIO(native.decode()))
    assert doc.units == 4 and not doc.audit().errors
    original = Polygon(points)
    (boundary,) = doc.modelspace().query('LWPOLYLINE[layer=="SITE"]')
    assert Polygon(boundary.get_points("xy")).equals(original)
    for layer in ("A-ROOM", "A-WALL", "A-FURN"):
        entities = doc.modelspace().query(f'LWPOLYLINE[layer=="{layer}"]')
        assert entities
        assert all(original.covers(Polygon(e.get_points("xy"))) for e in entities)
    assert not server.plan_service.jobs  # no old-engine fallback


def test_off_grid_unit_confirmation_preserves_source_and_native_generation(server):
    """Unit selection is not a solver-grid test; confirmed CAD stays exact."""
    import io

    import ezdxf
    from shapely.geometry import Polygon

    points = [(100123, 200456), (120154, 200456), (120154, 214493), (100123, 214493)]
    drawing = ezdxf.new()
    drawing.units = 0  # user must establish actual units
    drawing.modelspace().add_lwpolyline(points, close=True)
    stream = io.StringIO()
    drawing.write(stream)
    source = stream.getvalue().encode()
    h = {**headers(server), "Content-Type": "application/octet-stream",
         "X-Input-Filename": b"off-grid.dxf".hex()}
    status, _, data = request(server, "POST", "/plan/inputs", source, h)
    assert status == 200
    report = json.loads(data)
    assert report["site_candidate"] is None and not report.get("polygon_candidate")
    millimetres = next(o for o in report["evidence"]["site_unit_options"] if o["unit"] == 4)
    assert Decimal(millimetres["width_m"]) == Decimal("20.031")
    assert millimetres["native_size"] and not millimetres["grid_eligible"]
    # Even genuinely unsupported dimensions admit explicit measurement,
    # but not a design reference or an unrelated fallback plan.
    status, _, data = request(server, "POST", "/plan/inputs", source, {**h, "X-Site-Units": "6"})
    assert status == 200
    report = json.loads(data)
    witness = report["evidence"]["site_scale_witness"]
    assert witness["scope"] == "PARCEL_MEASUREMENT_ONLY" and witness["unit_basis"] == "USER_CONFIRMED"
    assert witness["status"] == "PASS" and Decimal(witness["width_m"]) == 20031
    assert report["site_candidate"] is None and not report.get("polygon_candidate")
    assert not server.plan_service.site_refs
    status, _, data = request(server, "POST", "/plan/inputs", source, {**h, "X-Site-Units": "4"})
    assert status == 200
    report = json.loads(data)
    site = report["polygon_candidate"]
    witness = report["polygon_site_witness"]
    assert witness["unit_basis"] == "USER_CONFIRMED" and witness["scope"] == "POLYGON_DOMAIN"
    assert Decimal(site["width_m"]) == Decimal("20.1")  # computation frame only
    assert max(Decimal(p[0]) for p in site["parcel_vertices_m"]) == Decimal("20.031")
    assert max(Decimal(p[1]) for p in site["parcel_vertices_m"]) == Decimal("14.037")
    body = {"site_ref": site["site_ref"], "entry_x_m": site["suggested_entry_m"],
            "entry_y_m": site["suggested_entry_y_m"], "engine": "SITE_NATIVE",
            "program": {"target_clear_m2": 135}}
    status, _, data = request(server, "POST", "/plan/learned", json.dumps(body), headers(server))
    assert status == 202, data
    ident = json.loads(data)["id"]
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        _, _, data = request(server, "GET", f"/plan/learned/{ident}")
        job = json.loads(data)
        if job["state"] != "RUNNING":
            break
        time.sleep(.04)
    assert job["state"] == "COMPLETED", repr({"error": job.get("error"), "search": job.get("search")})
    status, _, native = request(server, "GET", f"/plan/learned/{ident}/files/plan-source-xy.dxf")
    assert status == 200
    doc = ezdxf.read(io.StringIO(native.decode()))
    (boundary,) = doc.modelspace().query('LWPOLYLINE[layer=="SITE"]')
    assert doc.units == 4 and Polygon(boundary.get_points("xy")).equals(Polygon(points))
