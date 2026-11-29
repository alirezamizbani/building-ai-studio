"""Real local-process evidence tests, separate from mocked transport contracts."""

import json
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import pytest

from building_ai.design.engine_protocol import EngineMessage, request, validate_reply


@pytest.fixture(autouse=True)
def repo_path(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))


def test_version_and_correlation():
    sent = request("shapely", "hello")
    bad = sent.model_dump()
    bad["protocol_version"] = "99"
    with pytest.raises(ValueError):
        EngineMessage.model_validate(bad)
    reply = sent.model_copy(
        update={"status": "OK", "result": {"engine_imported": True}}
    )
    assert validate_reply(sent, reply.model_dump_json().encode()).status == "OK"
    for changes in (
        {"request_id": str(uuid4())},
        {"engine_id": "other"},
        {"operation": "status"},
        {"result": None},
    ):
        with pytest.raises(ValueError):
            validate_reply(
                sent, reply.model_copy(update=changes).model_dump_json().encode()
            )


def test_incompatible_worker_does_not_execute(tmp_path):
    raw = request("ezdxf", "run_sample").model_dump()
    raw["protocol_version"] = "99"
    done = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "gateway.engine_worker",
            "--engine",
            "ezdxf",
            "--output",
            str(tmp_path),
        ],
        input=json.dumps(raw).encode() + b"\n",
        capture_output=True,
        check=False,
        timeout=10,
        cwd=Path(__file__).resolve().parents[1],
    )
    assert (
        done.returncode == 2
        and not done.stdout
        and not (tmp_path / "sample.dxf").exists()
    )


def test_real_worker_and_blocked_engine(tmp_path):
    from gateway.engine_service import EngineService

    service = EngineService(tmp_path)
    with pytest.raises(ValueError):
        service.probe("text2floorplan")
    result = service.probe("ezdxf")
    assert result["level"] == "SAMPLE_OK" and result["exit_code"] == 0
    assert result["responses"][-1]["result"]["entities"] == 1
    assert result["responses"][-1]["artifact_manifest"]
    assert service.inventory()["protocol_version"] == "1.0"
    service.lock.acquire()
    try:
        with pytest.raises(ValueError, match="sequential"):
            service.probe("ezdxf")
    finally:
        service.lock.release()


def test_payload_command_rejected_before_sample(tmp_path):
    sent = request("ezdxf", "run_sample").model_copy(
        update={"payload": {"command": "forbidden"}}
    )
    done = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "gateway.engine_worker",
            "--engine",
            "ezdxf",
            "--output",
            str(tmp_path),
        ],
        input=sent.model_dump_json().encode() + b"\n",
        capture_output=True,
        check=False,
        timeout=10,
        cwd=Path(__file__).resolve().parents[1],
    )
    assert done.returncode == 2 and not (tmp_path / "sample.dxf").exists()


def test_supported_frame_unsupported_operation_returns_error(tmp_path):
    sent = request("ezdxf", "cancel")
    done = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "gateway.engine_worker",
            "--engine",
            "ezdxf",
            "--output",
            str(tmp_path),
        ],
        input=sent.model_dump_json().encode() + b"\n",
        capture_output=True,
        check=False,
        timeout=10,
        cwd=Path(__file__).resolve().parents[1],
    )
    reply = validate_reply(sent, done.stdout)
    assert reply.status == "ERROR" and reply.error and reply.result is None


def test_historical_sample_is_not_current_availability(tmp_path):
    from gateway.engine_service import EngineService

    for engine in ("qwen_local", "shapely"):
        saved = tmp_path / engine / "prior" / "exchange.json"
        saved.parent.mkdir(parents=True)
        saved.write_text(
            json.dumps({"engine_id": engine, "level": "SAMPLE_OK"}),
            encoding="utf-8",
        )
    inventory = {e["id"]: e for e in EngineService(tmp_path).inventory()["engines"]}
    disabled = inventory["qwen_local"]
    assert disabled["current_availability"] == "DISABLED"
    assert disabled["proof_level"] == "BLOCKED"
    assert disabled["historical_proof_level"] == "SAMPLE_OK"
    configured = inventory["shapely"]
    assert configured["current_availability"] == "CONFIGURED_NOT_VERIFIED"
    assert configured["proof_level"] == "DISCOVERED"
    assert configured["historical_proof_level"] == "SAMPLE_OK"


def test_malformed_history_never_promotes_engine(tmp_path):
    from gateway.engine_service import EngineService

    saved = tmp_path / "shapely" / "prior" / "exchange.json"
    saved.parent.mkdir(parents=True)
    saved.write_text("[]", encoding="utf-8")
    inventory = {e["id"]: e for e in EngineService(tmp_path).inventory()["engines"]}
    assert inventory["shapely"]["historical_proof_level"] == "UNREADABLE"
    assert inventory["shapely"]["proof_level"] == "DISCOVERED"


def test_rectangle_response_semantic_binding():
    sent = request("shapely", "validate").model_copy(
        update={"payload": {"width_m": 7, "height_m": 3}}
    )
    result = {
        "source_dimensions": sent.payload,
        "valid": True,
        "area_m2": 21,
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[0, 0], [7, 0], [7, 3], [0, 3], [0, 0]]],
        },
    }
    reply = sent.model_copy(update={"status": "OK", "result": result})
    assert validate_reply(sent, reply.model_dump_json().encode()).status == "OK"
    for change in (
        {"area_m2": 22},
        {"valid": False},
        {"source_dimensions": {"width_m": 3, "height_m": 7}},
        {"geometry": {"type": "Polygon", "coordinates": []}},
    ):
        bad = reply.model_copy(update={"result": {**result, **change}})
        with pytest.raises(ValueError):
            validate_reply(sent, bad.model_dump_json().encode())
    bad = reply.model_copy(update={"payload": {"width_m": 3, "height_m": 7}})
    with pytest.raises(ValueError, match="payload"):
        validate_reply(sent, bad.model_dump_json().encode())
