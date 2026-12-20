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
