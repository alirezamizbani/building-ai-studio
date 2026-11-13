"""Publish a comparison of designated column boundaries from two local DXFs."""

import argparse
import json
import sys
from pathlib import Path

from building_ai.drawing.column_crosscheck import compare_column_boundaries

from .dxf_file_job import _read_input


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--architecture-dir", required=True, type=Path)
    parser.add_argument("--architecture-filename", required=True)
    parser.add_argument("--structure-dir", required=True, type=Path)
    parser.add_argument("--structure-filename", required=True)
    parser.add_argument("--settings", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        report = compare_column_boundaries(
            _read_input(args.architecture_dir, args.architecture_filename),
            _read_input(args.structure_dir, args.structure_filename),
            json.loads(args.settings.read_text(encoding="utf-8")),
        )
        payload = json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as error:
        print(f"DXF column comparison failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
