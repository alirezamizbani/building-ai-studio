"""Real HTTP security and non-fixture site acceptance through the existing gateway."""

import json

import pytest
from test_plan_studio import dependencies, headers, request, server, terminal  # noqa: F401


def post(server, payload, hdr=None):  # noqa: F811
    status, _, raw = request(server, "POST", "/plan/design", json.dumps(payload), hdr or headers(server))
    return status, json.loads(raw)


def test_real_nonfixture_dimensions_reach_model_and_source_gate(server):  # noqa: F811
    from building_ai.building_model.plan import BuildingPlan

    code, s = post(server, {"action": "dimensions", "width_m": "11", "length_m": "8"})
    assert code == 200
    for name, values in [("confirm_site", {})] + [("answer", {"key": k, "value": v}) for k, v in {"occupancy": "residential", "storeys": 1, "units": 1, "bedrooms": 2, "entry_x": "5.5"}.items()] + [("confirm_brief", {})]:
        code, s = post(server, {"action": name, "session_id": s["id"], "revision": s["revision"], **values})
        assert code == 200, s
    code, value = post(server, {"action": "generate", "session_id": s["id"], "revision": s["revision"]})
    assert code == 200
    job = terminal(server, value["job"]["id"])
    assert job["state"] == "COMPLETED", job
    assert len(job["options"]) >= 1
    root = f'/plan/jobs/{job["id"]}/files/'
    binding = json.loads(request(server, "GET", root + "site-validation.json")[2])
    assert binding["status"] == "PASS"
    for option in job["options"]:
        model = BuildingPlan.model_validate_json(request(server, "GET", root + f'option-{option["option"]}/model.json')[2])
        assert model.project.site.width_m == 11
        assert max(p.x for p in model.site_boundary.polygon.vertices) == 11


@pytest.mark.parametrize("path", ["/plan/design", "/plan/site"])
def test_new_routes_reuse_csrf_origin_and_body_limits(server, path):  # noqa: F811
    h = headers(server)
    h["Origin"] = "http://evil.invalid"
    assert request(server, "POST", path, b"{}", h)[0] == 403
    h = headers(server)
    h.pop("X-CSRF-Token")
    assert request(server, "POST", path, b"{}", h)[0] == 403
    assert request(server, "POST", path, b"{}", {**headers(server), "Content-Length": "999999999"})[0] == 413


@pytest.mark.parametrize("payload", [[], {"action": "dimensions", "width_m": "abc", "length_m": "8"}, {"action": "reload", "envelope": []}, {"action": "answer", "session_id": "../etc/passwd"}])
def test_malformed_requests_get_explained_error(server, payload):  # noqa: F811
    assert post(server, payload)[0] in (400, 404)
