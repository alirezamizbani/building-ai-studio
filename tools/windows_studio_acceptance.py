"""Bounded Windows test/browser orchestration, fail on skipped selected cases."""

import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from xml.etree import ElementTree

# Direct tool execution also resolves the existing gateway package.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from gateway.plan_process import PlanProcess

EVIDENCE = ROOT / "studio-evidence"


def start(command, name, cpu=120):
    with (
        (EVIDENCE / f"{name}.stdout").open("wb") as out,
        (EVIDENCE / f"{name}.stderr").open("wb") as err,
    ):
        return PlanProcess(
            command,
            cwd=ROOT,
            env={**os.environ, "PYTHONUTF8": "1"},
            stdout=out,
            stderr=err,
            cpu_seconds=cpu,
        )


def run(command, name, wall=180):
    process = start(command, name)
    try:
        code = process.wait(timeout=wall)
        usage = process.usage()
        if code != 0 and name == "api-tests":
            report = EVIDENCE / "api-tests.xml"
            if report.is_file():
                for case in ElementTree.parse(report).findall(".//testcase"):
                    failure = case.find("failure")
                    if failure is None:
                        failure = case.find("error")
                    if failure is not None:
                        print(f"{case.attrib['name']}: {failure.get('message', '')[:800]}", flush=True)
        assert code == 0, f"{name} failed ({code}); inspect {name}.stdout/stderr"
        return usage
    finally:
        process.close()


def junit(name, minimum):
    cases = ElementTree.parse(EVIDENCE / name).findall(".//testcase")
    assert len(cases) >= minimum
    assert all(
        not any(c.find(k) is not None for k in ("failure", "error", "skipped"))
        for c in cases
    )
    return len(cases)


def main():
    assert os.name == "nt", "Real native Windows execution required"
    EVIDENCE.mkdir(exist_ok=True)
    py = sys.executable
    usage = {}
    usage["native_probes"] = run(
        [
            py,
            "-m",
            "pytest",
            "tests/windows/probes.py",
            "-q",
            "--basetemp=studio-evidence/probes",
            "--junitxml=studio-evidence/windows-tests.xml",
        ],
        "windows-tests",
    )
    # 3 POSIX rlimit probes are explicitly deselected, replaced by 9 native tests.
    os.environ["STUDIO_TEST_EVIDENCE"] = str(EVIDENCE / "api-jobs")
    usage["api_tests"] = run(
        [
            py,
            "-m",
            "pytest",
            "tests/test_plan_studio.py",
            "-q",
            "-k",
            "not real_os_resource_enforcement",
            "--junitxml=studio-evidence/api-tests.xml",
        ],
        "api-tests",
    )
    usage["model_tests"] = run(
        [
            py,
            "-m",
            "pytest",
            "tests/test_plan_mvp.py",
            "-q",
            "--junitxml=studio-evidence/model-tests.xml",
        ],
        "model-tests",
    )
    counts = {
        "windows_native": junit("windows-tests.xml", 9),
        "api": junit("api-tests.xml", 19),
        "model": junit("model-tests.xml", 38),
    }
    os.environ["PLAN_STUDIO_URL"] = "http://127.0.0.1:8765"
    os.environ["STUDIO_REQUIRE_REVISION_STORE"] = "1"
    server = start(
        [py, "-m", "gateway.dxf_web_app", "--plan-studio", "--port", "8765",
         "--project-store", str(EVIDENCE / "revision-store.sqlite3")], "server"
    )
    try:
        for _ in range(50):
            try:
                with urllib.request.urlopen(
                    "http://127.0.0.1:8765/plan/", timeout=1
                ) as response:
                    assert response.status == 200
                break
            except OSError:
                if server.poll() is not None:
                    raise RuntimeError("Gateway exited before readiness") from None
                time.sleep(0.1)
        else:
            raise RuntimeError("Gateway readiness timed out")
        usage["chrome"] = run(["node", "scripts/plan-studio-acceptance.cjs"], "browser")
        usage["server"] = server.usage()
    finally:
        # Closing the outer server Job also kills all its constrained descendants.
        server.close()
    (EVIDENCE / "windows-resources.json").write_text(
        json.dumps(
            {
                "platform": sys.platform,
                "python": sys.version,
                "counts": counts,
                "skipped": 0,
                "posix_probes_deselected": 3,
                "job_accounting": usage,
                "outer_limits": {
                    "job_memory_bytes": 4 * 1024**3,
                    "cpu_seconds": 120,
                    "command_wall_seconds": 180,
                },
                "laptop_validation": "NOT_TESTED",
                "interactive_undo": "DEFERRED",
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    # No evidence producer remains active when the final snapshot is made.
    subprocess.run(
        [py, "tools/check_studio_evidence.py", "--root", str(EVIDENCE)], check=True
    )
    manifest = json.loads((EVIDENCE / "manifest.json").read_text())
    assert all(
        hashlib.sha256((EVIDENCE / n).read_bytes()).hexdigest() == h
        for n, h in manifest.items()
    )
    print(json.dumps({"status": "WINDOWS_E2E_PASS", "counts": counts, "skipped": 0}))


if __name__ == "__main__":
    main()
