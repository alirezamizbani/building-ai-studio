"""Do not confuse OS-inapplicable security cases with skipped applicable coverage."""

import json
import sys
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.plan_acceptance import check_product, check_test_cases


def case(name, reason, *, classname="tests.test_dxf_file_job", outcome="skipped"):
    value = Element("testcase", name=name, classname=classname)
    SubElement(value, outcome, message=reason)
    return value


def test_only_exact_windows_cases_are_inapplicable_on_linux():
    value = case("test_directory_junction_is_rejected", "Windows directory reparse point")
    assert check_test_cases([value], platform="linux") == [value.get("name")]
    with pytest.raises(AssertionError):
        check_test_cases([value], platform="win32")


@pytest.mark.parametrize("value", [
    case("test_symlinks_are_rejected[False]", "Symbolic links unavailable"),
    case("test_other", "Windows mandatory sharing"),
    case("test_directory_junction_is_rejected", "unexpected reason"),
    case("test_directory_junction_is_rejected", "Windows directory reparse point",
         classname="tests.test_other"),
    case("test_directory_junction_is_rejected", "Windows directory reparse point",
         outcome="failure"),
])
def test_applicable_skips_and_failures_still_fail(value):
    with pytest.raises(AssertionError):
        check_test_cases([value], platform="linux")


@pytest.fixture
def actual_product(tmp_path, monkeypatch):
    pytest.importorskip("ortools", reason="Planner extra required for product acceptance")
    pytest.importorskip("shapely", reason="Planner extra required for product acceptance")
    from building_ai.building_model.brief import PlanBrief
    from building_ai.design.plan_job import run_job

    brief = PlanBrief.model_validate_json(
        (Path(__file__).resolve().parents[1] / "fixtures/plan_mvp/brief.json").read_bytes()
    )
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    root = tmp_path / "product"
    result = run_job(brief, root)
    assert result["accepted_plan_count"] == 3
    return root


def test_product_readback_accepts_recomputed_quality(actual_product):
    assert len(check_product(actual_product)) == 5


@pytest.mark.parametrize("filename", ["comparison.json", "run.json"])
def test_product_readback_rejects_tampered_quality(actual_product, filename):
    path = actual_product / filename
    data = json.loads(path.read_text(encoding="utf-8"))
    data["quality_review"]["metrics"][0]["area_target_deviation_m2"] = "999"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(AssertionError, match="quality metrics"):
        check_product(actual_product)
