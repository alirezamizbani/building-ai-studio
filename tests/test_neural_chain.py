"""Contract tests; sample dicts here are NOT model execution evidence."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gateway.engine_worker import rectangle_dimensions
from gateway.neural_chain import qwen_dimensions


@pytest.mark.parametrize(
    "data",
    [
        {"width_m": 0, "height_m": 8},
        {"width_m": True, "height_m": 8},
        {"width_m": "10", "height_m": 8},
        {"width_m": float("nan"), "height_m": 8},
        {"width_m": 10**400, "height_m": 8},
        {"width_m": 10, "height_m": 8, "command": "x"},
    ],
)
def test_reject_invalid_rectangle(data):
    with pytest.raises(ValueError):
        rectangle_dimensions(data)


def test_handshake_cannot_feed_chain():
    with pytest.raises(ValueError):
        qwen_dimensions({"engine_id": "qwen_local", "level": "HANDSHAKE_OK"})


def test_real_shapely_consumes_transferred_dimensions(tmp_path):
    pytest.importorskip("shapely")
    from gateway.engine_service import EngineService

    service = EngineService(tmp_path)
    result = service.probe("shapely", payload={"width_m": 7, "height_m": 3})
    assert result["level"] == "SAMPLE_OK"
    assert result["responses"][-1]["result"]["area_m2"] == 21
    assert result["requests"][-1]["operation"] == "validate"
    assert result["requests"][-1]["payload"] == {"width_m": 7, "height_m": 3}


def test_qwen_is_opt_in(tmp_path):
    from gateway.engine_service import EngineService

    with pytest.raises(ValueError):
        EngineService(tmp_path).probe("qwen_local")
