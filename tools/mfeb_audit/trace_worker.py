"""Instrument the real worker without replacing its solver or verifier."""

import json
import runpy
import sys
import time
from collections import Counter
from pathlib import Path


class Trace:
    def __init__(self, source):
        self.source = str(source.resolve()) + "/"
        self.counts = Counter()

    def profile(self, frame, event, arg):
        if event == "call":
            filename = frame.f_code.co_filename.replace("\\", "/")
            if filename.startswith(self.source.replace("\\", "/")):
                relative = filename[len(self.source):]
                if relative.startswith(("src/building_ai/", "gateway/")):
                    self.counts[(relative, frame.f_code.co_firstlineno, frame.f_code.co_name)] += 1

    def records(self):
        return [{"file": f, "line": line, "function": name, "calls": count}
                for (f, line, name), count in sorted(self.counts.items())]


def main():
    trace_path = Path(sys.argv[1]).resolve()
    sys.argv = ["gateway.plan_worker", *sys.argv[2:]]
    source = Path.cwd()
    sys.path[:0] = [str(source), str(source / "src")]
    trace = Trace(source)
    started = time.monotonic()
    sys.setprofile(trace.profile)
    try:
        runpy.run_module("gateway.plan_worker", run_name="__main__")
    finally:
        sys.setprofile(None)
        peak = None
        if sys.platform.startswith("linux"):
            import resource

            peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        trace_path.write_text(json.dumps({"calls": trace.records(), "elapsed_seconds": time.monotonic() - started,
                                         "peak_rss_kib": peak, "instrumented": True}, indent=2))


if __name__ == "__main__":
    main()
