"""Independent source-binding regression evidence, without architectural approval."""

import copy
import hashlib
import json
from pathlib import Path

import pytest

from building_ai.building_model.brief import PlanBrief
from building_ai.drawing.site_boundary import inspect_rectangular_plot
from building_ai.verification.site_plan import check_site_binding

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def binding():
    brief = PlanBrief.model_validate_json((ROOT / "fixtures/plan_mvp/brief.json").read_text())
    raw = (ROOT / "fixtures/site_to_plan/translated-mm.dxf").read_bytes()
    source = inspect_rectangular_plot(raw)
    source["kind"] = "dxf"
    return brief, {
        "source": source,
        "confirmed_site": {"width_m": "10", "length_m": "8"},
        "brief_sha256": hashlib.sha256(brief.model_dump_json().encode()).hexdigest(),
    }, raw


def test_correct_source_and_tampered_transform(binding):
    brief, context, raw = binding
    assert check_site_binding(brief, context, [], original_bytes=raw)["status"] == "PASS"
    context["source"]["origin_raw"][0] = "0"
    result = check_site_binding(brief, context, [], original_bytes=raw)
    assert result["status"] == "FAIL"
    assert "Raw source transform differs from confirmed rectangle" in result["errors"]


def test_tampered_unit_and_brief_digest(binding):
    brief, context, raw = binding
    context["source"]["unit"] = "m"
    context["brief_sha256"] = "0" * 64
    result = check_site_binding(brief, context, [], original_bytes=raw)
    assert result["status"] == "FAIL"
    assert {"Brief digest mismatch", "Unit/scale mismatch"} <= set(result["errors"])


def test_correct_model_and_tampered_model(binding, tmp_path):
    pytest.importorskip("ortools", reason="requires optional plan solver")
    from building_ai.design.plan_solver import FAMILIES, solve

    brief, context, raw = binding
    _, model = solve(brief, FAMILIES[0])
    assert model is not None
    path = tmp_path / "model.json"
    path.write_text(model.model_dump_json())
    assert check_site_binding(brief, context, [path], original_bytes=raw)["status"] == "PASS"
    data = model.model_dump(mode="json")
    data["site_boundary"]["polygon"]["vertices"][0]["x"] = "0.1"
    path.write_text(json.dumps(data))
    result = check_site_binding(brief, context, [path], original_bytes=raw)
    assert result["status"] == "FAIL"
    assert any("canonical site differs" in e for e in result["errors"])


@pytest.mark.parametrize("tamper", ["missing_bytes", "hash", "raw"])
def test_reject_missing_or_modified_original_source(binding, tamper):
    brief, context, raw = binding
    changed = copy.deepcopy(context)
    if tamper == "missing_bytes":
        raw = None
    elif tamper == "hash":
        changed["source"]["source"]["sha256"] = "0" * 64
    else:
        changed["source"]["raw_vertices"][0][0] = "12001"
    assert check_site_binding(brief, changed, [], original_bytes=raw)["status"] == "FAIL"
