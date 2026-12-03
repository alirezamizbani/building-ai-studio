"""Durable, bounded detailed-plan snapshots using the existing study archive.

A snapshot contains the submitted brief, verified deliverables and selected
option. Restore reconstructs those exact files, then re-runs publication.
No arbitrary paths, client-supplied geometry or pickle are accepted.
"""
import base64
import re
from pathlib import Path

from gateway.plan_publication import check_plan_publication

ROOT_FILES = ("brief.json", "run.json", "comparison.json", "undo.json")
OPTION_FILES = ("model.json", "plan.svg", "plan.dxf", "validation.json",
                "dxf-validation.json", "areas-access.json")


def artifact_names(result):
    extra = {"edit-parent.json", "edit-evidence.json"} if result.get("mission") in {"DIVIDER-EDIT-01", "ROOM-SWAP-01", "EDIT-SEQUENCE-01"} else set()
    return set(ROOT_FILES) | extra | {
        f"option-{record['option']}/{name}"
        for record in result["options"] if record["accepted"] is True
        for name in OPTION_FILES
    }


def pack(root, job, brief, selected):
    result = job["result"]
    check_plan_publication(root, result, brief)
    if type(selected) is not int or selected not in {o["option"] for o in job["options"]}:
        raise ValueError("Selected option not accepted")
    files = {}
    for name in sorted(artifact_names(result)):
        data = (root / name).read_bytes()
        files[name] = base64.b64encode(data).decode("ascii")
    return {"schema": 1, "selected": selected, "job": job, "files": files}


def unpack(snapshot, root: Path):
    if snapshot.get("schema") != 1:
        raise ValueError("Unsupported plan snapshot")
    job = snapshot["job"]
    result = job["result"]
    if job["state"] != "COMPLETED" or not re.fullmatch(r"[0-9a-f]{32}", job["id"]):
        raise ValueError("Invalid saved job")
    if any(type(r["option"]) is not int or not 1 <= r["option"] <= 6
           for r in result["options"]):
        raise ValueError("Invalid saved option matrix")
    files = snapshot["files"]
    if set(files) != artifact_names(result):
        raise ValueError("Saved artifact matrix mismatch")
    root.mkdir(parents=True, exist_ok=False)
    for name, encoded in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(base64.b64decode(encoded, validate=True))
    from building_ai.building_model.brief import PlanBrief

    brief = PlanBrief.model_validate_json((root / "brief.json").read_bytes())
    publication = check_plan_publication(root, result, brief)
    selected = snapshot["selected"]
    if type(selected) is not int or selected not in {
        r["option"] for r in result["options"] if r["accepted"] is True
    }:
        raise ValueError("Saved selection not accepted")
    return job, brief, publication, selected
