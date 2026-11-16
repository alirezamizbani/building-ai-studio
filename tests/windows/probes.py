"""Real Job Objects probes; this suite is selected only by the Windows workflow.

Every probe is suspended until constrained. Small fixtures have independent wall
budgets; they never allocate/spin in the pytest process.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.skipif(os.name != "nt", reason="Native Windows API probes")


def launch(tmp_path, source, *, memory=128 * 1024**2, cpu=3):
    from gateway.plan_process import PlanProcess

    with (
        (tmp_path / "stdout").open("wb") as out,
        (tmp_path / "stderr").open("wb") as err,
    ):
        return PlanProcess(
            [sys.executable, "-c", source],
            cwd=ROOT,
            env={**os.environ, "PYTHONUTF8": "1"},
            stdout=out,
            stderr=err,
            memory_bytes=memory,
            cpu_seconds=cpu,
        )


def test_memory_limit_and_actual_accounting(tmp_path):
    p = launch(
        tmp_path,
        "small=bytearray(32*1024**2); print(len(small))\ntry: bytearray(256*1024**2)\nexcept MemoryError: print('ENFORCED')",
    )
    try:
        assert p.wait(timeout=8) == 0
        assert b"ENFORCED" in (tmp_path / "stdout").read_bytes()
        usage = p.usage()
        # Windows includes the denied commit attempt in this peak counter.
        # Preserve the measured value rather than clamp it to the configured cap.
        assert usage["peak_job_commit_bytes"] > 0
        assert b"33554432" in (tmp_path / "stdout").read_bytes()
        from gateway.windows_job import Extended, info

        configured = info(p.job.handle, Extended, 9).job_memory
        assert configured == 128 * 1024**2
        usage["configured_job_memory_bytes"] = configured
        usage["successful_allocation_bytes"] = 32 * 1024**2
        usage["denied_allocation_bytes"] = 256 * 1024**2
        assert (
            usage["total_processes"] >= 1
        )  # venv redirector may start the interpreter child
        (tmp_path / "memory-usage.json").write_text(json.dumps(usage))
    finally:
        p.close()


def test_cpu_limit_terminates_process(tmp_path):
    p = launch(tmp_path, "while True: pass", cpu=1)
    try:
        assert p.wait(timeout=8) != 0
        usage = p.usage()
        assert usage["cpu_user_seconds"] >= 0.8
        (tmp_path / "cpu-usage.json").write_text(json.dumps(usage))
    finally:
        p.close()


def alive(pid):
    import ctypes as c
    from ctypes import wintypes as w

    k = c.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    k.OpenProcess.restype = w.HANDLE
    k.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
    k.CloseHandle.argtypes = [w.HANDLE]
    h = k.OpenProcess(0x100000, False, pid)
    if not h:
        return False
    try:
        return k.WaitForSingleObject(h, 0) == 258
    finally:
        k.CloseHandle(h)


@pytest.mark.parametrize(
    "stop", ["timeout", "shutdown", "root_exit", "termination_error"]
)
def test_entire_process_tree_cleanup(tmp_path, stop, monkeypatch):
    marker = tmp_path / "child.pid"
    source = (
        "import subprocess,sys,time,pathlib; "
        "p=subprocess.Popen([sys.executable,'-c','import time; time.sleep(20)']); "
        f"pathlib.Path({str(marker)!r}).write_text(str(p.pid)); "
        + ("pass" if stop == "root_exit" else "time.sleep(20)")
    )
    p = launch(tmp_path, source, memory=256 * 1024**2)
    pid = p.pid
    try:
        deadline = time.monotonic() + 5
        while not marker.exists() and time.monotonic() < deadline:
            time.sleep(0.02)
        assert marker.exists()
        child = int(marker.read_text())
        assert alive(child)
        if stop == "timeout":
            with pytest.raises(subprocess.TimeoutExpired):
                p.wait(timeout=0.05)
            p.kill_tree()
        elif stop == "shutdown":
            p.kill_tree()
        elif stop == "termination_error":

            def denied():
                raise OSError("injected TerminateJobObject failure")

            monkeypatch.setattr(p.job, "kill", denied)
            with pytest.raises(OSError, match="TerminateJobObject failure"):
                p.close()
        else:
            assert p.wait(timeout=5) == 0
    finally:
        p.close()
    deadline = time.monotonic() + 3
    while (alive(pid) or alive(child)) and time.monotonic() < deadline:
        time.sleep(0.02)
    assert not alive(pid) and not alive(child)
    (tmp_path / "tree-cleanup.json").write_text(
        json.dumps(
            {"root_pid": pid, "child_pid": child, "stop": stop, "both_stopped": True}
        )
    )


def test_assignment_failure_never_starts_worker(tmp_path, monkeypatch):
    from gateway import windows_job

    marker = tmp_path / "should-not-exist"

    def fail(*args):
        raise RuntimeError("Confinement failed: injected assignment denial")

    monkeypatch.setattr(windows_job.WindowsJob, "attach_and_resume", fail)
    with pytest.raises(RuntimeError, match="confinement setup failed"):
        launch(tmp_path, f"from pathlib import Path; Path({str(marker)!r}).touch()")
    assert not marker.exists()


def test_worker_refuses_unconfined_job(tmp_path):
    p = launch(
        tmp_path,
        "import os; os.environ.pop('BUILDING_AI_JOB'); "
        "from gateway.plan_worker import apply_limits; apply_limits()",
    )
    try:
        assert p.wait(timeout=8) != 0
        assert (
            b"Windows worker requires its parent Job"
            in (tmp_path / "stderr").read_bytes()
        )
    finally:
        p.close()


def test_repeated_close_releases_handles(tmp_path):
    import ctypes as c
    from ctypes import wintypes as w

    k = c.WinDLL("kernel32", use_last_error=True)
    k.GetProcessHandleCount.argtypes = [w.HANDLE, c.POINTER(w.DWORD)]

    def count():
        n = w.DWORD()
        assert k.GetProcessHandleCount(w.HANDLE(-1), c.byref(n))
        return n.value

    before = count()
    for _ in range(8):
        p = launch(tmp_path, "pass")
        assert p.wait(timeout=5) == 0
        p.close()
        p.close()
    after = count()
    assert after <= before + 2
    (tmp_path / "handles.json").write_text(
        json.dumps({"before": before, "after": after, "runs": 8})
    )
