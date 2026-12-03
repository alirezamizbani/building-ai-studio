"""Publish one verified divider edit through the existing plan artifact profile."""
from building_ai.design.edit_sequence import EditSequence, replay_sequence
from building_ai.design.plan_job import _publish, write_json
from building_ai.design.room_swap import RoomSwap, swap_rooms
from building_ai.design.wall_edit import move_divider
from building_ai.verification.plan_compare import compare_options, review_layouts
from building_ai.verification.verdict_adapter import build_verdict_bundle


def edit_strategy(parent, *, room_swap=False, sequence=False):
    return {"policy": "EDIT_SEQUENCE" if sequence else "ROOM_SWAP" if room_swap else "DIVIDER_EDIT", "families": [parent.family],
            "problem_hash": parent.brief_sha256, "max_solver_attempts": 0,
            "scope": ("Ordered local edits under the unchanged original brief" if sequence
                      else "Room position swap under the unchanged original brief" if room_swap
                      else "One full internal divider under the unchanged original brief")}


def run_divider_edit(parent, brief, command, root):
    is_swap = isinstance(command, RoomSwap)
    sequence = isinstance(command, EditSequence)
    operation = replay_sequence if sequence else swap_rooms if is_swap else move_divider
    child, evidence = operation(parent, brief, command)
    if child is None:
        return None, evidence
    root.mkdir(parents=True, exist_ok=False)
    write_json(root / "brief.json", brief.model_dump(mode="json"))
    write_json(root / "edit-parent.json", parent.model_dump(mode="json"))
    write_json(root / "edit-evidence.json", evidence)
    passed, geometry, cad = _publish(child, brief, root / "option-1")
    if not passed:
        return None, {**evidence, "status": "BLOCKED_EXPORT"}
    bundle = build_verdict_bundle(child, brief, root / "option-1", geometry, cad)
    if bundle["status"] != "PASS":
        return None, {**evidence, "status": "BLOCKED_EXPORT"}
    comparison = compare_options([child], brief)
    comparison["quality_review"] = review_layouts([child], brief)
    write_json(root / "comparison.json", comparison)
    write_json(root / "undo.json", {"status": "DEFERRED", "reason": "Use saved revision navigation"})
    record = {
        "option": 1, "family": child.family, "accepted": True,
        "solver": {"status": "NOT_RUN", "scope": "Exact local geometric edit"},
        "decision": {"action": "VERIFY_EDIT_SEQUENCE" if sequence else "VERIFY_ROOM_SWAP" if is_swap else "VERIFY_DIVIDER_EDIT", "input_model_digest": parent.digest(),
                     "geometry_verdict": "PASS"},
        "verification": {"status": geometry["status"], "model_digest": child.digest(),
                         "problem_hash": child.brief_sha256,
                         "version_id": child.design_version.version_id,
                         "issues": geometry["issues"], "dxf_errors": cad["errors"]},
        "verdict_bundle": bundle,
    }
    result = {
        "mission": "EDIT-SEQUENCE-01" if sequence else "ROOM-SWAP-01" if is_swap else "DIVIDER-EDIT-01", "status": "LOCAL_GEOMETRY_PASS",
        "accepted_plan_count": 1, "evidence_blocked_count": 0,
        "strategy": edit_strategy(parent, room_swap=is_swap, sequence=sequence), "options": [record],
        "three_options_acceptance": comparison["three_options_acceptance"],
        "diversity_pairs": comparison["pairs"], "quality_review": comparison["quality_review"],
        "undo_acceptance": "DEFERRED", "acceptance_demo": False,
        "regulatory_approval": False, "professional_architectural_quality_approval": False,
        "edit": evidence,
    }
    write_json(root / "run.json", result)
    return result, evidence
