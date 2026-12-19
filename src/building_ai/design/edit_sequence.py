"""Atomic ordered local edits within the existing verified plan profile.

The command contains exact operations bound to successive model digests.
Intermediate models are never published as independent jobs.
"""
from typing import Annotated, Literal

from pydantic import Field

from building_ai.building_model.brief import FrozenModel
from building_ai.design.room_swap import RoomSwap, swap_rooms
from building_ai.design.wall_edit import DividerMove, move_divider


class DividerStep(FrozenModel):
    tool: Literal["DIVIDER_MOVE"]
    command: DividerMove


class SwapStep(FrozenModel):
    tool: Literal["ROOM_SWAP"]
    command: RoomSwap


EditStep = Annotated[DividerStep | SwapStep, Field(discriminator="tool")]


class EditSequence(FrozenModel):
    parent_digest: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    steps: Annotated[tuple[EditStep, ...], Field(min_length=2, max_length=3)]


def replay_sequence(parent, brief, command: EditSequence):
    if parent.digest() != command.parent_digest:
        raise ValueError("Stale sequence parent")
    current = parent
    affected = set()
    steps = []
    evidence = {
        "status": "REJECTED",
        "scope": "ordered_local_edits_only",
        "command": command.model_dump(mode="json"),
        "parent_digest": parent.digest(),
        "problem_hash": parent.brief_sha256,
        "affected_spaces": [],
        "steps": steps,
        "issues": [],
    }
    for index, step in enumerate(command.steps, 1):
        if step.command.parent_digest != current.digest():
            raise ValueError("Sequence step parent digest mismatch")
        operation = swap_rooms if isinstance(step, SwapStep) else move_divider
        child, checked = operation(current, brief, step.command)
        steps.append({"index": index, "tool": step.tool, "evidence": checked})
        affected.update(checked["affected_spaces"])
        evidence["affected_spaces"] = sorted(affected)
        if child is None:
            evidence["issues"] = checked["issues"]
            evidence["failed_step"] = index
            return None, evidence
        current = child
    if current.floor == parent.floor:
        evidence["issues"] = [{"code": "SEQUENCE_NO_NET_CHANGE",
                               "message": "All physical changes cancel out"}]
        return None, evidence
    evidence.update(status="GEOMETRY_PASS", child_digest=current.digest())
    return current, evidence
