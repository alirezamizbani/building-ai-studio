"""Fixed samples only. JSON-lines stdin/stdout; never execute payload commands."""

import argparse
import hashlib
import importlib
import json
import os
import sys
import time
from pathlib import Path

from building_ai.design.engine_protocol import EngineMessage
from building_ai.foundation.process_usage import process_usage

MODULES = {
    "qwen_local": "json",
    "ortools": "ortools",
    "shapely": "shapely",
    "ezdxf": "ezdxf",
    "dxf_analyzer": "ezdxf",
    "ifcopenshell": "ifcopenshell",
    "aeclib": "aeclib",
}


OPERATIONS = {
    "qwen_local": "run_sample",
    "ortools": "solve",
    "shapely": "validate",
    "dxf_analyzer": "query",
    "ezdxf": "convert",
    "ifcopenshell": "convert",
    "aeclib": "validate",
}


def rectangle_dimensions(payload):
    import math

    if not isinstance(payload, dict) or set(payload) != {"width_m", "height_m"}:
        raise ValueError("Only rectangle dimensions accepted")
    values = tuple(payload[k] for k in ("width_m", "height_m"))
    if any(
        isinstance(v, bool)
        or not isinstance(v, (int, float))
        or not math.isfinite(v)
        or not 0 < v <= 100
        for v in values
    ):
        raise ValueError("Dimensions must be finite positive metres <=100")
    return values


def sample(engine, output, payload=None):
    if engine == "aeclib":
        from aeclib.us.interior.generic import validate_minimum_room_width

        passed = validate_minimum_room_width(100)
        failed = validate_minimum_room_width(20)
        return {
            "rule": "IBC2024 1208.1; inches, not project approval",
            "width100_status": passed.status.value,
            "width20_status": failed.status.value,
        }
    if engine == "ifcopenshell":
        import ifcopenshell
        from ifcopenshell import guid

        model = ifcopenshell.file(schema="IFC4")
        project = model.create_entity(
            "IfcProject", GlobalId=guid.new(), Name="Studio fixed sample"
        )
        model.write(str(output / "sample.ifc"))
        restored = ifcopenshell.open(str(output / "sample.ifc"))
        return {
            "schema": restored.schema,
            "project_name": restored.by_guid(project.GlobalId).Name,
            "entities": len(list(restored)),
        }
    if engine == "shapely":
        from shapely.geometry import Polygon

        if payload is not None:
            width, height = rectangle_dimensions(payload)
            polygon = Polygon([(0, 0), (width, 0), (width, height), (0, height)])
            return {
                "source_dimensions": payload,
                "valid": polygon.is_valid,
                "area_m2": polygon.area,
                "geometry": polygon.__geo_interface__,
            }
        polygon = Polygon([(0, 0), (10, 0), (10, 6), (6, 6), (6, 10), (0, 10)])
        return {
            "geometry": polygon.__geo_interface__,
            "valid": polygon.is_valid,
            "area_m2": polygon.area,
        }
    if engine == "ezdxf":
        import ezdxf

        doc = ezdxf.new()
        doc.modelspace().add_line((0, 0), (1, 0))
        doc.saveas(output / "sample.dxf")
        restored = ezdxf.readfile(output / "sample.dxf")
        return {
            "entities": len(restored.modelspace()),
            "type": restored.modelspace()[0].dxftype(),
        }
    if engine == "dxf_analyzer":
        from building_ai.drawing.inspect_dxf import inspect_dxf_bytes

        return inspect_dxf_bytes(
            (
                Path(__file__).resolve().parents[1] / "gateway/fixtures/multi-line.dxf"
            ).read_bytes()
        )
    if engine == "ortools":
        from building_ai.building_model.brief import PlanBrief
        from building_ai.design.engines import OrToolsEngine

        brief = PlanBrief.model_validate_json(
            (
                Path(__file__).resolve().parents[1] / "fixtures/plan_mvp/brief.json"
            ).read_bytes()
        )
        result = OrToolsEngine().run(brief, output / "plan")
        if result.status != "VALIDATED":
            raise ValueError("Existing plan sample not validated")
        return {
            "status": result.status,
            "run": json.loads((output / "plan/run.json").read_text()),
        }
    raise ValueError("Sample not allowlisted")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", choices=tuple(MODULES), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if os.name != "nt":
        import resource

        resource.setrlimit(resource.RLIMIT_CPU, (25, 25))
        resource.setrlimit(resource.RLIMIT_AS, (2 * 1024**3, 2 * 1024**3))
        resource.setrlimit(resource.RLIMIT_FSIZE, (8 * 1024**2, 8 * 1024**2))
    args.output.mkdir(parents=True, exist_ok=True)
    for line in sys.stdin.buffer:
        # Malformed/incompatible messages never import the engine or execute work.
        try:
            if len(line) > 65536:
                raise ValueError("Message too large")
            message = EngineMessage.model_validate_json(line)
            if (
                message.status != "REQUEST"
                or message.engine_id != args.engine
                or (
                    message.payload
                    and not (
                        args.engine == "shapely" and message.operation == "validate"
                    )
                )
                or message.result is not None
                or message.error is not None
                or message.artifact_manifest
                or message.execution_metadata
            ):
                raise ValueError(
                    "Only empty fixed-sample requests for the selected engine are allowed"
                )
        except ValueError:
            return 2
        start = time.monotonic()
        reply = message.model_dump()
        membership = False
        try:
            if os.name == "nt":
                from gateway.windows_job import C, W, checked, close, in_job, open_job

                name = os.environ.get("BUILDING_AI_JOB")
                if not name:
                    raise RuntimeError("Worker requires a constrained Job")
                handle = checked(open_job(4, False, name))
                try:
                    member = W.BOOL()
                    checked(in_job(W.HANDLE(-1), handle, C.byref(member)))
                    if not member.value:
                        raise RuntimeError("Worker outside expected Job")
                    membership = True
                finally:
                    close(handle)
            if args.engine == "qwen_local":
                from gateway.qwen_sample import local_qwen

                result = local_qwen(message.operation, args.output)
                reply.update(status="OK", result=result)
            module = importlib.import_module(MODULES[args.engine])
            version = getattr(module, "__version__", None)
            if version is None:
                from importlib.metadata import version as package_version

                version = package_version(MODULES[args.engine])
            if args.engine == "qwen_local":
                pass
            elif message.operation in {"hello", "status", "capabilities"}:
                result = {
                    "version": version,
                    "operations": [
                        "hello",
                        "status",
                        "capabilities",
                        "run_sample",
                        OPERATIONS[args.engine],
                    ],
                    "engine_imported": True,
                    "sample_executed": False,
                    "cancel": "UNSUPPORTED; transport timeout terminates worker tree",
                }
            elif message.operation in {"run_sample", OPERATIONS[args.engine]}:
                result = sample(args.engine, args.output, message.payload or None)
            else:
                raise ValueError("Operation not supported")
            reply.update(status="OK", result=result)
        except Exception as error:  # noqa: BLE001 - engine failures become wire errors
            reply.update(
                status="ERROR",
                error={"type": type(error).__name__, "message": str(error)[:1000]},
            )
        reply["execution_metadata"] = {
            "pid": os.getpid(),
            "windows_job_membership_verified": membership,
            "elapsed_seconds": time.monotonic() - start,
            **process_usage(),
            "gpu": "NOT_USED",
        }
        reply["artifact_manifest"] = [
            {
                "path": str(p.relative_to(args.output)),
                "size_bytes": p.stat().st_size,
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
            }
            for p in sorted(args.output.rglob("*"))
            if p.is_file()
            and "ollama-home" not in p.relative_to(args.output).parts
            and p.stat().st_size <= 8 * 1024**2
        ]
        print(json.dumps(reply, ensure_ascii=False, default=str), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
