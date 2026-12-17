"""DWG admission and provenance; native binary acceptance is a separate CI script."""

import io
from hashlib import sha256
from pathlib import Path

import ezdxf
import pytest

from building_ai.drawing.universal_input import (
    catalog,
    inspect_input,
    witness_matches_source,
)


@pytest.fixture(autouse=True)
def gateway_path(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))


def fixture_dxf(unit=4, factor=1000, *, lines=False):
    doc = ezdxf.new("R2000")
    doc.units = unit
    points = [(100*factor, 200*factor), (110*factor, 200*factor),
              (110*factor, 208*factor), (100*factor, 208*factor)]
    if lines:
        for a, b in zip(points, points[1:] + points[:1], strict=True):
            doc.modelspace().add_line(a, b, dxfattribs={"layer": "SITE"})
    else:
        doc.modelspace().add_lwpolyline(points, close=True, dxfattribs={"layer": "SITE"})
    stream = io.StringIO()
    doc.write(stream)
    return stream.getvalue().encode()


def inspect(raw, reader):
    from gateway.dxf_file_job import build_dxf_outputs

    return inspect_input(raw, "زمین.dwg", dxf_reader=build_dxf_outputs,
                         brief_validator=None, dwg_reader=reader)


def test_dwg_unavailable_is_not_geometry():
    report = inspect(b"AC1018fake", None)
    assert report["status"] == "ADAPTER_REQUIRED"
    assert report["site_candidate"] is None
    assert {row["extension"]: row["status"] for row in catalog()["formats"]}[".dwg"] == "ADAPTER_REQUIRED"


def test_decoded_geometry_and_original_hash_chain():
    # Adapter injection tests provenance contract, not DWG binary support.
    raw = b"AC1018test-double"
    decoded = fixture_dxf()
    report = inspect(raw, lambda _: decoded)
    assert report["source"]["sha256"] == sha256(raw).hexdigest()
    candidate = report["site_candidate"]
    assert float(candidate["width_m"]) == 10 and float(candidate["length_m"]) == 8
    witness = report["evidence"]["site_scale_witness"]
    assert witness["source_sha256"] == sha256(decoded).hexdigest()
    assert witness_matches_source(witness, sha256(raw).hexdigest())
    assert not witness_matches_source(witness, sha256(decoded).hexdigest())
    assert not witness_matches_source({**witness, "source_sha256": "0"*64}, sha256(raw).hexdigest())
    from gateway.plan_service import PlanService

    plans = PlanService()
    try:
        registered = plans.register_site(report)
        ref = registered["site_candidate"]["site_ref"]
        assert plans.site_refs[ref][0]["source_sha256"] == sha256(raw).hexdigest()
    finally:
        plans.close()


def test_bad_dwgs_do_not_create_geometry(tmp_path):
    from gateway.dwg_adapter import read_dwg

    with pytest.raises(ValueError, match="signature"):
        read_dwg(b"not DWG", tmp_path/"no-executable")
    with pytest.raises(ValueError):
        read_dwg(b"AC1018bad", tmp_path/"no-executable")
    with pytest.raises(ValueError):
        inspect(b"AC1018bad", lambda _: b"invalid DXF")




@pytest.mark.parametrize("calibrate", [False, True])
def test_http_dwg_source_reaches_real_solver(monkeypatch, tmp_path, calibrate):
    """Only native decoding is replaced; HTTP, geometry and solver are real."""
    import json
    import threading
    import time
    from http.client import HTTPConnection

    pytest.importorskip("ortools")
    pytest.importorskip("shapely")
    from gateway import dxf_web_app

    raw = b"AC1032sample-double"
    monkeypatch.setattr(dxf_web_app, "converter", lambda: tmp_path/"reader")
    monkeypatch.setattr(dxf_web_app, "read_dwg", lambda data, _: fixture_dxf(1, 1, lines=True) if calibrate else fixture_dxf())
    with dxf_web_app.create_server(0, plan_studio=True) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def request(method, path, body=None, headers=None):
            conn = HTTPConnection("127.0.0.1", server.server_port, timeout=30)
            try:
                conn.request(method, path, body, {"Origin": f"http://127.0.0.1:{server.server_port}", **(headers or {})})
                response = conn.getresponse()
                return response.status, response.read()
            finally:
                conn.close()

        try:
            _, session = request("GET", "/session")
            csrf = json.loads(session)["csrf"]
            _, catalog_raw = request("GET", "/plan/inputs/catalog")
            assert next(row for row in json.loads(catalog_raw)["formats"] if row["extension"] == ".dwg")["status"] == "AVAILABLE"
            status, received = request("POST", "/plan/inputs", raw, {
                "X-CSRF-Token": csrf, "Content-Type": "application/octet-stream",
                "X-Input-Filename": b"Drawing1.dwg".hex(),
            })
            assert status == 200
            report = json.loads(received)
            if calibrate:
                assert report["site_candidate"] is None
                assert any(o["unit"] == 6 and o["eligible"] for o in report["evidence"]["site_unit_options"])
                status, received = request("POST", "/plan/inputs", raw, {
                    "X-CSRF-Token": csrf, "Content-Type": "application/octet-stream",
                    "X-Input-Filename": b"Drawing1.dwg".hex(), "X-Site-Units": "6",
                })
                assert status == 200
                report = json.loads(received)
                witness = report["evidence"]["site_scale_witness"]
                assert witness["declared_insunits"] == 1 and witness["insunits"] == 6
                assert witness["unit_basis"] == "USER_CONFIRMED"
            assert report["site_candidate"]["site_ref"]
            _, brief_raw = request("GET", "/plan/brief")
            brief = json.loads(brief_raw)["brief"]
            brief["site_ref"] = report["site_candidate"]["site_ref"]
            status, received = request("POST", "/plan/jobs", json.dumps(brief).encode(), {
                "Content-Type":"application/json", "X-CSRF-Token":csrf,
            })
            assert status == 202
            job_id = json.loads(received)["id"]
            deadline = time.monotonic() + 40
            while time.monotonic() < deadline:
                _, result = request("GET", "/plan/jobs/"+job_id)
                job = json.loads(result)
                if job["state"] not in {"QUEUED", "RUNNING"}:
                    break
                time.sleep(.15)
            assert job["state"] == "COMPLETED"
            assert job["site_binding"]["source_sha256"] == sha256(raw).hexdigest()
            assert job["publication"]["status"] == "PASS"
            option = job["options"][0]["option"]
            status, output = request("GET", f"/plan/jobs/{job_id}/files/option-{option}/plan-source-xy.dxf")
            assert status == 200
            doc = ezdxf.read(io.StringIO(output.decode()))
            assert doc.units == (6 if calibrate else 4)
            site, = doc.modelspace().query('LWPOLYLINE[layer=="SITE"]')
            factor = 1 if calibrate else 1000
            assert {tuple(point) for point in site.get_points("xy")} == {
                (100*factor, 200*factor), (110*factor, 200*factor),
                (110*factor, 208*factor), (100*factor, 208*factor),
            }
        finally:
            server.shutdown()
            thread.join(timeout=5)


@pytest.mark.parametrize(("unit", "factor"), [(1, 50), (2, 125), (6, 1), (0, 1)])
@pytest.mark.parametrize("lines", [False, True])
def test_user_unit_override_is_explicit_and_never_changes_raw_geometry(unit, factor, lines):
    from gateway.dxf_file_job import build_dxf_outputs

    raw = fixture_dxf(unit, factor, lines=lines)
    report = inspect_input(raw, "site.dxf", dxf_reader=build_dxf_outputs,
                           brief_validator=None, unit_override=6 if factor == 1 else 4)
    options = report["evidence"]["site_unit_options"]
    assert options and all(item["unit"] in (1, 2, 4, 5, 6) for item in options)
    assert report["source"]["sha256"] == sha256(raw).hexdigest()
    if factor == 1:
        assert report["site_candidate"]["origin_raw"] == ["100.0", "200.0"]
        assert report["evidence"]["site_scale_witness"]["unit_basis"] == "USER_CONFIRMED"
    else:
        assert report["site_candidate"] is None  # invalid selected scale is not rounded

    # A bad/open LINE boundary must not be made eligible merely by choosing units.
    doc = ezdxf.new()
    doc.units = 1
    for a, b in [((0, 0), (10, 0)), ((10, 0), (10, 8)), ((10, 8), (0, 8)), ((0, 7), (0, 0))]:
        doc.modelspace().add_line(a, b)
    stream = io.StringIO()
    doc.write(stream)
    rejected = inspect_input(stream.getvalue().encode(), "open.dxf", dxf_reader=build_dxf_outputs,
                             brief_validator=None, unit_override=6)
    assert rejected["site_candidate"] is None
    assert not rejected["evidence"].get("site_unit_options")
