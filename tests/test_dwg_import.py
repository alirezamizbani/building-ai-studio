"""DWG adapter contract plus opt-in native Windows acceptance."""

import io
import os
import subprocess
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


def fixture_dxf():
    doc = ezdxf.new("R2000")
    doc.units = 4
    doc.modelspace().add_lwpolyline(
        [(100000, 200000), (110000, 200000), (110000, 208000), (100000, 208000)],
        close=True,
        dxfattribs={"layer": "SITE"},
    )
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


@pytest.mark.skipif(os.environ.get("BUILDING_AI_TEST_REAL_DWG") != "1", reason="Native reader opt-in")
def test_real_dwg_rectangle(tmp_path):
    from gateway.dwg_adapter import converter, read_dwg

    reader = converter()
    assert reader is not None, "Install the local reader before native acceptance"
    writers = list(reader.parent.glob("dxf2dwg*"))
    writer = next(p for p in writers if p.name in {"dxf2dwg", "dxf2dwg.exe"})
    source = tmp_path/"drawing.dxf"
    source.write_bytes(fixture_dxf())
    dwg = tmp_path/"drawing.dwg"
    subprocess.run([str(writer), "--as=r2000", "-o", str(dwg), str(source)],
                   check=True, timeout=30, cwd=tmp_path)
    raw = dwg.read_bytes()
    report = inspect(raw, lambda data: read_dwg(data, reader))
    assert report["dxf_outputs"]
    assert report["source"]["sha256"] == sha256(raw).hexdigest()
    candidate = report["site_candidate"]
    assert candidate is not None
    assert float(candidate["width_m"]) == 10 and float(candidate["length_m"]) == 8
    assert [float(x) for x in candidate["origin_raw"]] == [100000, 200000]
    assert witness_matches_source(report["evidence"]["site_scale_witness"], sha256(raw).hexdigest())
    if destination := os.environ.get("STUDIO_TEST_DWG"):
        Path(destination).write_bytes(raw)


def test_http_dwg_source_reaches_real_solver(monkeypatch, tmp_path):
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
    monkeypatch.setattr(dxf_web_app, "read_dwg", lambda data, _: fixture_dxf())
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
            assert doc.units == 4
            site, = doc.modelspace().query('LWPOLYLINE[layer=="SITE"]')
            assert {tuple(point) for point in site.get_points("xy")} == {
                (100000, 200000), (110000, 200000), (110000, 208000), (100000, 208000),
            }
        finally:
            server.shutdown()
            thread.join(timeout=5)
