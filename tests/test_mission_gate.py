"""Unit tests for project governance mission gate; no network required."""

import importlib.util
import json
from pathlib import Path

_GATE_PATH = Path(__file__).resolve().parents[1] / "tools" / "mission_gate.py"
_spec = importlib.util.spec_from_file_location("mission_gate", _GATE_PATH)
assert _spec and _spec.loader
_gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_gate)
_POLICY = json.loads((Path(__file__).resolve().parents[1] / "project-state.json").read_text())


def _pr(mission):
    return {"pull_request": {"body": f"Mission-ID: {mission}\n"}}


def test_allowed_current_mission():
    assert _gate.check_pr(_POLICY, _pr("02.2"), ["gateway/dxf_input.py"]) == []


def test_block_skipped_phase():
    errors = _gate.check_pr(_POLICY, _pr("04.1"), ["src/building_ai/drawing/parser.py"])
    assert any("locked" in error for error in errors)
    assert any("Prerequisite" in error for error in errors)


def test_block_phase_three_before_two_accepted():
    errors = _gate.check_pr(_POLICY, _pr("03.1"), ["frontend/index.html"])
    assert any("locked" in error for error in errors)
    assert any("Prerequisite" in error for error in errors)


def test_unknown_or_missing_mission():
    assert _gate.check_pr(_POLICY, _pr("FAKE"), ["docs/a.md"])
    assert _gate.check_pr(_POLICY, {"pull_request": {"body": ""}}, ["docs/a.md"])


def test_block_scope_escape():
    errors = _gate.check_pr(_POLICY, _pr("02.2"), ["src/building_ai/drawing/parser.py"])
    assert any("outside" in error for error in errors)


def test_governance_scope():
    assert _gate.check_pr(_POLICY, _pr("GOV-01"), ["docs/SYSTEM_TREE.md", "AGENTS.md"]) == []
    assert _gate.check_pr(_POLICY, _pr("GOV-01"), ["src/building_ai/agents/agent.py"])


def test_no_verified_files_fails_closed():
    assert _gate.check_pr(_POLICY, _pr("02.2"), [])


def test_duplicate_mission_lines_fail():
    body = "Mission-ID: 02.2\nMission-ID: GOV-01\n"
    assert _gate.check_pr(_POLICY, {"pull_request": {"body": body}}, ["docs/SYSTEM_TREE.md"])
