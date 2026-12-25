"""Authored vector fixture exercises independent gate, placement, CAD, and rejection."""
import copy
from itertools import pairwise
from pathlib import Path

import pytest


def fixture():
    # Coordinates in upstream convention (pixels, Y down), 1 px = .05 m.
    # An L-shaped living area and staggered bedrooms, not a two-band solver.
    regions = [
        ("living", [(0,0),(120,0),(120,60),(80,60),(80,120),(0,120)]),
        ("kitchen", [(120,0),(180,0),(180,60),(120,60)]),
        ("bedroom", [(80,60),(160,60),(160,140),(80,140)]),
        ("bedroom", [(0,120),(80,120),(80,200),(0,200)]),
        ("bathroom", [(80,140),(120,140),(120,200),(80,200)]),
        ("balcony", [(160,60),(200,60),(200,140),(160,140)]),
    ]
    rooms = [{"room_id": i, "type": role, "polygon": ring} for i,(role,ring) in enumerate(regions)]
    # Divide shared wall boundaries into atomic line segments and determine
    # their ownership independently using the authored room polygons.
    from shapely.geometry import LineString, Polygon
    from shapely.ops import unary_union

    polygons = [Polygon(ring) for _, ring in regions]
    cuts = unary_union([p.boundary for p in polygons])
    walls = []
    for line in cuts.geoms:
        points = list(line.coords)
        for a,b in pairwise(points):
            part = LineString([a,b])
            owners = [n for n,p in enumerate(polygons) if p.boundary.covers(part)]
            walls.append({"wall_id": f"w{len(walls)}", "reference_line": [a,b],
                          "owner_room_ids": owners, "thickness_m": .2,
                          "host": "shared_wall" if len(owners)==2 else "exterior_wall"})
    openings = []

    def make(kind, a, b=None):
        pair = {a,b} if b is not None else {a}
        wall = next(w for w in walls if set(w["owner_room_ids"])==pair and
                    LineString(w["reference_line"]).length>=20)
        line = LineString(wall["reference_line"])
        points = [tuple(line.interpolate(v,normalized=True).coords[0]) for v in (.25,.75)]
        openings.append({"type":kind,"owner_room_id":a,"target_room_id":b,
                         "wall_id":wall["wall_id"],"host":wall["host"],
                         "reference_line": points,"width_m":LineString(points).length*.05})
    make("front_door",0)
    make("door",0,1)
    make("door",0,2)
    make("door",0,3)
    make("door",2,4)
    make("door",2,5)
    for n in (0,1,2,3,4):
        # choose separate exterior host for living window
        if n==0:
            continue
        make("window",n)
    return {"schema_version":"1.0","coordinate_system":"raw_canvas_px","pixel_to_meter":.05,
            "rooms":rooms,"walls":walls,"openings":openings,"railings":[]}


def test_learned_geometry_native_cad(monkeypatch):
    pytest.importorskip("shapely")
    ezdxf = pytest.importorskip("ezdxf")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    from io import StringIO

    from shapely.geometry import Polygon

    from building_ai.design.learned_placement import place_learned
    from building_ai.exporters.learned_cad import export_learned_dxf, learned_svg
    from building_ai.verification.learned_plan import (
        check_learned_vector,
        verify_placement,
    )

    raw = fixture()
    plan = check_learned_vector(raw)
    site = Polygon([(0,0),(20,0),(20,10),(15,14),(5,14),(0,10)])
    placed = place_learned(site, plan, (7,0))
    assert placed["footprint"].area == pytest.approx(plan["footprint"].area)
    assert site.covers(placed["footprint"])
    assert verify_placement(site, placed)["status"] == "CONCEPT_GEOMETRY_PASS"
    svg = learned_svg(site, placed, 20, 14)
    assert b"#c6d3db" in svg and b"fill=\"white\"" not in svg
    native = export_learned_dxf(site, placed, {"scale_to_m":"0.001","origin_raw":["100000","200000"]}, 4)
    cad = ezdxf.read(StringIO(native.decode()))
    assert cad.units == 4 and not cad.audit().errors
    assert len(cad.modelspace().query('LINE[layer=="A-GLAZ"]')) >= 3
    assert len(cad.modelspace().query('LWPOLYLINE[layer=="A-ROOM"]')) == 6
    assert len(cad.modelspace().query('ARC[layer=="A-DOOR"]')) >= 1
    assert b" A " in svg and b"Bedroom 1" in svg and b"Bedroom 2" in svg
    with pytest.raises(ValueError,match="No undistorted"):
        place_learned(Polygon([(0,0),(4,0),(4,4),(0,4)]),plan,(2,0))
    bad = copy.deepcopy(raw)
    bad["openings"] = bad["openings"][:-5]
    with pytest.raises(ValueError):
        check_learned_vector(bad)


def test_learned_job_boundary_and_failure(tmp_path, monkeypatch):
    """Subprocess contract test; authored vectors, NOT a neural inference test."""
    pytest.importorskip("shapely")
    pytest.importorskip("ortools")
    pytest.importorskip("ezdxf")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))

    import json
    import sys

    from building_ai.providers import text2floorplan
    from gateway.learned_study import learned_file, learned_state, submit_learned
    from gateway.plan_service import PlanError, PlanService

    service = PlanService()
    try:
        witness = {"scope": "POLYGON_DOMAIN", "insunits": 6}
        binding = {"width_m": "20", "length_m": "14", "origin_raw": ["100","200"],
                   "scale_to_m": "1", "source_sha256": "a"*64,
                   "parcel_vertices_m": [[0,0],[20,0],[20,10],[15,14],[5,14],[0,10]]}
        service.site_refs["test"] = binding, witness
        payload = {"site_ref": "test", "entry_x_m": 7, "entry_y_m": 0}
        monkeypatch.setattr(text2floorplan, "configuration", lambda: None)
        with pytest.raises(PlanError) as err:
            submit_learned(service, payload)
        assert err.value.status == 503
        monkeypatch.setattr(text2floorplan, "configuration", lambda: (tmp_path,))
        vector = fixture()
        # Emulate the stripped Windows identity environment in the laptop log.
        for key in ("USERNAME", "USER", "LOGNAME", "LNAME"):
            monkeypatch.delenv(key, raising=False)
        monkeypatch.setenv("HF_TOKEN", "test-token-must-not-be-inherited")

        def mock_command(config, attempt, seed, prompt):
            # Real subprocess emitting a test vector; exercise orchestration and
            # readback without downloading weights in ordinary CI.
            script = (
                "import os, sys, getpass; from pathlib import Path; "
                "sys.modules['pwd'] = None; assert getpass.getuser() == 'building-ai', 'identity mismatch'; "
                "assert 'HF_TOKEN' not in os.environ; "
                f"assert Path(os.environ['TORCHINDUCTOR_CACHE_DIR']).samefile(Path({str(attempt.parent / 'torch-cache')!r})), 'cache location mismatch'; "
                f"Path({str(attempt / 'floorplan_test.json')!r}).write_text({json.dumps(vector)!r})"
            )
            return [sys.executable, "-c", script]

        monkeypatch.setattr(text2floorplan, "command", mock_command)
        start = submit_learned(service, payload)
        thread = service.study_thread
        if thread:
            thread.join(timeout=20)
        result = learned_state(service, start["id"])
        assert result["state"] == "COMPLETED", (result, [
            learned_file(service, start["id"], f"attempt-{n}-stderr.log")[0].decode("utf-8", errors="replace")
            for n in range(1, len(result["attempts"]) + 1)
        ])
        assert len(result["options"]) == 1 and len(result["attempts"]) == 2
        assert result["attempts"][1]["status"] == "DUPLICATE"
        assert result["report"]["furniture"] == "NOT_GENERATED"
        assert result["report"]["source_sha256"] == binding["source_sha256"]
        assert learned_file(service, start["id"], "plan-source-xy.dxf")[0]
        assert service.active is None
        # Invalid model output cannot silently fall back to the old solver.
        vector["openings"] = []
        start = submit_learned(service, payload)
        thread = service.study_thread
        if thread:
            thread.join(timeout=20)
        result = learned_state(service, start["id"])
        assert result["state"] == "NO_SOLUTION", result
        assert len(result["attempts"]) == 2 and not service.jobs
        with pytest.raises(PlanError):
            learned_file(service, start["id"], "plan-source-xy.dxf")
        assert all(a["phase"] == "GEOMETRY_CHECK" for a in result["attempts"])
        assert service.active is None

        # A nonzero child exit, unlike a valid vector rejected by geometry,
        # is a runtime failure, not a finding of geometric infeasibility.
        monkeypatch.setattr(text2floorplan, "command", lambda *args: [
            sys.executable, "-c", "raise SystemExit(1)"])
        start = submit_learned(service, payload)
        thread = service.study_thread
        if thread:
            thread.join(timeout=20)
        result = learned_state(service, start["id"])
        assert result["state"] == "FAILED", result
        assert all(a["status"] == "ERROR" and a["phase"] == "MODEL_EXECUTION" for a in result["attempts"])
        assert not service.jobs and service.active is None
        with pytest.raises(PlanError):
            learned_file(service, start["id"], "plan-source-xy.dxf")
    finally:
        service.close()


def test_learned_program_contract_and_measured_review():
    pytest.importorskip("shapely")
    from shapely.geometry import box

    from building_ai.building_model.learned_brief import LearnedBrief
    from building_ai.verification.learned_plan import check_learned_vector
    from building_ai.verification.learned_review import review_learned

    request = LearnedBrief.parse({"bedrooms": 3, "bathrooms": 2, "balconies": 2,
                                  "size": "large", "target_clear_m2": 150})
    assert request.prompt() == "A large 3-bedroom apartment with 2 bathrooms and 2 balconies."
    for invalid in ({"bedrooms": True}, {"bedrooms": 9}, {"size": "not supported"},
                    {"target_clear_m2": float("nan")}, {"prompt": "free text"}, {"min_kitchen_m2": -1}):
        with pytest.raises(ValueError):
            LearnedBrief.parse(invalid)
    raw = fixture()
    with pytest.raises(ValueError, match="Program mismatch"):
        check_learned_vector(raw, bedrooms=request.bedrooms, bathrooms=request.bathrooms)
    plan = check_learned_vector(raw)
    site = box(-30, -30, 30, 30)
    area = sum(p.area for _, p in plan["rooms"].values())
    brief = LearnedBrief.parse({"target_clear_m2": area + 5})
    review = review_learned(plan, site, brief)
    assert review["target_absolute_error_m2"] == pytest.approx(5)
    assert review["rooms_without_direct_exterior_window"]
    assert review["rooms_requiring_bedroom_transit"]
    assert review["architectural_quality"] == "UNVERIFIED"
    with pytest.raises(ValueError, match="below requested"):
        review_learned(plan, site, LearnedBrief.parse({"min_kitchen_m2": 50}))


def test_learned_job_compares_two_measured_options(tmp_path, monkeypatch):
    """Real process transport and two authored vectors, not model inference."""
    pytest.importorskip("shapely")
    pytest.importorskip("ortools")
    import json
    import sys

    from shapely.geometry import Polygon

    from building_ai.providers import text2floorplan
    from building_ai.verification.learned_plan import check_learned_vector
    from gateway.learned_study import learned_file, learned_state, submit_learned
    from gateway.plan_service import PlanError, PlanService

    service = PlanService()
    try:
        witness = {"scope": "POLYGON_DOMAIN", "insunits": 6}
        binding = {"width_m": "20", "length_m": "14", "origin_raw": ["100","200"],
                   "scale_to_m": "1", "source_sha256": "b"*64,
                   "parcel_vertices_m": [[0,0],[20,0],[20,10],[15,14],[5,14],[0,10]]}
        service.site_refs["test"] = binding, witness
        large = fixture()
        small = copy.deepcopy(large)
        small["pixel_to_meter"] *= .9
        for opening in small["openings"]:
            opening["width_m"] *= .9
        area = sum(p.area for _, p in check_learned_vector(large)["rooms"].values())
        payload = {"site_ref": "test", "entry_x_m": 7, "entry_y_m": 0,
                   "program": {"size": "large", "target_clear_m2": area}}
        prompts = []
        monkeypatch.setattr(text2floorplan, "configuration", lambda: (tmp_path,))

        def command(config, attempt, seed, prompt):
            prompts.append(prompt)
            vector = small if seed == 42 else large
            script = (f"from pathlib import Path; Path({str(attempt / 'floorplan_test.json')!r})"
                      f".write_text({json.dumps(vector)!r})")
            return [sys.executable, "-c", script]

        monkeypatch.setattr(text2floorplan, "command", command)
        with pytest.raises(PlanError) as error:
            submit_learned(service, {**payload, "program": {"size": "giant"}})
        assert error.value.status == 400
        job = submit_learned(service, payload)
        thread = service.study_thread
        if thread:
            thread.join(timeout=20)
        result = learned_state(service, job["id"])
        assert result["state"] == "COMPLETED", result
        assert prompts == ["A large 2-bedroom apartment with 1 bathroom and 1 balcony."] * 2
        assert len(result["options"]) == len(result["attempts"]) == 2, result
        assert result["report"]["requested_seed"] == 137, result
        assert result["report"]["concept_review"]["target_absolute_error_m2"] == pytest.approx(0)
        assert result["report"]["direct_exterior_approach"] == "PASS"
        comparison = json.loads(learned_file(service, job["id"], "comparison.json")[0])
        assert len(comparison["options"]) == 2
        for option in result["options"]:
            assert learned_file(service, job["id"], option["files"]["plan-source-xy.dxf"])[0]
            assert option["report"]["footprint_area_m2"] < Polygon(binding["parcel_vertices_m"]).area
        assert learned_file(service, job["id"], "plan-source-xy.dxf")[0] == learned_file(
            service, job["id"], result["options"][0]["files"]["plan-source-xy.dxf"])[0]

        # Explicit impossible area requirements must not be hidden by choosing
        # a plan that simply fits inside the site.
        job = submit_learned(service, {**payload, "program": {"min_kitchen_m2": 100}})
        thread = service.study_thread
        if thread:
            thread.join(timeout=20)
        result = learned_state(service, job["id"])
        assert result["state"] == "NO_SOLUTION", result
        assert all("below requested" in a["reason"] for a in result["attempts"])
        with pytest.raises(PlanError):
            learned_file(service, job["id"], "plan-source-xy.dxf")
    finally:
        service.close()


def test_learned_actual_http_upload_and_native_options(tmp_path, monkeypatch):
    """Loopback upload -> model adapter test process -> checked CAD readback."""
    pytest.importorskip("shapely")
    pytest.importorskip("ortools")
    import hashlib
    import io
    import json
    import sys
    import threading
    import time
    from http.client import HTTPConnection

    import ezdxf
    from shapely.geometry import Polygon

    from building_ai.providers import text2floorplan
    from gateway.dxf_web_app import create_server

    vector = fixture()
    monkeypatch.setattr(text2floorplan, "configuration", lambda: (tmp_path,))

    def command(config, attempt, seed, prompt):
        assert prompt == "A large 2-bedroom apartment with 1 bathroom and 1 balcony."
        return [sys.executable, "-c", (
            f"from pathlib import Path; Path({str(attempt / 'floorplan_test.json')!r})"
            f".write_text({json.dumps(vector)!r})")]

    monkeypatch.setattr(text2floorplan, "command", command)
    points = [(100000, 200000), (120000, 200000), (120000, 210000),
              (115000, 214000), (105000, 214000), (100000, 210000)]
    drawing = ezdxf.new()
    drawing.units = 4
    drawing.modelspace().add_lwpolyline(points, close=True)
    stream = io.StringIO()
    drawing.write(stream)
    source = stream.getvalue().encode()
    with create_server(0, plan_studio=True) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            def call(method, path, body=None, headers=None):
                connection = HTTPConnection("127.0.0.1", server.server_port, timeout=15)
                try:
                    connection.request(method, path, body=body, headers=headers or {})
                    response = connection.getresponse()
                    return response.status, response.read()
                finally:
                    connection.close()

            _, session = call("GET", "/session")
            headers = {"Origin": f"http://127.0.0.1:{server.server_port}",
                       "X-CSRF-Token": json.loads(session)["csrf"]}
            status, data = call("POST", "/plan/inputs", source, {
                **headers, "Content-Type": "application/octet-stream", "X-Input-Filename": b"hex.dxf".hex()})
            assert status == 200
            report = json.loads(data)
            site = report["polygon_candidate"]
            program = {"size": "large", "bedrooms": 2, "bathrooms": 1, "balconies": 1}
            status, body = call("POST", "/plan/learned", json.dumps({
                "site_ref": site["site_ref"], "entry_x_m": site["suggested_entry_m"],
                "entry_y_m": site["suggested_entry_y_m"], "program": program,
            }), {**headers, "Content-Type": "application/json"})
            assert status == 202, body
            ident = json.loads(body)["id"]
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                _, body = call("GET", f"/plan/learned/{ident}")
                result = json.loads(body)
                if result["state"] != "RUNNING":
                    break
                time.sleep(.02)
            assert result["state"] == "COMPLETED", result
            assert result["report"]["source_sha256"] == hashlib.sha256(source).hexdigest()
            assert result["report"]["program"]["size"] == "large"
            assert len(result["attempts"]) == 2 and len(result["options"]) == 1
            status, native = call("GET", f"/plan/learned/{ident}/files/plan-source-xy.dxf")
            assert status == 200
            read = ezdxf.read(io.StringIO(native.decode()))
            assert read.units == 4 and not read.audit().errors
            (boundary,) = read.modelspace().query('LWPOLYLINE[layer=="SITE"]')
            assert Polygon(boundary.get_points("xy")).equals(Polygon(points))
            for room in read.modelspace().query('LWPOLYLINE[layer=="A-ROOM"]'):
                assert Polygon(points).covers(Polygon(room.get_points("xy")))
            assert not server.plan_service.jobs  # no geometric fallback
        finally:
            server.shutdown()
            thread.join()
