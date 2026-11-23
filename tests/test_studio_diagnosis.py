import json
from pathlib import Path

import pytest

pytest.importorskip("ortools")
pytest.importorskip("shapely")


def test_diagnosis_uses_actual_constraints_and_preserves_unknown(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    from gateway.plan_service import default_brief, explain_failure, validate

    data = default_brief()
    data["project"]["site"].update(width_m="12.3", length_m="5")
    data["entry_center"]["x"] = "0.1"
    brief = validate(data)
    result = {"options": [{"family": "example", "solver": {"status": "INFEASIBLE"}}]}
    messages = explain_failure(brief, result)["reasons"]
    assert "54.74" in messages[0] and "60" in messages[0]
    assert "ورودی" in messages[1]
    result["options"][0]["solver"]["status"] = "UNKNOWN"
    assert "اثبات ناممکن بودن نیست" in explain_failure(brief, result)["reasons"][-1]
    assert json.loads(brief.model_dump_json())["entry_center"]["x"] == "0.1"
