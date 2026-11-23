"""Bounded cross-platform orchestration of the real site-to-plan browser path."""

import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from gateway.plan_process import PlanProcess


def main():
    root = ROOT / "site-evidence"
    root.mkdir(exist_ok=True)
    env = {**os.environ, "PLAN_STUDIO_URL": "http://127.0.0.1:8767", "SITE_EVIDENCE": str(root), "PYTHONUTF8": "1"}
    with (root / "server.stdout").open("wb") as out, (root / "server.stderr").open("wb") as err:
        server = PlanProcess([sys.executable, "-m", "gateway.dxf_web_app", "--plan-studio", "--port", "8767"], cwd=ROOT, env=env, stdout=out, stderr=err, cpu_seconds=120)
        try:
            for _ in range(50):
                try:
                    with urllib.request.urlopen(env["PLAN_STUDIO_URL"] + "/plan/", timeout=1) as response:
                        assert response.status == 200
                    break
                except OSError:
                    if server.poll() is not None:
                        raise RuntimeError("Gateway exited before readiness") from None
                    time.sleep(0.1)
            else:
                raise RuntimeError("Gateway readiness timed out")
            with (root / "browser.stdout").open("wb") as browser_out, (root / "browser.stderr").open("wb") as browser_err:
                subprocess.run(["node", "scripts/site-to-plan-acceptance.cjs"], cwd=ROOT, env=env, stdout=browser_out, stderr=browser_err, timeout=150, check=True)
            (root / "server-resources.json").write_text(json.dumps(server.usage(), indent=2), encoding="utf-8")
        finally:
            server.close()
    subprocess.run([sys.executable, "tools/check_site_evidence.py", "--root", str(root)], cwd=ROOT, check=True, timeout=30)


if __name__ == "__main__":
    main()
