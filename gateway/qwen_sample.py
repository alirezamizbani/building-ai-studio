"""Owned transient Ollama; loopback, existing local weights, no pulls/cloud."""

import json
import os
import socket
import subprocess
import time
from pathlib import Path
from urllib.request import Request, urlopen

PROMPT = "A residential site is ten metres wide and eight metres deep. Return only a JSON object with numeric width_m and height_m and unit m. No code. /no_think"
BASE = "http://127.0.0.1:11435"


def local_qwen(operation, output):
    if operation not in {"hello", "status", "capabilities", "run_sample"}:
        raise ValueError("Unsupported neural operation")
    binary = Path(os.environ["BUILDING_AI_OLLAMA_BINARY"]).resolve(strict=True)
    models = Path(os.environ["BUILDING_AI_OLLAMA_MODELS"]).resolve(strict=True)
    if not (models / "manifests/registry.ollama.ai/library/qwen3/8b").is_file():
        raise ValueError("Required existing qwen3:8b manifest absent; never pull")
    with socket.socket() as test:
        if test.connect_ex(("127.0.0.1", 11435)) == 0:
            raise RuntimeError("Transient port already owned; refusing reuse")
    home = output / "ollama-home"
    home.mkdir(exist_ok=True)
    env = {
        k: os.environ[k] for k in ("SystemRoot", "WINDIR", "PATH") if k in os.environ
    }
    env.update(
        HOME=str(home),
        USERPROFILE=str(home),
        APPDATA=str(home / "Roaming"),
        LOCALAPPDATA=str(home / "Local"),
        TEMP=str(home),
        TMP=str(home),
        OLLAMA_MODELS=str(models),
        OLLAMA_HOST="127.0.0.1:11435",
        OLLAMA_NO_CLOUD="1",
        OLLAMA_MAX_LOADED_MODELS="1",
        OLLAMA_NUM_PARALLEL="1",
    )

    def api(path, payload=None, timeout=5):
        req = Request(
            BASE + path,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={"Content-Type": "application/json"},
        )
        with urlopen(req, timeout=timeout) as r:
            return json.load(r)

    with (output / ("ollama-" + operation + ".log")).open("wb") as log:
        process = subprocess.Popen(
            [str(binary), "serve"],
            env=env,
            stdout=log,
            stderr=log,
            creationflags=0x08000000 if os.name == "nt" else 0,
        )
        try:
            for _ in range(40):
                if process.poll() is not None:
                    raise RuntimeError("Owned Ollama exited before readiness")
                try:
                    version = api("/api/version")
                    break
                except OSError:
                    time.sleep(0.25)
            else:
                raise TimeoutError("Ollama startup deadline")
            tags = api("/api/tags")
            model = next((m for m in tags["models"] if m["name"] == "qwen3:8b"), None)
            if model is None:
                raise ValueError("Existing local model not resolved; no pull permitted")
            info = {
                "version": version["version"],
                "model": model,
                "operations": ["hello", "status", "capabilities", "run_sample"],
                "sample_executed": False,
                "endpoint": BASE,
            }
            if operation in {"hello", "status", "capabilities"}:
                return info
            if operation != "run_sample":
                raise ValueError("Unsupported neural operation")
            sent = {
                "model": "qwen3:8b",
                "prompt": PROMPT,
                "stream": False,
                "think": False,
                "format": "json",
                "keep_alive": 0,
                "options": {
                    "num_predict": 80,
                    "num_ctx": 2048,
                    "num_thread": 6,
                    "num_gpu": 0,
                    "temperature": 0,
                    "seed": 42,
                },
            }
            (output / "ollama-request.json").write_text(
                json.dumps(sent, indent=2), encoding="utf-8"
            )
            response = api("/api/generate", sent, timeout=100)
            (output / "ollama-response.json").write_text(
                json.dumps(response, indent=2), encoding="utf-8"
            )
            if (
                response.get("model") != "qwen3:8b"
                or not response.get("done")
                or response.get("eval_count", 0) <= 0
                or not response.get("response")
            ):
                raise ValueError("No completed real model generation")
            return {**info, "sample_executed": True, "raw_response": response}
        finally:
            process.terminate()
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)
