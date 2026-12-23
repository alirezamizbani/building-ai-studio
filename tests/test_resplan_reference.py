import json
from pathlib import Path
from unittest.mock import patch

import pytest

from building_ai.building_model.brief import PlanBrief
from building_ai.design.layout_strategy import select_layout_strategy
from building_ai.design.plan_job import run_job
from building_ai.design.resplan_reference import load_index, retrieve, summarize


@pytest.fixture(autouse=True, scope="module")
def plan_dependencies():
    pytest.importorskip("ortools")
    pytest.importorskip("shapely")


def _brief():
    data = json.loads(Path("fixtures/plan_mvp/brief.json").read_text(encoding="utf-8"))
    data["layout_strategy"] = "RESPLAN_SEARCH"
    return PlanBrief.model_validate(data)


def _index(tmp_path):
    from shapely.geometry import MultiPolygon, box

    plan = {"inner": box(0, 0, 10, 8), "living": box(0, 0, 4, 4),
            "bedroom": MultiPolygon([box(0, 4.2, 4, 8), box(4.2, 4.2, 8, 8)]),
            "kitchen": box(4.2, 0, 7, 4), "bathroom": box(7.2, 0, 10, 3)}
    path = tmp_path / "index.json"
    path.write_text(json.dumps(summarize([plan])), encoding="utf-8")
    return path


def test_retrieval_and_strategy(tmp_path):
    path = _index(tmp_path)
    cases, digest = load_index(path)
    assert len(cases) == 1
    ref = retrieve(_brief(), path)
    assert ref["index_sha256"] == digest
    assert ref["retrieved_cases"][0]["id"] == 0
    with patch("building_ai.design.resplan_reference.INDEX", path):
        strategy = select_layout_strategy(_brief())
    assert strategy["reference"] == ref
    assert strategy["generated_candidate_count"] == 240
    assert len(strategy["families"]) == 6
    assert all("reference_proximity_penalty" in c for c in strategy["selected_graphs"])


def test_missing_index_fails_closed(tmp_path):
    with pytest.raises(ValueError, match="missing or invalid"):
        load_index(tmp_path / "missing.json")


def test_reference_job_publication(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    from gateway.plan_publication import check_plan_publication

    path = _index(tmp_path)
    brief = _brief()
    with patch("building_ai.design.resplan_reference.INDEX", path):
        result = run_job(brief, tmp_path / "output")
        publication = check_plan_publication(tmp_path / "output", result, brief)
    assert result["strategy"]["policy"] == "RESPLAN_SEARCH"
    assert result["accepted_plan_count"] > 0
    assert publication["status"] == "PASS"
