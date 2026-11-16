"""Measure one child invocation using Linux wait accounting, without a GNU time dependency."""

import json
import resource
import subprocess
import sys
import time
from pathlib import Path

start = time.monotonic()
completed = subprocess.run(sys.argv[2:], check=False)
usage = resource.getrusage(resource.RUSAGE_CHILDREN)
Path(sys.argv[1]).write_text(
    json.dumps(
        {
            "elapsed_seconds": time.monotonic() - start,
            "user_seconds": usage.ru_utime,
            "system_seconds": usage.ru_stime,
            "max_rss_kib": usage.ru_maxrss,
            "returncode": completed.returncode,
        },
        indent=2,
    )
    + "\n"
)
raise SystemExit(completed.returncode)
