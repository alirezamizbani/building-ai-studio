"""Small adapter, independent rejection and unchanged Studio contract checks."""

import copy
import json
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from building_ai.design.engines import (
    FlooraEngine,
    OrToolsEngine,
    catalog,
    select_engine,
)
from building_ai.design.text2floorplan import import_text2floorplan
from building_ai.exporters.proposal_svg import write_proposal_svg
from building_ai.verification.proposal_check import verify_proposal


@pytest.fixture(autouse=True)
def gateway_path(monkeypatch):
    # Gateway is a repository module, not an installed src-layout package.
    # Match existing portable CAD tests for both pytest executable and python -m.
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))


@pytest.fixture(autouse=True, scope="module")
def geometry_extra():
    pytest.importorskip(
        "shapely", reason="Dedicated engine acceptance installs --extra plan"
    )


@pytest.fixture
def raw():
    # Synthetic contract fixture, never represented as actual model execution.
    return {
        "schema_version": "1.0",
        "coordinate_system": "raw_canvas_px",
        "pixel_to_meter": 1,
        "rooms": [
            {
                "room_id": 0,
                "type": "living",
                "polygon": [[0, 0], [2, 0], [2, 2], [0, 2]],
            },
            {
                "room_id": 1,
                "type": "bedroom",
                "polygon": [[2, 0], [4, 0], [4, 2], [2, 2]],
            },
        ],
        "walls": [
            {
                "wall_id": "outside",
                "reference_line": [[0, 0], [0, 2]],
                "owner_room_ids": [0],
                "thickness_m": "0.2",
                "height_m": "3",
            },
            {
                "wall_id": "shared",
                "reference_line": [[2, 0], [2, 2]],
                "owner_room_ids": [0, 1],
                "thickness_m": "0.2",
                "height_m": "3",
            },
        ],
        "openings": [
            {
                "type": "front_door",
                "wall_id": "outside",
                "reference_line": [[0, 0], [0, 1]],
                "owner_room_id": 0,
                "target_room_id": None,
                "width_m": "1",
                "height_m": "2",
                "sill_m": "0",
            },
            {
                "type": "door",
                "wall_id": "shared",
                "reference_line": [[2, 0], [2, 1]],
                "owner_room_id": 0,
                "target_room_id": 1,
                "width_m": "1",
                "height_m": "2",
                "sill_m": "0",
            },
        ],
    }


def imported(data):
    return import_text2floorplan(json.dumps(data).encode())


def test_registry_selection_and_rights():
    entries = catalog()
    assert len({e["id"] for e in entries}) == len(entries) >= 20
    for e in entries:
        assert all(
            e[k]
            for k in (
                "official_repository",
                "version",
                "code_license",
                "model_license",
                "data_license",
                "dependencies",
                "resources",
            )
        )
    assert select_engine("constrained_plan") == "ortools"
    assert select_engine("residential_proposal") == "text2floorplan"
    with pytest.raises(ValueError):
        select_engine("residential_proposal", preferred="hypergraphformer")
    with pytest.raises(ValueError):
        select_engine("unknown")
    with pytest.raises(RuntimeError):
        FlooraEngine().run("x", Path("unused"))
    with pytest.raises(TypeError):
        OrToolsEngine().run("x", Path("unused"))


def test_import_si_stable_provenance_no_fake_building_plan(raw):
    proposal = imported(raw)
    assert proposal == imported(raw)
    assert proposal.spaces[0].boundary.polygon.vertices[2].y == -2
    report = verify_proposal(proposal)
    assert report["status"] == "PROPOSAL_GEOMETRY_PASS"
    assert report["reachable_room_count"] == 2
    assert not report["building_plan_accepted"] and not report["cad_export_allowed"]
    assert proposal.gaps and report["site_containment"] == "NOT_TESTED_NO_SITE_BOUNDARY"


@pytest.mark.parametrize(
    "mutation", ["duplicate_room", "bad_scale", "wrong_units", "missing_wall", "nan"]
)
def test_reject_malformed_source(raw, mutation):
    if mutation == "duplicate_room":
        raw["rooms"].append(copy.deepcopy(raw["rooms"][0]))
    elif mutation == "bad_scale":
        raw["pixel_to_meter"] = -1
    elif mutation == "wrong_units":
        raw["coordinate_system"] = "metres"
    elif mutation == "missing_wall":
        del raw["walls"]
    else:
        raw["pixel_to_meter"] = float("nan")
    with pytest.raises((ValueError, KeyError)):
        imported(raw)


@pytest.mark.parametrize(
    "mutation",
    [
        "overlap",
        "missing_owner",
        "dangling_host",
        "wrong_width",
        "off_host",
        "unreachable",
        "duplicate_wall",
    ],
)
def test_independent_gate_rejects(raw, mutation):
    if mutation == "overlap":
        raw["rooms"][1]["polygon"] = [[1, 0], [3, 0], [3, 2], [1, 2]]
    elif mutation == "missing_owner":
        raw["walls"][0]["owner_room_ids"] = [88]
    elif mutation == "dangling_host":
        raw["openings"][0]["wall_id"] = "missing"
    elif mutation == "wrong_width":
        raw["openings"][0]["width_m"] = "2"
    elif mutation == "off_host":
        raw["openings"][0]["reference_line"] = [[1, 0], [1, 1]]
    elif mutation == "unreachable":
        raw["openings"] = raw["openings"][:1]
    else:
        raw["walls"].append(copy.deepcopy(raw["walls"][0]))
    assert verify_proposal(imported(raw))["status"] == "REJECTED"


def test_unsafe_labels_escaped_and_only_fixed_preview_routes(raw, tmp_path):
    from gateway.dxf_web_app import create_server
    from gateway.engine_preview import preview_snapshot

    raw["rooms"][0]["type"] = "<script>alert(1)</script>"
    proposal = imported(raw)
    (tmp_path / "proposal.json").write_text(
        proposal.model_dump_json(), encoding="utf-8"
    )
    write_proposal_svg(proposal, tmp_path / "preview.svg")
    # The supplied SVG is never served, even if tampered after generation.
    (tmp_path / "preview.svg").write_text("<svg><script>alert(1)</script></svg>")
    snapshot = preview_snapshot(tmp_path)
    assert b"<script>" not in snapshot["svg"] and b"&lt;script&gt;" in snapshot["svg"]
    server = create_server(0, plan_studio=True, engine_result=tmp_path)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        for route in (
            "/plan/",
            "/plan/engines/",
            "/plan/engines/catalog.json",
            "/plan/engines/proposal.json",
            "/plan/engines/validation.json",
            "/plan/engines/preview.svg",
        ):
            with urlopen(base + route, timeout=5) as response:
                assert response.status == 200
        with pytest.raises(HTTPError) as error:
            urlopen(base + "/plan/engines/../../anything", timeout=5)
        assert error.value.code == 404
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_rejected_proposal_cannot_be_published(raw, tmp_path):
    from gateway.engine_preview import preview_snapshot

    raw["openings"] = []
    proposal = imported(raw)
    (tmp_path / "proposal.json").write_text(
        proposal.model_dump_json(), encoding="utf-8"
    )
    (tmp_path / "preview.svg").write_text("not used")
    with pytest.raises(ValueError, match="Rejected"):
        preview_snapshot(tmp_path)


def test_duplicate_json_keys_rejected():
    with pytest.raises(ValueError, match="Duplicate"):
        import_text2floorplan(b'{"schema_version":"1.0","schema_version":"1.0"}')


def test_external_runner_rejects_arbitrary_command_config():
    from gateway.architectural_job import LocalText2Floorplan

    with pytest.raises(ValueError, match="only"):
        LocalText2Floorplan({"command": "arbitrary"})


def test_extreme_coordinate_rejected(raw):
    raw["rooms"][0]["polygon"][0][0] = "1e1000000"
    with pytest.raises(ValueError, match="canvas"):
        imported(raw)
