"""Bounded two-engine backend workflow; no UI, commands or synthetic replacement."""

import argparse
import json
from pathlib import Path
from uuid import uuid4

from gateway.engine_service import EngineService
from gateway.engine_worker import rectangle_dimensions


def qwen_dimensions(exchange):
    if exchange["engine_id"] != "qwen_local" or exchange["level"] != "SAMPLE_OK":
        raise ValueError("Real successful Qwen generation required")
    result = exchange["responses"][-1]["result"]
    if (
        not result.get("sample_executed")
        or result["raw_response"].get("eval_count", 0) <= 0
    ):
        raise ValueError("Handshake is not model execution")
    data = json.loads(result["raw_response"]["response"])
    if (
        not isinstance(data, dict)
        or not {"width_m", "height_m"} <= set(data)
        or not set(data) <= {"width_m", "height_m", "unit"}
    ):
        raise ValueError("Unexpected model fields")
    if "unit" in data and data["unit"] != "m":
        raise ValueError("Unexpected model unit")
    # _m field names carry SI. Never insert an omitted unit, vertex or other geometry.
    dimensions = {k: data[k] for k in ("width_m", "height_m")}
    rectangle_dimensions(dimensions)
    return dimensions


def check_generated_rectangle(service, exchange):
    dimensions = qwen_dimensions(exchange)
    checked = service.probe("shapely", payload=dimensions)
    if checked["level"] != "SAMPLE_OK":
        raise ValueError("Real Shapely validation failed")
    result = checked["responses"][-1]["result"]
    if result.get("source_dimensions") != dimensions or result.get("valid") is not True:
        raise ValueError("Shapely did not validate the actual transferred data")
    return {
        "workflow_version": "qwen-shapely-01.0",
        "workflow_id": uuid4().hex,
        "status": "SAMPLE_OK",
        "kind": "Dimension interpretation and geometry check, NOT floorplan generation",
        "qwen_run_id": exchange["run_id"],
        "qwen_request_id": exchange["requests"][-1]["request_id"],
        "transferred_payload": dimensions,
        "shapely_exchange": checked,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtimes", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    service = EngineService(
        args.output, json.loads(args.runtimes.read_text(encoding="utf-8"))
    )
    exchange = service.probe("qwen_local")
    result = check_generated_rectangle(service, exchange)
    (args.output / "workflow.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    print(
        json.dumps({"status": result["status"], "workflow_id": result["workflow_id"]})
    )


if __name__ == "__main__":
    main()
