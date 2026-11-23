"""Portable contract/security tests; doubles here do NOT prove real COM acceptance."""

import copy
import json
import shutil
import subprocess
from pathlib import Path

import pytest

pytest.importorskip("ortools")
pytest.importorskip("shapely")

from building_ai.building_model.brief import PlanBrief
from building_ai.design.plan_solver import FAMILIES, solve
from building_ai.exporters.plan_files import write_dxf
from building_ai.verification.autocad import verify_autocad

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def gateway_path(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT))


@pytest.fixture(scope="module")
def accepted():
    data = json.loads((ROOT / "fixtures/plan_mvp/brief.json").read_text())
    for rule in data["spaces"]:
        if rule["role"] == "bedroom_a":
            rule.update(min_area_m2="14", target_area_m2="14")
    brief = PlanBrief.model_validate(data)
    _, model = solve(brief, FAMILIES[0])
    assert model is not None
    return brief, model


def evidence(source):
    import ezdxf

    entities = []
    for e in ezdxf.readfile(source).modelspace():
        record = {
            "type": "AcDb"
            + ("Polyline" if e.dxftype() == "LWPOLYLINE" else e.dxftype()),
            "layer": e.dxf.layer,
            "xdata_values": [],
            "xdata_types": [],
        }
        if e.dxftype() == "LWPOLYLINE":
            record.update(
                xdata_values=[
                    "BUILDING_AI_PLAN",
                    e.get_xdata("BUILDING_AI_PLAN")[0].value,
                ],
                xdata_types=[1001, 1000],
                coordinates=[v for p in e.get_points("xy") for v in p],
                closed=e.closed,
                elevation=e.dxf.elevation,
            )
        elif e.has_xdata("BUILDING_AI_PLAN"):
            record.update(
                xdata_values=[
                    "BUILDING_AI_PLAN",
                    e.get_xdata("BUILDING_AI_PLAN")[0].value,
                ],
                xdata_types=[1001, 1000],
            )
        entities.append(record)
    return {
        "source": "reopened DWG",
        "units": 6,
        "entities": entities,
        "version": "TEST DOUBLE",
    }


class AdapterDouble:
    def build(self, source, dwg, readback):
        dwg.write_bytes(b"AC1032 TEST DOUBLE")
        shutil.copyfile(source, readback)
        return evidence(source)


def inputs(folder, accepted):
    brief, model = accepted
    (folder / "model.json").write_text(model.model_dump_json(), encoding="utf-8")
    (folder / "brief.json").write_text(brief.model_dump_json(), encoding="utf-8")


def test_worker_contract_and_protected_inputs(tmp_path, accepted):
    from gateway.cad_worker import execute

    inputs(tmp_path, accepted)
    before = (tmp_path / "model.json").read_bytes()
    result = execute(tmp_path, AdapterDouble())
    assert result["status"] == "PASS"
    assert result["xdata_ids"] == 15 and result["max_coordinate_delta_m"] == 0
    assert (tmp_path / "model.json").read_bytes() == before


@pytest.mark.parametrize(
    "corruption",
    [
        "units",
        "source",
        "id",
        "duplicate",
        "layer",
        "coordinate",
        "nan",
        "closure",
        "elevation",
    ],
)
def test_independent_com_comparison_rejects_corruption(tmp_path, accepted, corruption):
    _, model = accepted
    source = tmp_path / "plan.dxf"
    write_dxf(model, source)
    data = evidence(source)
    target = next(e for e in data["entities"] if e["type"] == "AcDbPolyline")
    if corruption == "units":
        data["units"] = 4
    elif corruption == "source":
        data["source"] = "input DXF"
    elif corruption == "id":
        target["xdata_values"][1] = "wrong"
    elif corruption == "duplicate":
        data["entities"].append(copy.deepcopy(target))
    elif corruption == "layer":
        target["layer"] = "wrong"
    elif corruption == "coordinate":
        target["coordinates"][0] += 0.1
    elif corruption == "nan":
        target["coordinates"][0] = float("nan")
    elif corruption == "closure":
        target["closed"] = False
    else:
        target["elevation"] = 1
    assert verify_autocad(model, source, source, data)["status"] == "FAIL"


def test_invalid_model_never_enters_com(tmp_path, accepted):
    from gateway.cad_worker import execute

    inputs(tmp_path, accepted)
    data = json.loads((tmp_path / "brief.json").read_text())
    data["spaces"][0].update(min_area_m2="30", target_area_m2="30", max_area_m2="40")
    (tmp_path / "brief.json").write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Only independently accepted"):
        execute(tmp_path, AdapterDouble())
    assert not (tmp_path / "plan.dwg").exists()


def test_save_or_connection_error_is_not_success(tmp_path, accepted):
    from gateway.cad_worker import execute

    inputs(tmp_path, accepted)

    class Broken:
        def build(self, *args):
            raise RuntimeError("COM unavailable")

    with pytest.raises(RuntimeError, match="COM unavailable"):
        execute(tmp_path, Broken())
    assert not (tmp_path / "verification.json").exists()


def test_brief_already_at_fourteen_does_not_crash_sample_history(tmp_path, accepted):
    from building_ai.design.plan_job import run_job

    brief, _ = accepted
    report = run_job(brief, tmp_path / "product")
    assert report["accepted_plan_count"] > 0
    assert report["undo_acceptance"] == "NOT_APPLICABLE"
    assert not (tmp_path / "product/changeset.json").exists()


def test_directory_lease_and_recovery(tmp_path):
    from gateway.cad_service import CadService
    from gateway.plan_service import PlanError

    service = CadService(tmp_path)
    try:
        with pytest.raises(PlanError, match="Studio"):
            CadService(tmp_path)
    finally:
        service.close()
    folder = tmp_path / ("a" * 32)
    folder.mkdir()
    (folder / "job.json").write_text(
        json.dumps({"id": folder.name, "state": "RUNNING"})
    )
    service = CadService(tmp_path)
    try:
        assert service.list()["blocked"]
        assert service.get(folder.name)["state"] == "UNKNOWN"
        with pytest.raises(PlanError):
            service.file(folder.name, "../job.json")
    finally:
        service.close()


class PlansDouble:
    def __init__(self, accepted, state="COMPLETED"):
        self.brief, self.model = accepted
        self.state = state

    def get(self, ident):
        return {"state": self.state, "options": [{"option": 1}]}

    def file(self, ident, name):
        data = self.brief if name == "brief.json" else self.model
        return data.model_dump_json().encode(), "application/json"


def test_submit_validation_and_idempotence(tmp_path, accepted, monkeypatch):
    from gateway import cad_service
    from gateway.cad_service import CadService
    from gateway.plan_service import PlanError

    class IdleThread:
        def __init__(self, **kwargs):
            pass

        def start(self):
            pass

        def join(self, **kwargs):
            pass

    service = CadService(tmp_path)
    monkeypatch.setattr(cad_service.threading, "Thread", IdleThread)
    monkeypatch.setattr(cad_service.importlib.util, "find_spec", lambda name: True)
    monkeypatch.setattr(cad_service, "os", type("OS", (), {"name": "nt"}))
    try:
        for option in (True, "1", 2):
            with pytest.raises(PlanError):
                service.submit(PlansDouble(accepted), "b" * 32, option)
        with pytest.raises(PlanError):
            service.submit(PlansDouble(accepted, "FAILED"), "b" * 32, 1)
        first = service.submit(PlansDouble(accepted), "b" * 32, 1)
        again = service.submit(PlansDouble(accepted), "b" * 32, 1)
        assert first == again and len(service.jobs) == 1
        assert len(list(tmp_path.glob("*/model.json"))) == 1
    finally:
        service.close()


def test_timeout_is_unknown_not_pass_and_blocks_replay(tmp_path, monkeypatch):
    from gateway import cad_service
    from gateway.cad_service import CadService

    class HungProcess:
        killed = False

        def __init__(self, *args, **kwargs):
            pass

        def wait(self, timeout=None):
            if timeout:
                raise subprocess.TimeoutExpired("test worker", timeout)
            return -1

        def kill_tree(self):
            self.killed = True

        def close(self):
            pass

    service = CadService(tmp_path)
    key = "c" * 32
    (tmp_path / key).mkdir()
    service.jobs[key] = {"id": key, "state": "QUEUED"}
    monkeypatch.setattr(cad_service, "PlanProcess", HungProcess)
    try:
        service._execute(key)
        assert service.get(key)["state"] == "UNKNOWN"
        assert service.uncertain and service.active is None
    finally:
        service.close()


def test_cad_http_uses_existing_origin_csrf_and_no_user_paths(tmp_path, monkeypatch):
    import threading
    from http.client import HTTPConnection

    from gateway.dxf_web_app import create_server

    with create_server(0, plan_studio=True, cad_output=tmp_path) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def request(method, path, data=None, headers=None):
            connection = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            try:
                connection.request(method, path, body=data, headers=headers or {})
                reply = connection.getresponse()
                return reply.status, json.loads(reply.read())
            finally:
                connection.close()

        try:
            assert request("GET", "/plan/cad/jobs")[1]["enabled"]
            token = request("GET", "/session")[1]["csrf"]
            headers = {
                "Origin": f"http://127.0.0.1:{server.server_port}",
                "X-CSRF-Token": token,
                "Content-Type": "application/json",
            }
            path = "/plan/jobs/" + "a" * 32 + "/autocad"
            assert request("POST", path, "{}", headers)[0] == 400
            assert (
                request("POST", path, '{"option":1,"path":"C:/private"}', headers)[0]
                == 400
            )
            assert request("POST", path, '{"option":1}', headers)[0] == 404
            assert (
                request(
                    "POST", path, "{}", headers | {"Origin": "http://external.test"}
                )[0]
                == 403
            )
            assert (
                request("POST", path, "{}", headers | {"X-CSRF-Token": "wrong"})[0]
                == 403
            )
            assert (
                request("GET", "/plan/cad/jobs/" + "a" * 32 + "/files/../../secret")[0]
                == 404
            )
        finally:
            server.shutdown()
            thread.join()
