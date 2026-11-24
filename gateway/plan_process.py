"""02: bounded process lifetime; Windows starts suspended and fails closed."""

import os
import signal
import subprocess
import threading
from uuid import uuid4


class ConfinementError(RuntimeError):
    """The worker never started safely; callers must not retry unrestricted."""


class PlanProcess:
    def __init__(
        self,
        command,
        *,
        cwd,
        env,
        stdout,
        stderr,
        stdin=None,
        memory_bytes=4 * 1024**3,
        cpu_seconds=45,
    ):
        self.lock = threading.RLock()
        self.job = None
        self.process = None
        try:
            if os.name == "nt":
                from gateway.windows_job import WindowsJob

                self.job = WindowsJob(
                    "Local\\BuildingAI-" + uuid4().hex, memory_bytes, cpu_seconds
                )
                env = {**env, "BUILDING_AI_JOB": self.job.name}
            self.process = subprocess.Popen(
                command,
                cwd=cwd,
                env=env,
                stdout=stdout,
                stderr=stderr,
                stdin=stdin,
                **({"creationflags": 0x4} if self.job else {"start_new_session": True}),
            )
            if self.job:
                self.job.attach_and_resume(self.process)
        except BaseException as error:
            try:
                if self.process:
                    self.process.kill()
            finally:
                self.close()
            if isinstance(error, Exception):
                raise ConfinementError(
                    "Process confinement setup failed; worker terminated"
                ) from error
            raise

    @property
    def pid(self):
        return self.process.pid

    def poll(self):
        return self.process.poll()

    def wait(self, timeout=None):
        return self.process.wait(timeout=timeout)

    def kill_tree(self):
        with self.lock:
            if self.job:
                self.job.kill()
            else:
                try:
                    os.killpg(self.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass

    def usage(self):
        with self.lock:
            return self.job.usage() if self.job else None

    def close(self):
        with self.lock:
            process, job = self.process, self.job
            try:
                try:
                    if process:
                        self.kill_tree()
                finally:
                    # KILL_ON_JOB_CLOSE remains effective even if explicit
                    # TerminateJobObject fails; never leak the confinement handle.
                    if job:
                        job.close()
            finally:
                try:
                    if process:
                        process.wait(timeout=5)
                finally:
                    if os.name == "nt" and process:
                        # CPython3.12 Popen owns this native handle.
                        process._handle.Close()
                    self.process = None
                    self.job = None
