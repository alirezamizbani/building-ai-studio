"""Reassign two room positions in the qualified single-floor partition.

This changes spatial arrangement, not the corridor graph or wall topology.
Do not swap the entrance room or circulation. Preserve exact original brief,
physical wall layout and all canonical role identities.
"""
from itertools import combinations
from typing import Annotated

from pydantic import Field

from building_ai.building_model.brief import FrozenModel
from building_ai.building_model.history import ChangeSet
from building_ai.building_model.plan import BuildingPlan, stable_id
from building_ai.verification.plan_check import verify_plan


class RoomSwap(FrozenModel):
    parent_digest: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    first_space_id: str
    second_space_id: str


def swappable_rooms(model):
    excluded = {a.relation.target_element_id for a in model.floor.accesses if a.exterior}
    corridor = next(s.element.element_id for s in model.floor.spaces if s.role == "circulation")
    choices = []
    for space in model.floor.spaces:
        sid = space.element.element_id
        if sid == corridor or sid in excluded:
            continue
        expected = {sid, corridor}
        accesses = [a for a in model.floor.accesses if sid in {
            a.relation.source_element_id, a.relation.target_element_id}]
        adjacencies = [a for a in model.floor.adjacencies if sid in {
            a.relation.source_element_id, a.relation.target_element_id}]
        if (len(accesses) == len(adjacencies) == 1
                and not accesses[0].exterior
                and {accesses[0].relation.source_element_id, accesses[0].relation.target_element_id} == expected
                and {adjacencies[0].relation.source_element_id, adjacencies[0].relation.target_element_id} == expected):
            choices.append(sid)
    return [{"first_space_id": a, "second_space_id": b} for a, b in combinations(choices, 2)]


def swap_rooms(parent, brief, command: RoomSwap):
    if parent.digest() != command.parent_digest:
        raise ValueError("Stale parent model digest")
    if verify_plan(parent, brief)["status"] != "GEOMETRY_PASS":
        raise ValueError("Parent geometry not accepted under original brief")
    first, second = command.first_space_id, command.second_space_id
    pair = {first, second}
    if not any({p["first_space_id"], p["second_space_id"]} == pair for p in swappable_rooms(parent)):
        raise ValueError("Room pair is outside the supported arrangement profile")
    alternate = {first: second, second: first}
    spaces_by_id = {s.element.element_id: s for s in parent.floor.spaces}
    spaces = tuple(
        s.model_copy(update={"boundary": s.boundary.model_copy(update={
            "polygon": spaces_by_id[alternate[s.element.element_id]].boundary.polygon})})
        if s.element.element_id in pair else s for s in parent.floor.spaces
    )

    def relocate(records, boundary_key):
        by_room = {}
        for record in records:
            hit = pair & {record.relation.source_element_id, record.relation.target_element_id}
            if hit:
                by_room[next(iter(hit))] = record
        changed = []
        for record in records:
            hit = pair & {record.relation.source_element_id, record.relation.target_element_id}
            if not hit:
                changed.append(record)
                continue
            other = by_room[alternate[next(iter(hit))]]
            boundary = getattr(record, boundary_key)
            updates = {boundary_key: boundary.model_copy(update={
                "polygon": getattr(other, boundary_key).polygon})}
            if boundary_key == "opening":
                updates["clear_width_m"] = other.clear_width_m
            changed.append(record.model_copy(update=updates))
        return tuple(changed)

    child = parent.model_copy(update={
        "floor": parent.floor.model_copy(update={
            "spaces": spaces,
            "accesses": relocate(parent.floor.accesses, "opening"),
            "adjacencies": relocate(parent.floor.adjacencies, "interface"),
        }),
        "design_version": parent.design_version.model_copy(update={
            "version_id": stable_id(parent.project.project_id, "room_swap",
                                    parent.digest() + ":" + ":".join(sorted(pair))),
            "parent_version_id": parent.design_version.version_id,
        }),
    })
    child = BuildingPlan.model_validate_json(child.model_dump_json())
    checked = verify_plan(child, brief)
    evidence = {"status": "REJECTED", "command": command.model_dump(mode="json"),
                "parent_digest": parent.digest(), "affected_spaces": sorted(pair),
                "problem_hash": parent.brief_sha256, "issues": checked["issues"],
                "scope": "room_position_swap_only"}
    if checked["status"] != "GEOMETRY_PASS":
        return None, evidence
    changes = ChangeSet.between(parent, child)
    evidence.update(status="GEOMETRY_PASS", child_digest=child.digest(),
                    changed_fields=len(changes.differences))
    return child, evidence
