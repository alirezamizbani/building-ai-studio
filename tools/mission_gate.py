"""Fail-closed PR mission gate. Uses trusted base-branch code on pull_request_target."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

MISSION_LINE = re.compile(r"^Mission-ID:\s*([A-Za-z0-9.-]+)\s*$", re.MULTILINE)


def check_pr(policy: dict[str, Any], event: dict[str, Any], paths: list[str]) -> list[str]:
    """Return violations, without executing untrusted pull-request code."""
    errors: list[str] = []
    pr = event.get("pull_request")
    if not isinstance(pr, dict):
        return ["Missing pull_request payload"]
    lines = MISSION_LINE.findall(pr.get("body") or "")
    if len(lines) != 1:
        return ["PR body must contain exactly one 'Mission-ID: 02.2' style line"]
    mission = lines[0]
    catalog = policy.get("mission_catalog", {})
    if mission not in catalog:
        return [f"Unknown mission {mission!r}"]
    if mission not in policy.get("allowed_missions", []):
        errors.append(f"Mission {mission} is locked; allowed={policy.get('allowed_missions')}")
    record = catalog[mission]
    accepted = set(policy.get("accepted_milestones", []))
    for requirement in record.get("requires", []):
        if requirement not in accepted:
            errors.append(f"Prerequisite not accepted: {requirement}")
    if mission != "GOV-01" and not mission.startswith(policy.get("active_phase", "LOCKED") + "."):
        errors.append(f"Out-of-phase mission {mission}; active={policy.get('active_phase')}")
    if not paths:
        errors.append("No changed paths were verified; refusing to pass")
    allowed = record.get("allowed_paths", [])
    for path in paths:
        if not isinstance(path, str) or path.startswith("/") or ".." in path.split("/"):
            errors.append(f"Unsafe changed path: {path!r}")
        elif not any(path == prefix or (prefix.endswith("/") and path.startswith(prefix)) for prefix in allowed):
            errors.append(f"Path outside mission scope: {path}")
    return errors


def github_changed_paths(event: dict[str, Any]) -> list[str]:
    """Read PR file paths through GitHub REST; never fetch or run PR code."""
    token = os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY")
    number = event.get("number")
    if not token or not repo or not isinstance(number, int):
        raise RuntimeError("Missing GITHUB_TOKEN / GITHUB_REPOSITORY / PR number")
    api = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
    result: list[str] = []
    for page in range(1, 101):
        url = f"{api}/repos/{repo}/pulls/{number}/files?per_page=100&page={page}"
        request = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        with urllib.request.urlopen(request, timeout=20) as response:
            batch = json.load(response)
        if not isinstance(batch, list):
            raise TypeError("Invalid GitHub file listing")
        result.extend(item["filename"] for item in batch)
        if len(batch) < 100:
            return result
    raise RuntimeError("PR has too many changed files for bounded gate")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event", required=True, type=Path)
    parser.add_argument("--policy", default="project-state.json", type=Path)
    parser.add_argument("--paths-json", type=Path, help="Offline test: JSON array of changed paths")
    args = parser.parse_args()
    try:
        event = json.loads(args.event.read_text(encoding="utf-8"))
        policy = json.loads(args.policy.read_text(encoding="utf-8"))
        if args.paths_json:
            paths = json.loads(args.paths_json.read_text(encoding="utf-8"))
        else:
            paths = github_changed_paths(event)
        if not isinstance(paths, list):
            raise TypeError("Changed paths must be a JSON array")
        errors = check_pr(policy, event, paths)
    except (OSError, ValueError, TypeError, KeyError, urllib.error.URLError, RuntimeError) as exc:
        print(f"MISSION_GATE_FAIL: unable to verify: {exc}", file=sys.stderr)
        return 1
    for error in errors:
        print(f"MISSION_GATE_FAIL: {error}", file=sys.stderr)
    if errors:
        return 1
    print("MISSION_GATE_PASS: mission, prerequisites and changed paths permitted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
