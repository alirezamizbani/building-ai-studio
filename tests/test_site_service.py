"""Workflow gates and private session round trips."""

import json
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gateway.plan_service import PlanError
from gateway.site_service import SiteService


def action(service, session, name, **fields):
    return service.action(
        dict(
            session_id=session["id"],
            revision=session["revision"],
            action=name,
            **fields,
        )
    )


def complete(service):
    s = service.create_dimensions({"width_m": "11", "length_m": "8"})
    s = action(service, s, "confirm_site")
    for key, value in {
        "occupancy": "residential",
        "storeys": 1,
        "units": 1,
        "bedrooms": 2,
        "entry_x": "5",
    }.items():
        s = action(service, s, "answer", key=key, value=value)
    return s


def test_confirmed_actual_dimensions_and_generation():
    plans = Mock()
    plans.submit.return_value = {"id": "abc"}
    service = SiteService(plans)
    s = complete(service)
    assert s["brief"]["project"]["site"]["width_m"] == "11"
    assert s["feasibility"]["status"] == "UNKNOWN"
    assert "10x8" not in json.dumps(s["brief"])
    s = action(service, s, "confirm_brief")
    result = action(service, s, "generate")
    assert result["job"]["id"] == "abc"
    assert plans.submit.call_args.kwargs["source_context"]["confirmed_site"] == {
        "width_m": "11",
        "length_m": "8",
    }
    assert plans.submit.call_args.args[0]["entry_center"]["x"] == "5"


def test_explicit_answers_revision_unsupported_and_invalidation():
    service = SiteService(Mock())
    s = service.create_dimensions({"width_m": "11", "length_m": "8"})
    assert s["answers"] == {}
    with pytest.raises(PlanError):
        action(service, s, "confirm_brief")
    old = s
    s = action(service, s, "confirm_site")
    with pytest.raises(PlanError):
        action(service, old, "answer", key="bedrooms", value=2)
    s = action(service, s, "answer", key="bedrooms", value=3)
    assert s["status"] == "UNSUPPORTED"
    with pytest.raises(PlanError):
        action(service, s, "generate")
    s = complete(service)
    s = action(service, s, "confirm_brief")
    s = action(service, s, "answer", key="entry_x", value="6")
    assert not s["brief_confirmed"]


def test_reload_recomputes_site_and_requires_confirmation():
    service = SiteService(Mock())
    s = complete(service)
    s = action(service, s, "confirm_brief")
    envelope = json.loads(service.download(s["id"])[0])
    envelope["session"]["brief"]["project"]["site"]["width_m"] = "19"
    result = service.action({"action": "reload", "envelope": envelope})
    assert result["brief"]["project"]["site"]["width_m"] == "11"
    assert result["answers"] == s["answers"]
    assert not result["site_confirmed"] and not result["brief_confirmed"]
    assert result["id"] != s["id"]


def test_unknown_unit_and_source_roundtrip(monkeypatch):
    from gateway import site_service

    def inspect(data, filename, unit=None):
        result = {
            "source": {
                "filename": filename,
                "sha256": __import__("hashlib").sha256(data).hexdigest(),
                "insunits": 0,
            },
            "unit": unit,
            "status": "NEEDS_INPUT" if unit is None else "READY_FOR_CONFIRMATION",
            "width_m": None if unit is None else "11",
            "length_m": None if unit is None else "8",
        }
        return result

    monkeypatch.setattr(site_service, "_inspect", inspect)
    service = SiteService(Mock())
    s = service.upload(b"dxf", "site.dxf")
    assert s["brief"] is None
    with pytest.raises(PlanError):
        action(service, s, "confirm_site")
    for invalid in ([], {}, None):
        with pytest.raises(PlanError) as error:
            action(service, s, "unit", value=invalid)
        assert error.value.status == 400
    s = action(service, s, "unit", value="m")
    assert s["brief"]["project"]["site"]["width_m"] == "11"
    assert service.source_file(s["id"]) == b"dxf"
    result = service.action(
        {"action": "reload", "envelope": json.loads(service.download(s["id"])[0])}
    )
    assert not result["site_confirmed"]
    assert service.source_file(result["id"]) == b"dxf"


def test_scope_and_area_precheck():
    service = SiteService(Mock())
    for value in ("abc", "NaN", "Infinity", "3", "20.1", "4.01", True):
        with pytest.raises((ValueError, TypeError)):
            service.create_dimensions({"width_m": value, "length_m": "8"})
    s = service.create_dimensions({"width_m": "4", "length_m": "4"})
    assert s["feasibility"]["status"] == "INFEASIBLE_IN_TESTED_SCOPE"
    for _ in range(7):
        service.create_dimensions({"width_m": "11", "length_m": "8"})
    with pytest.raises(PlanError):
        service.create_dimensions({"width_m": "11", "length_m": "8"})


def test_malformed_reload_is_client_error():
    service = SiteService(Mock())
    envelope = {
        "format": "building-ai-site-session",
        "version": 1,
        "session": {"source": {"kind": "dxf", "source": []}},
    }
    with pytest.raises(PlanError) as error:
        service.action({"action": "reload", "envelope": envelope})
    assert error.value.status == 400
    s = complete(service)
    envelope = json.loads(service.download(s["id"])[0])
    envelope["session"]["brief"] = {"spaces": 42}
    with pytest.raises(PlanError) as error:
        service.action({"action": "reload", "envelope": envelope})
    assert error.value.status == 400
    assert len(service.sessions) == 1
    for filename in ([], {}, 42, None):
        with pytest.raises(PlanError) as error:
            service.upload(b"dxf", filename)
        assert error.value.status == 400
