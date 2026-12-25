"""Approved local executable configuration; no prompt-provided paths or network API."""
import hashlib
import os
from pathlib import Path

MODEL_SHA256 = "11fe79209c433ec189b1d19b8626c20ff7319b71aac79915b54e570e89a3c6cb"
SOURCE_REVISION = "7c78ace2e587ac246a780abc144defb147b838ed"
MODEL_ID = "Text2Floorplan Flow Matching v1.1.0"


def configuration():
    root = os.environ.get("BUILDING_AI_TEXT2FLOORPLAN")
    if not root:
        return None
    root = Path(root).resolve()
    python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    checkpoint = root / "checkpoints/flow_matching_best.pth"
    clip = root / "models/clip"
    if not (python.is_file() and (root/"infer.py").is_file() and checkpoint.is_file()
            and (clip/"config.json").is_file() and (clip/"model.safetensors").is_file()):
        return None
    return root, python, checkpoint, clip


def status():
    return {"status": "CONFIGURED" if configuration() else "NOT_CONFIGURED",
            "model": MODEL_ID, "source_revision": SOURCE_REVISION,
            "scope": "text_conditioned_concept_geometry; placement independently checked",
            "live_inference_verified": False}


def command(config, output, seed, prompt):
    root, python, checkpoint, clip = config
    with checkpoint.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != MODEL_SHA256:
            raise ValueError("Checkpoint SHA-256 mismatch; model not executed")
    return [str(python), str(root/"infer.py"), "--prompt", prompt, "--checkpoint", str(checkpoint),
            "--clip-dir", str(clip), "--device", "cpu", "--seed", str(seed), "--output-dir", str(output)]
