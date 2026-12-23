"""Local diagnostics and unchanged API dispatch, without a solver install."""
import json
import threading
from http.client import HTTPConnection
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def gateway_path(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))


def test_failed_job_diagnostics_survive_shutdown(tmp_path, monkeypatch, caplog):
    from gateway import plan_service

    real_find = plan_service.importlib.util.find_spec
    monkeypatch.setattr(plan_service.importlib.util, "find_spec",
                        lambda name: object() if name in {"ortools", "shapely"} else real_find(name))

    class FailedWorker:
        def __init__(self, command, *, cwd, env, stdout, stderr):
            stderr.write(b"A" * 70000 + b"controlled-worker-failure")
            stdout.write(b"private-stdout")

        def wait(self, timeout=None):
            return 1

        def close(self):
            pass

    monkeypatch.setattr(plan_service, "PlanProcess", FailedWorker)
    directory = tmp_path / "diagnostics"
    service = plan_service.PlanService(diagnostics_dir=directory)
    try:
        job = service.submit(plan_service.default_brief())
        service.thread.join(timeout=5)
        assert not service.thread.is_alive()
        failed = service.get(job["id"])
        assert failed["state"] == "FAILED" and failed["options"] == []
        assert "controlled-worker-failure" not in json.dumps(failed)
        assert job["id"] in caplog.text
        root = service.root
    finally:
        service.close()
    assert not root.exists()
    persisted = (directory / "plan-errors.log").read_text(encoding="utf-8")
    assert "controlled-worker-failure" in persisted and "Traceback" in persisted
    assert job["id"] in persisted and "private-stdout" not in persisted
    assert persisted.count("A") < 66000


def test_diagnostic_failure_cannot_mask_job_failure(tmp_path, monkeypatch):
    from gateway import plan_service

    real_find = plan_service.importlib.util.find_spec
    monkeypatch.setattr(plan_service.importlib.util, "find_spec",
                        lambda name: object() if name in {"ortools", "shapely"} else real_find(name))

    def fail(*args, **kwargs):
        raise OSError("controlled failure")

    monkeypatch.setattr(plan_service, "PlanProcess", fail)
    service = plan_service.PlanService()
    monkeypatch.setattr(service, "_record_job_failure", fail)
    try:
        job = service.submit(plan_service.default_brief())
        service.thread.join(timeout=5)
        assert not service.thread.is_alive()
        assert service.get(job["id"])["state"] == "FAILED"
        assert service.active is None
    finally:
        service.close()


@pytest.mark.parametrize("enabled", [False, True])
def test_json_route_dispatch_and_security(enabled, monkeypatch):
    from gateway import architect_assistant
    from gateway.dxf_web_app import _PLAN_JSON_ROUTES, create_server

    with create_server(0, plan_studio=enabled) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        def request(method, path, body=None, headers=None):
            conn = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            try:
                conn.request(method, path, body, headers or {})
                response = conn.getresponse()
                return response.status, json.loads(response.read())
            finally:
                conn.close()
        try:
            _, session = request("GET", "/session")
            headers = {"Origin": f"http://127.0.0.1:{server.server_port}",
                       "X-CSRF-Token": session["csrf"], "Content-Type": "application/json"}
            for path, (code, name) in _PLAN_JSON_ROUTES.items():
                if enabled:
                    owner = architect_assistant if name in {"propose", "propose_program"} else server.plan_service
                    monkeypatch.setattr(owner, name, lambda payload, n=name: {"method": n, "payload": payload})
                    assert request("POST", path, '{}', headers)[0] == code
                    assert request("POST", path, '{"x":1}', headers)[1] == {"method": name, "payload": {"x":1}}
                    assert request("POST", path, '{}', {**headers, "X-CSRF-Token": "bad"})[0] == 403
                    assert request("POST", path, '{}', {**headers, "Content-Type": "text/plain"})[0] == 415
                else:
                    assert request("POST", path, '{}', headers)[0] == 404
            assert request("POST", "/plan/unknown", '{}', headers)[0] == 404
        finally:
            server.shutdown()
            thread.join(timeout=5)
