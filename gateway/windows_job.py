"""Native Windows confinement. Imported only on Windows; no third-party dependency.

Create the Job before a suspended process, assign it, then resume its sole initial
thread using documented Toolhelp/ResumeThread APIs. Every setup failure kills the
still-suspended process. Handles are never inherited by the worker.
"""

import ctypes as C
import os
from ctypes import wintypes as W

K = C.WinDLL("kernel32", use_last_error=True)
SIZE = C.c_size_t


class IO(C.Structure):
    _fields_ = [(n, C.c_ulonglong) for n in ("ro", "wo", "oo", "rb", "wb", "ob")]


class Basic(C.Structure):
    _fields_ = [
        ("process_time", C.c_longlong),
        ("job_time", C.c_longlong),
        ("flags", W.DWORD),
        ("min_ws", SIZE),
        ("max_ws", SIZE),
        ("active", W.DWORD),
        ("affinity", SIZE),
        ("priority", W.DWORD),
        ("scheduling", W.DWORD),
    ]


class Extended(C.Structure):
    _fields_ = [
        ("basic", Basic),
        ("io", IO),
        ("process_memory", SIZE),
        ("job_memory", SIZE),
        ("peak_process_memory", SIZE),
        ("peak_job_memory", SIZE),
    ]


class Accounting(C.Structure):
    _fields_ = [
        ("user", C.c_longlong),
        ("kernel", C.c_longlong),
        ("period_user", C.c_longlong),
        ("period_kernel", C.c_longlong),
        ("faults", W.DWORD),
        ("total", W.DWORD),
        ("active", W.DWORD),
        ("terminated", W.DWORD),
    ]


class ThreadEntry(C.Structure):
    _fields_ = [
        (n, t)
        for n, t in (
            ("size", W.DWORD),
            ("usage", W.DWORD),
            ("id", W.DWORD),
            ("owner", W.DWORD),
            ("base", W.LONG),
            ("delta", W.LONG),
            ("flags", W.DWORD),
        )
    ]


def api(name, restype, *args):
    f = getattr(K, name)
    f.restype, f.argtypes = restype, args
    return f


create = api("CreateJobObjectW", W.HANDLE, C.c_void_p, W.LPCWSTR)
open_job = api("OpenJobObjectW", W.HANDLE, W.DWORD, W.BOOL, W.LPCWSTR)
close = api("CloseHandle", W.BOOL, W.HANDLE)
set_info = api(
    "SetInformationJobObject", W.BOOL, W.HANDLE, C.c_int, C.c_void_p, W.DWORD
)
query = api(
    "QueryInformationJobObject",
    W.BOOL,
    W.HANDLE,
    C.c_int,
    C.c_void_p,
    W.DWORD,
    C.c_void_p,
)
assign = api("AssignProcessToJobObject", W.BOOL, W.HANDLE, W.HANDLE)
terminate = api("TerminateJobObject", W.BOOL, W.HANDLE, W.UINT)
open_process = api("OpenProcess", W.HANDLE, W.DWORD, W.BOOL, W.DWORD)
in_job = api("IsProcessInJob", W.BOOL, W.HANDLE, W.HANDLE, C.POINTER(W.BOOL))
snapshot = api("CreateToolhelp32Snapshot", W.HANDLE, W.DWORD, W.DWORD)
first = api("Thread32First", W.BOOL, W.HANDLE, C.POINTER(ThreadEntry))
next_thread = api("Thread32Next", W.BOOL, W.HANDLE, C.POINTER(ThreadEntry))
open_thread = api("OpenThread", W.HANDLE, W.DWORD, W.BOOL, W.DWORD)
resume = api("ResumeThread", W.DWORD, W.HANDLE)
FLAGS = 0x2000 | 0x200 | 0x4  # KILL_ON_JOB_CLOSE, JOB_MEMORY, JOB_TIME


def checked(value):
    if not value:
        raise C.WinError(C.get_last_error())
    return value


def info(handle, cls, kind):
    value = cls()
    checked(query(handle, kind, C.byref(value), C.sizeof(value), None))
    return value


def resume_initial_thread(pid):
    snap = snapshot(4, 0)  # TH32CS_SNAPTHREAD
    if snap == W.HANDLE(-1).value:
        raise C.WinError(C.get_last_error())
    try:
        entry = ThreadEntry()
        entry.size = C.sizeof(entry)
        checked(first(snap, C.byref(entry)))
        ids = []
        while True:
            if entry.owner == pid:
                ids.append(entry.id)
            if not next_thread(snap, C.byref(entry)):
                if C.get_last_error() != 18:  # ERROR_NO_MORE_FILES
                    raise C.WinError(C.get_last_error())
                break
        if len(ids) != 1:
            raise RuntimeError(
                "Confinement failed: expected one suspended initial thread"
            )
        thread = checked(open_thread(2, False, ids[0]))
        try:
            if resume(thread) != 1:
                raise RuntimeError(
                    "Confinement failed: unexpected initial suspend count"
                )
        finally:
            close(thread)
    finally:
        close(snap)


class WindowsJob:
    def __init__(self, name, memory_bytes, cpu_seconds):
        self.handle = checked(create(None, name))
        self.name = name
        try:
            if C.get_last_error() == 183:
                raise RuntimeError("Confinement failed: Job name already exists")
            limits = Extended()
            limits.basic.flags = FLAGS
            limits.basic.job_time = int(cpu_seconds * 10_000_000)
            limits.job_memory = memory_bytes
            checked(set_info(self.handle, 9, C.byref(limits), C.sizeof(limits)))
            actual = info(self.handle, Extended, 9)
            if (
                actual.basic.flags & FLAGS != FLAGS
                or actual.job_memory != memory_bytes
                or actual.basic.job_time != limits.basic.job_time
            ):
                raise RuntimeError("Confinement failed: Job limits did not read back")
        except BaseException:
            self.close()
            raise

    def attach_and_resume(self, process):
        handle = checked(open_process(0x100 | 0x1 | 0x400, False, process.pid))
        try:
            checked(assign(self.handle, handle))
            member = W.BOOL()
            checked(in_job(handle, self.handle, C.byref(member)))
            if not member.value:
                raise RuntimeError("Confinement failed: process is outside Job")
            resume_initial_thread(process.pid)
        finally:
            close(handle)

    def kill(self):
        checked(terminate(self.handle, 1))

    def usage(self):
        memory = info(self.handle, Extended, 9)
        times = info(self.handle, Accounting, 1)
        return {
            "source": "Windows Job Object accounting",
            "peak_job_commit_bytes": memory.peak_job_memory,
            "cpu_user_seconds": times.user / 10_000_000,
            "cpu_system_seconds": times.kernel / 10_000_000,
            "total_processes": times.total,
            "active_processes": times.active,
        }

    def close(self):
        if self.handle:
            close(self.handle)
            self.handle = None


def worker_limits():
    """Read actual named Job membership/limits, never trust environment claims."""
    name = os.environ.get("BUILDING_AI_JOB")
    if not name:
        raise RuntimeError("Confinement failed: Windows worker requires its parent Job")
    handle = checked(open_job(4, False, name))  # QUERY
    try:
        member = W.BOOL()
        checked(in_job(W.HANDLE(-1), handle, C.byref(member)))
        limits = info(handle, Extended, 9)
        if not member.value or limits.basic.flags & FLAGS != FLAGS:
            raise RuntimeError(
                "Confinement failed: required Job membership/limits absent"
            )
        if limits.job_memory != 4 * 1024**3 or limits.basic.job_time != 450_000_000:
            raise RuntimeError("Confinement failed: unexpected production Job limits")
        return {
            "cpu_seconds": limits.basic.job_time / 10_000_000,
            "job_memory_bytes": limits.job_memory,
            "address_space_bytes": None,
            "file_bytes": None,
            "solver_workers": 1,
            "mechanism": "Windows Job Object",
            "kill_on_job_close": True,
        }
    finally:
        close(handle)
