"""OS-measured process usage; RSS is KiB on both supported platforms."""

import os
import sys


def process_usage():
    if os.name != "nt":
        import resource

        value = resource.getrusage(resource.RUSAGE_SELF)
        return {
            "max_rss_kib": value.ru_maxrss / 1024
            if sys.platform == "darwin"
            else value.ru_maxrss,
            "cpu_user_seconds": value.ru_utime,
            "cpu_system_seconds": value.ru_stime,
        }
    import ctypes as c
    from ctypes import wintypes as w

    class Counters(c.Structure):
        _fields_ = [("cb", w.DWORD), ("faults", w.DWORD)] + [
            (name, c.c_size_t)
            for name in (
                "peak_ws",
                "ws",
                "peak_paged",
                "paged",
                "peak_nonpaged",
                "nonpaged",
                "pagefile",
                "peak_pagefile",
            )
        ]

    kernel = c.WinDLL("kernel32", use_last_error=True)
    memory = Counters()
    memory.cb = c.sizeof(memory)
    memory_fn = kernel.K32GetProcessMemoryInfo
    memory_fn.argtypes = [w.HANDLE, c.c_void_p, w.DWORD]
    memory_fn.restype = w.BOOL
    time_fn = kernel.GetProcessTimes
    time_fn.argtypes = [w.HANDLE] + [c.POINTER(w.FILETIME)] * 4
    time_fn.restype = w.BOOL
    times = [w.FILETIME() for _ in range(4)]
    if not memory_fn(w.HANDLE(-1), c.byref(memory), memory.cb):
        raise c.WinError(c.get_last_error())
    if not time_fn(w.HANDLE(-1), *(c.byref(t) for t in times)):
        raise c.WinError(c.get_last_error())

    def seconds(t):
        return ((t.dwHighDateTime << 32) | t.dwLowDateTime) / 10_000_000

    return {
        "max_rss_kib": memory.peak_ws / 1024,
        "cpu_user_seconds": seconds(times[3]),
        "cpu_system_seconds": seconds(times[2]),
    }
