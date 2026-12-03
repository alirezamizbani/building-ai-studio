"""Gateway-side independent readback for the existing bounded detailed plan.

The worker proposes files; this gate recomputes geometry, CAD and report
bindings against the original submitted brief before the UI can see a plan.
It is not a full architectural or regulatory verifier.
"""

import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from building_ai.building_model.brief import PlanBrief
from building_ai.building_model.plan import BuildingPlan
from building_ai.exporters.plan_files import write_svg
from building_ai.verification.plan_check import verify_plan
from building_ai.verification.plan_compare import compare_options, review_layouts
from building_ai.verification.plan_dxf import verify_dxf
from building_ai.verification.verdict_adapter import validate_verdict_bundle


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_plan_publication(root: Path, result, brief: PlanBrief):
    """Fail closed on mismatched accepted models, evidence or display artifacts."""
    # Import the existing deterministic policy, not the solver's result.
    from building_ai.design.layout_strategy import select_layout_strategy

    expected_child = None
    if result.get("mission") in {"DIVIDER-EDIT-01", "ROOM-SWAP-01", "EDIT-SEQUENCE-01"}:
        from building_ai.design.edit_sequence import EditSequence, replay_sequence
        from building_ai.design.room_swap import RoomSwap, swap_rooms
        from building_ai.design.wall_edit import DividerMove, move_divider
        from building_ai.design.wall_edit_job import edit_strategy

        parent = BuildingPlan.model_validate_json((root / "edit-parent.json").read_bytes())
        evidence = _read(root / "edit-evidence.json")
        is_swap = result["mission"] == "ROOM-SWAP-01"
        sequence = result["mission"] == "EDIT-SEQUENCE-01"
        command_type = EditSequence if sequence else RoomSwap if is_swap else DividerMove
        operation = replay_sequence if sequence else swap_rooms if is_swap else move_divider
        expected_child, expected_evidence = operation(
            parent, brief, command_type.model_validate(evidence["command"])
        )
        if expected_child is None or expected_evidence != evidence or result.get("edit") != evidence:
            raise ValueError("Divider edit replay or lineage mismatch")
        strategy = edit_strategy(parent, room_swap=is_swap, sequence=sequence)
    else:
        if result.get("mission") != "MVP-PLAN-01":
            raise ValueError("Unsupported plan publication profile")
        strategy = select_layout_strategy(brief)
    if (
        PlanBrief.model_validate(_read(root / "brief.json")) != brief
        or result.get("strategy") != strategy
        or result.get("acceptance_demo") is not False
        or result.get("undo_acceptance") != "DEFERRED"
        or result.get("regulatory_approval") is not False
        or result.get("professional_architectural_quality_approval") is not False
    ):
        raise ValueError("Plan publication scope or original brief mismatch")
    if any((root / name).exists() for name in ("diff.json", "version-2", "undo-restored")):
        raise ValueError("Unexpected revision artifact in normal plan generation")
    records = result["options"]
    families = strategy["families"]
    if (
        len(records) != len(families)
        or [record["option"] for record in records] != list(range(1, len(families) + 1))
        or [record["family"] for record in records] != families
        or any(type(record["accepted"]) is not bool for record in records)
    ):
        raise ValueError("Plan attempt matrix mismatch")
    accepted = []
    digests = set()
    with TemporaryDirectory(prefix="plan-readback-") as name:
        preview = Path(name) / "expected.svg"
        for record in records:
            if not record["accepted"]:
                continue
            folder = root / f"option-{record['option']}"
            model = BuildingPlan.model_validate_json((folder / "model.json").read_bytes())
            if expected_child is not None and model != expected_child:
                raise ValueError("Edited geometry differs from replayed operation")
            if model.family != record["family"] or model.digest() in digests:
                raise ValueError("Plan family or model identity mismatch")
            geometry = verify_plan(model, brief)
            cad = verify_dxf(model, folder / "plan.dxf")
            if (
                geometry["status"] != "GEOMETRY_PASS"
                or cad["status"] != "DXF_PASS"
                or geometry != _read(folder / "validation.json")
                or cad != _read(folder / "dxf-validation.json")
                or validate_verdict_bundle(record["verdict_bundle"], model, brief, folder, geometry, cad) != "PASS"
            ):
                raise ValueError("Plan failed independent publication readback")
            if record["verification"] != {
                "status": geometry["status"],
                "model_digest": model.digest(),
                "problem_hash": strategy["problem_hash"],
                "version_id": model.design_version.version_id,
                "issues": geometry["issues"],
                "dxf_errors": cad["errors"],
            }:
                raise ValueError("Plan verification subject mismatch")
            if _read(folder / "areas-access.json") != {
                "areas": geometry["areas"],
                "accesses": geometry["accesses"],
                "adjacencies": geometry["adjacencies"],
                "model_digest": model.digest(),
            }:
                raise ValueError("Plan schedule differs from independent readback")
            write_svg(model, preview)
            if preview.read_bytes() != (folder / "plan.svg").read_bytes():
                raise ValueError("Plan preview differs from verified canonical model")
            accepted.append(model)
            digests.add(model.digest())
    if expected_child is not None and accepted != [expected_child]:
        raise ValueError("Edited candidate is not the independently replayed child")
    if type(result["accepted_plan_count"]) is not int or result["accepted_plan_count"] != len(accepted):
        raise ValueError("Plan accepted count mismatch")
    if bool(accepted) != (result["status"] == "LOCAL_GEOMETRY_PASS"):
        raise ValueError("Plan mission result mismatch")
    comparison = compare_options(accepted, brief)
    comparison["quality_review"] = review_layouts(accepted, brief)
    if (
        _read(root / "comparison.json") != comparison
        or result["three_options_acceptance"] != comparison["three_options_acceptance"]
        or result["diversity_pairs"] != comparison["pairs"]
        or result["quality_review"] != comparison["quality_review"]
    ):
        raise ValueError("Plan comparison evidence mismatch")
    return {
        "status": "PASS",
        "scope": "accepted_geometry_dxf_preview_and_comparison_only",
        "problem_hash": hashlib.sha256(brief.model_dump_json().encode()).hexdigest(),
        "accepted_count": len(accepted),
        "professional_architectural_approval": False,
    }
