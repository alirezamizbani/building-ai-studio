"""Bounded same-brief geometry edit of one full internal room divider.

Preserve canonical identities and untouched geometry. No free-form polygon,
structural-wall or corridor edits are inferred from this profile.
"""
from decimal import Decimal
from typing import Annotated

from pydantic import Field

from building_ai.building_model.brief import FrozenModel, Measure
from building_ai.building_model.history import ChangeSet
from building_ai.building_model.plan import BuildingPlan, rectangle, stable_id
from building_ai.verification.plan_check import rectangular_bounds, verify_plan

from .portal_repair import _candidate_opening


class DividerMove(FrozenModel):
    parent_digest: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    wall_id: str
    delta_m: Annotated[Measure, Field(ge=-2, le=2)]


def editable_dividers(model):
    """Derive exact full-span contacts; adjacency is not a door relation."""
    rooms = [(s, rectangular_bounds(s.boundary)) for s in model.floor.spaces
             if s.role != "circulation"]
    result = []
    for wall in model.floor.walls:
        bounds = rectangular_bounds(wall)
        if bounds is None:
            continue
        x0, y0, x1, y1 = bounds
        for axis in (0, 1):
            other = 1-axis
            low = [s for s, b in rooms if b is not None and b[axis+2] == bounds[axis]
                   and b[other] == bounds[other] and b[other+2] == bounds[other+2]]
            high = [s for s, b in rooms if b is not None and b[axis] == bounds[axis+2]
                    and b[other] == bounds[other] and b[other+2] == bounds[other+2]]
            if len(low) == len(high) == 1 and low[0] != high[0]:
                result.append({"wall_id": wall.element.element_id, "axis": "x" if axis == 0 else "y",
                               "low_space_id": low[0].element.element_id,
                               "high_space_id": high[0].element.element_id,
                               "low_role": low[0].role, "high_role": high[0].role})
    return result


def move_divider(parent, brief, command: DividerMove):
    """Return (validated child or None, evidence); never mutate the parent."""
    if parent.digest() != command.parent_digest:
        raise ValueError("Stale parent model digest")
    if verify_plan(parent, brief)["status"] != "GEOMETRY_PASS":
        raise ValueError("Parent geometry not accepted under original brief")
    match = next((w for w in editable_dividers(parent) if w["wall_id"] == command.wall_id), None)
    if match is None:
        raise ValueError("Wall is not an editable full room divider")
    delta = command.delta_m
    if not delta or delta % brief.grid_m:
        raise ValueError("Move must be nonzero and aligned to the original grid")
    axis = 0 if match["axis"] == "x" else 1
    other = 1-axis
    affected = {match["low_space_id"], match["high_space_id"]}
    evidence = {"status": "REJECTED", "command": command.model_dump(mode="json"),
                "parent_digest": parent.digest(), "affected_spaces": sorted(affected),
                "problem_hash": parent.brief_sha256, "issues": []}

    def changed_boundary(boundary, indexes):
        b = list(rectangular_bounds(boundary))
        for index in indexes:
            b[index] += delta
        if b[0] >= b[2] or b[1] >= b[3]:
            raise ValueError("Move collapses a rectangle")
        return boundary.model_copy(update={"polygon": rectangle(*b)})

    try:
        spaces = tuple(
            s.model_copy(update={"boundary": changed_boundary(s.boundary, [axis+2])})
            if s.element.element_id == match["low_space_id"] else
            s.model_copy(update={"boundary": changed_boundary(s.boundary, [axis])})
            if s.element.element_id == match["high_space_id"] else s
            for s in parent.floor.spaces
        )
        walls = tuple(changed_boundary(w, [axis, axis+2]) if w.element.element_id == command.wall_id else w
                      for w in parent.floor.walls)
        by_id = {s.element.element_id: rectangular_bounds(s.boundary) for s in spaces}
        adjacencies = []
        for adj in parent.floor.adjacencies:
            ends = {adj.relation.source_element_id, adj.relation.target_element_id}
            if not ends & affected:
                adjacencies.append(adj)
                continue
            a, b = (by_id[k] for k in (adj.relation.source_element_id, adj.relation.target_element_id))
            bounds = list(rectangular_bounds(adj.interface))
            # The existing spine interface is perpendicular to the divider.
            bounds[axis], bounds[axis+2] = max(a[axis], b[axis]), min(a[axis+2], b[axis+2])
            if bounds[axis] >= bounds[axis+2] or bounds[other] >= bounds[other+2]:
                raise ValueError("Move removes a required interface")
            adjacencies.append(adj.model_copy(update={"interface": adj.interface.model_copy(
                update={"polygon": rectangle(*bounds)})}))
        accesses = []
        for access in parent.floor.accesses:
            ends = {access.relation.source_element_id, access.relation.target_element_id}
            if access.exterior or not ends & affected:
                accesses.append(access)
                continue
            polygon = _candidate_opening(access, by_id, brief)
            if polygon is None:
                raise ValueError("Move cannot preserve a required opening")
            accesses.append(access.model_copy(update={"opening": access.opening.model_copy(
                update={"polygon": polygon})}))
        child = parent.model_copy(update={
            "floor": parent.floor.model_copy(update={"spaces": spaces, "walls": walls,
                        "adjacencies": tuple(adjacencies), "accesses": tuple(accesses)}),
            "design_version": parent.design_version.model_copy(update={
                "version_id": stable_id(parent.project.project_id, "divider_move",
                                        parent.digest()+":"+command.wall_id+":"+str(delta.normalize())),
                "parent_version_id": parent.design_version.version_id,
            }),
        })
        child = BuildingPlan.model_validate_json(child.model_dump_json())
    except (ValueError, TypeError) as error:
        evidence["issues"] = [{"code": "EDIT_PROFILE_LIMIT", "message": str(error)}]
        return None, evidence
    checked = verify_plan(child, brief)
    evidence["issues"] = checked["issues"]
    if checked["status"] != "GEOMETRY_PASS":
        return None, evidence
    changes = ChangeSet.between(parent, child)
    evidence.update(status="GEOMETRY_PASS", child_digest=child.digest(),
                    changed_fields=len(changes.differences),
                    affected_wall=command.wall_id,
                    delta_m=str(Decimal(delta)))
    return child, evidence
