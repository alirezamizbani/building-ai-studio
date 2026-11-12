"""Smoke tests for the installed package."""

import os
import subprocess
import sys
import tomllib
from importlib.metadata import version
from pathlib import Path


def test_installed_package_is_importable():
    import building_ai

    assert building_ai.__name__ == "building_ai"


def test_package_version_matches_metadata_and_project():
    import building_ai

    project_file = Path(__file__).resolve().parents[1] / "pyproject.toml"
    with project_file.open("rb") as stream:
        project_version = tomllib.load(stream)["project"]["version"]

    assert building_ai.__version__ == version("building-ai-studio") == project_version


def test_import_without_credentials_or_network(tmp_path):
    check_import = """
import sys

def reject_network(event, args):
    if event.startswith("socket."):
        raise AssertionError(f"Unexpected network access during import: {event}")

sys.addaudithook(reject_network)
import building_ai
assert building_ai.__version__
"""
    clean_env = {"HOME": str(tmp_path), "USERPROFILE": str(tmp_path)}
    if os.name == "nt":
        clean_env["SystemRoot"] = os.environ["SystemRoot"]

    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", check_import],
        cwd=tmp_path,
        check=False,
        env=clean_env,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
