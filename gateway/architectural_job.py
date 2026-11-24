"""02 local CLI: fixed external inference argv, bounded worker and persisted evidence.

This is resource confinement, not an OS filesystem/network sandbox. Run only the
explicitly reviewed source and model chosen by the local operator. No HTTP code
execution, shell, user commands, downloads or automatic installation.
"""

import argparse
import json
import os
import subprocess
import time
from pathlib import Path
from uuid import uuid4

from building_ai.building_model.brief import PlanBrief
from building_ai.design.engines import OrToolsEngine, select_engine
from building_ai.design.text2floorplan import Text2FloorplanEngine
from building_ai.exporters.proposal_svg import write_proposal_svg
from building_ai.verification.proposal_check import verify_proposal
from gateway.plan_process import PlanProcess


def write_json(path, value):
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


class LocalText2Floorplan:
    def __init__(self, config: dict):
        if set(config) != {"python", "source", "checkpoint", "clip_dir"}:
            raise ValueError(
                "Local configuration accepts only python/source/checkpoint/clip_dir"
            )
        self.paths = {k: Path(v).resolve(strict=True) for k, v in config.items()}
        if not self.paths["python"].is_file() or not self.paths["checkpoint"].is_file():
            raise ValueError("Python and checkpoint must be existing files")
        if (
            not (self.paths["source"] / "infer.py").is_file()
            or not (self.paths["clip_dir"] / "config.json").is_file()
        ):
            raise ValueError("Official infer.py and local CLIP configuration required")
        self.evidence = {}

    def __call__(self, prompt: str, output: Path) -> Path:
        output.mkdir(parents=True, exist_ok=False)
        raw = output / "raw"
        raw.mkdir()
        cache = output / "runtime"
        cache.mkdir()
        env = os.environ.copy()
        env.update(
            PYTHONDONTWRITEBYTECODE="1",
            PYTHONUTF8="1",
            PYTHONIOENCODING="utf-8",
            HF_HUB_OFFLINE="1",
            TRANSFORMERS_OFFLINE="1",
            HF_HOME=str(cache),
            MPLCONFIGDIR=str(cache),
            TMP=str(cache),
            TEMP=str(cache),
            OMP_NUM_THREADS="6",
            MKL_NUM_THREADS="6",
            OPENBLAS_NUM_THREADS="6",
        )
        command = [
            str(self.paths["python"]),
            "-B",
            str(self.paths["source"] / "infer.py"),
            "--prompt",
            prompt,
            "--checkpoint",
            str(self.paths["checkpoint"]),
            "--clip-dir",
            str(self.paths["clip_dir"]),
            "--device",
            "cpu",
            "--seed",
            "42",
            "--output-dir",
            str(raw),
        ]
        start = time.monotonic()
        with (output / "inference.log").open("wb") as log:
            worker = PlanProcess(
                command,
                cwd=self.paths["source"],
                env=env,
                stdout=log,
                stderr=log,
                memory_bytes=4 * 1024**3,
                cpu_seconds=240,
            )
            try:
                try:
                    code = worker.wait(timeout=180)
                except subprocess.TimeoutExpired as error:
                    worker.kill_tree()
                    raise RuntimeError(
                        "Inference exceeded 180 seconds; worker tree terminated"
                    ) from error
                self.evidence = {
                    "exit_code": code,
                    "elapsed_seconds": time.monotonic() - start,
                    "usage": worker.usage(),
                    "device": "cpu",
                    "gpu_used": False,
                    "network": "HF offline; no OS network sandbox claimed",
                }
            finally:
                worker.close()
        write_json(output / "execution.json", self.evidence)
        if code:
            raise RuntimeError(f"Text2Floorplan exited {code}; inspect inference.log")
        results = list(raw.glob("floorplan_*.json"))
        if len(results) != 1 or not results[0].with_suffix(".png").is_file():
            raise ValueError("Expected exactly one actual JSON/PNG inference result")
        return results[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--engine", choices=("ortools", "text2floorplan"), required=True
    )
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--brief", type=Path)
    parser.add_argument("--local-config", type=Path)
    parser.add_argument(
        "--prompt", default="A small 2-bedroom apartment with 1 bathroom and 1 balcony."
    )
    args = parser.parse_args()
    root = args.output_root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    output = root / uuid4().hex
    selected = select_engine(
        "constrained_plan" if args.engine == "ortools" else "residential_proposal",
        preferred=args.engine,
    )
    if selected == "ortools":
        if args.brief is None:
            parser.error("OR-Tools requires --brief")
        brief = PlanBrief.model_validate_json(args.brief.read_text(encoding="utf-8"))
        result = OrToolsEngine().run(brief, output)
        report = {"engine": selected, "status": result.status, "output": str(output)}
    else:
        if args.local_config is None:
            parser.error(
                "Text2Floorplan requires reviewed --local-config; nothing is downloaded"
            )
        runner = LocalText2Floorplan(
            json.loads(args.local_config.read_text(encoding="utf-8"))
        )
        try:
            result = Text2FloorplanEngine(runner).run(args.prompt, output)
            proposal = result.proposal
            write_json(output / "proposal.json", proposal.model_dump(mode="json"))
            report = verify_proposal(proposal)
            if report["status"] == "PROPOSAL_GEOMETRY_PASS":
                write_proposal_svg(proposal, output / "preview.svg")
        except (ValueError, TypeError, KeyError, OSError, RuntimeError) as error:
            output.mkdir(parents=True, exist_ok=True)
            report = {
                "status": "REJECTED",
                "engine": selected,
                "reason": str(error),
                "building_plan_accepted": False,
                "cad_export_allowed": False,
            }
        write_json(output / "validation.json", report)
    write_json(output / "engine-result.json", report)
    print(json.dumps({"output": str(output), "status": report["status"]}))
    return 0 if report["status"] in {"VALIDATED", "PROPOSAL_GEOMETRY_PASS"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
