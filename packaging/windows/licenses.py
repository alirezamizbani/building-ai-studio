"""Collect the distribution notices for the bundled runtime."""

import shutil
import sys
from importlib.metadata import distribution
from pathlib import Path

destination = Path(sys.argv[1])
destination.mkdir(exist_ok=True)
python_license = Path(sys.base_prefix) / "LICENSE.txt"
shutil.copyfile(python_license, destination / "CPython.txt")
shutil.copyfile("frontend/cad/dist/NOTICE.txt", destination / "CAD-NOTICE.txt")
for name in (
    "pyinstaller", "ezdxf", "numpy", "fonttools", "pyparsing", "typing-extensions",
    "pydantic", "pydantic-core", "annotated-types", "typing-inspection",
):
    package = distribution(name)
    notices = [
        file for file in package.files or ()
        if file.name.lower().startswith(("license", "copying", "notice"))
        and any(part.endswith(".dist-info") for part in file.parts)
    ]
    if not notices:
        raise RuntimeError(f"Missing license notice for {name}")
    for index, file in enumerate(notices):
        shutil.copyfile(package.locate_file(file), destination / f"{name}-{index}-{file.name}")
