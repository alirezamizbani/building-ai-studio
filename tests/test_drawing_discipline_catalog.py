import json
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
_CATALOG = json.loads(
    (_ROOT / "src/building_ai/drawing/discipline_catalog.json").read_text(encoding="utf-8")
)
_REQUIRED = {
    "architecture", "concrete", "steel", "foundation", "hvac", "ventilation_smoke",
    "hot_cold_water", "drainage_vent", "rainwater", "fixtures_equipment", "gas",
    "fire_suppression", "power", "lighting", "earthing", "low_current", "fire_alarm",
    "smart_control", "coordination",
}


def test_version_and_required_coverage():
    assert _CATALOG["catalog_version"] == "1.0.0"
    assert {f"subsystem.{name}" for name in _REQUIRED} <= {item["id"] for item in _CATALOG["subsystems"]}
    assert {
        "architecture", "structure", "mechanical", "plumbing", "gas", "fire_safety",
        "electrical", "controls", "coordination",
    } <= {item["id"] for item in _CATALOG["disciplines"]}


def test_ids_are_globally_unique():
    items = [
        *_CATALOG["disciplines"], *_CATALOG["references"], *_CATALOG["subsystems"],
        *(check for item in _CATALOG["subsystems"] for check in item["checks"]),
    ]
    ids = [item["id"] for item in items]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("item", _CATALOG["subsystems"], ids=lambda item: item["id"])
def test_subsystem_has_traceable_planned_checks(item):
    assert item["discipline_id"] in {entry["id"] for entry in _CATALOG["disciplines"]}
    assert set(item["references"]) <= {entry["id"] for entry in _CATALOG["references"]}
    assert item["references"]
    assert sorted(check["category"] for check in item["checks"]) == [
        "GEOMETRY", "OPTIMIZATION", "SAFETY",
    ]
    roadmap = (_ROOT / "docs/MASTER_ROADMAP.md").read_text(encoding="utf-8")
    for check in item["checks"]:
        assert check["status"] == "PLANNED"
        for key in ("method", "output", "acceptance", "verification", "not_evaluated"):
            assert check[key].strip()
        assert check["dependencies"]
        assert all(f"| {dep} |" in roadmap for dep in check["dependencies"])
        assert check["required_inputs"] and all(value.strip() for value in check["required_inputs"])
