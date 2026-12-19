"""Shared typed read model for qualified spatial geometry, not a solver replacement."""
import hashlib
import json
from decimal import Decimal
from typing import Annotated, Literal, Self
from uuid import NAMESPACE_URL, uuid5

from pydantic import Field, model_validator

from building_ai.contracts.geometry import Polygon2D

from .brief import FrozenModel, Measure
from .plan import rectangle


class SpatialNode(FrozenModel):
    node_id: str
    parent_id: str
    source_key: str
    kind: Literal["space", "reserve", "core"]
    label: str
    polygon: Polygon2D


class PhysicalNode(FrozenModel):
    node_id: str
    parent_id: str
    kind: Literal["wall", "opening", "interface"]
    polygon: Polygon2D


class SpatialRelation(FrozenModel):
    relation_id: str
    kind: Literal["access", "adjacency"]
    source_id: str
    target_id: str
    geometry_id: str


class SpatialLevel(FrozenModel):
    node_id: str
    parent_id: str
    level: int
    elevation_m: Measure | None = None
    boundary: Polygon2D
    spaces: tuple[SpatialNode, ...]
    physical_elements: tuple[PhysicalNode, ...] = ()
    relations: tuple[SpatialRelation, ...] = ()


class ParentPlacement(FrozenModel):
    """Exact translation into one accepted parent snapshot, not world georeferencing."""

    parent_source_digest: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    parent_problem_hash: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    parent_root_id: str
    parent_level_id: str
    parent_level: Annotated[int, Field(ge=1)]
    parent_zone_id: str
    origin_x_m: Measure
    origin_y_m: Measure


class SpatialSnapshot(FrozenModel):
    schema_version: Literal[1] = 1
    units: Literal["m"] = "m"
    frame: Literal["LOCAL_XY_Z_UP"] = "LOCAL_XY_Z_UP"
    root_id: str
    root_kind: Literal["site", "envelope", "child_envelope"]
    source_digest: str
    problem_hash: str
    scope: Literal["detailed_single_floor", "rectangular_zoning", "child_rectangular_zoning"]
    boundary: Polygon2D
    levels: tuple[SpatialLevel, ...]
    parent_zone_id: str | None = None
    parent_placement: ParentPlacement | None = None

    @model_validator(mode="after")
    def identities(self) -> Self:
        ids = {self.root_id}
        levels = set()
        for level in self.levels:
            if level.parent_id != self.root_id or level.node_id in ids or level.level in levels:
                raise ValueError("Invalid level identity or parent")
            ids.add(level.node_id)
            levels.add(level.level)
            for space in level.spaces:
                if space.parent_id != level.node_id or space.node_id in ids:
                    raise ValueError("Invalid space identity or parent")
                ids.add(space.node_id)
            for element in level.physical_elements:
                if element.parent_id != level.node_id or element.node_id in ids:
                    raise ValueError("Invalid physical element identity or parent")
                ids.add(element.node_id)
            endpoints = {self.root_id, *(s.node_id for s in level.spaces)}
            geometry = {e.node_id: e.kind for e in level.physical_elements}
            for relation in level.relations:
                if (relation.relation_id in ids or relation.source_id not in endpoints
                        or relation.target_id not in endpoints
                        or geometry.get(relation.geometry_id) != (
                            "opening" if relation.kind == "access" else "interface")):
                    raise ValueError("Invalid spatial relation or geometry reference")
                ids.add(relation.relation_id)
        if self.root_kind == "child_envelope" and self.parent_zone_id is None:
            raise ValueError("Child requires parent identity")
        if self.parent_placement is not None and (
            self.root_kind != "child_envelope"
            or self.parent_placement.parent_zone_id != self.parent_zone_id
        ):
            raise ValueError("Placement requires matching child and parent identities")
        return self


def _id(scope, key):
    return str(uuid5(NAMESPACE_URL, f"building-ai:spatial:{scope}:{key}"))


def project_plan(model):
    """Preserve existing canonical element IDs and exact physical space boundaries."""
    root = model.project.site.site_id
    floor = model.floor
    return SpatialSnapshot(
        root_id=root, root_kind="site", source_digest=model.digest(), problem_hash=model.brief_sha256,
        scope="detailed_single_floor", boundary=model.site_boundary.polygon,
        levels=(SpatialLevel(node_id=floor.element.element_id, parent_id=root, level=1,
                             elevation_m=floor.elevation_m, boundary=floor.boundary.polygon,
                             spaces=tuple(SpatialNode(node_id=s.element.element_id, parent_id=floor.element.element_id,
                                                      source_key=s.role, kind="space", label=s.label,
                                                      polygon=s.boundary.polygon) for s in floor.spaces),
                             physical_elements=tuple(
                                 PhysicalNode(node_id=b.element.element_id, parent_id=floor.element.element_id,
                                              kind=kind, polygon=b.polygon)
                                 for kind, b in [
                                     *(("wall", w) for w in floor.walls),
                                     *(("opening", a.opening) for a in floor.accesses),
                                     *(("interface", a.interface) for a in floor.adjacencies),
                                 ]),
                             relations=tuple(
                                 SpatialRelation(relation_id=a.relation.relation_id, kind=kind,
                                                 source_id=a.relation.source_element_id,
                                                 target_id=a.relation.target_element_id,
                                                 geometry_id=b.element.element_id)
                                 for kind, a, b in [
                                     *(("access", a, a.opening) for a in floor.accesses),
                                     *(("adjacency", a, a.interface) for a in floor.adjacencies),
                                 ])),),
    )


def project_zoning(program, candidate, *, identity_scope=None, parent_zone_id=None,
                   parent_placement=None):
    """Local metric frame; unknown elevations remain unknown. Identity scoped to P and parent."""
    if candidate["status"] != "ZONING_PASS":
        raise ValueError("Cannot project unaccepted zoning")
    envelope = candidate["envelope"]
    boundary = rectangle(0, 0, Decimal(envelope["width_m"]), Decimal(envelope["length_m"]))
    if parent_zone_id is not None and parent_placement is None:
        raise ValueError("New child projection requires exact parent placement")
    if parent_placement is not None and parent_placement.parent_zone_id != parent_zone_id:
        raise ValueError("Child projection parent identity mismatch")
    key = (identity_scope or program.digest()) + ":" + program.digest() + (":" + parent_zone_id if parent_zone_id else "")
    if parent_placement is not None:
        key += ":" + parent_placement.parent_source_digest
    root = _id(key, "root")
    labels = {g.group_id: g.label for g in program.groups}
    levels = []
    for row in candidate["floors"]:
        floor_id = _id(key, f"level:{row['level']}")
        nodes = []
        for z in row["zones"]:
            x, y, w, h = (Decimal(z[k]) / 2 for k in ("x", "y", "w", "h"))
            group = z["group_id"]
            kind = "core" if group == "@core" else "reserve" if group == "@reserve" else "space"
            nodes.append(SpatialNode(node_id=_id(floor_id, z["id"]), parent_id=floor_id,
                                     source_key=z["id"], kind=kind,
                                     label=labels.get(group, kind), polygon=rectangle(x, y, x+w, y+h)))
        levels.append(SpatialLevel(node_id=floor_id, parent_id=root, level=row["level"],
                                   boundary=boundary, spaces=tuple(nodes)))
    digest = hashlib.sha256(json.dumps({"envelope": envelope, "floors": candidate["floors"]},
                                       sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return SpatialSnapshot(root_id=root, root_kind="child_envelope" if parent_zone_id else "envelope",
                           source_digest=digest, problem_hash=program.digest(), boundary=boundary,
                           scope="child_rectangular_zoning" if parent_zone_id else "rectangular_zoning",
                           levels=tuple(levels), parent_zone_id=parent_zone_id, parent_placement=parent_placement)


def bind_child_placement(parent, *, level, zone_id, child_envelope):
    """Derive placement from a server-owned, independently accepted read model.

    Match exact parent rectangle dimensions. Do not accept client coordinates,
    reserve/core regions, or a stale/other candidate as a placement authority.
    """
    if parent.scope != "rectangular_zoning":
        raise ValueError("Parent must be a zoning snapshot")
    floor = next((f for f in parent.levels if f.level == level), None)
    if floor is None:
        raise ValueError("Parent level not found")
    node = next((n for n in floor.spaces if n.node_id == zone_id), None)
    if node is None or node.kind != "space":
        raise ValueError("Parent space not found")
    vertices = node.polygon.vertices
    x0, x1 = min(p.x for p in vertices), max(p.x for p in vertices)
    y0, y1 = min(p.y for p in vertices), max(p.y for p in vertices)
    if len(vertices) != 4 or {(p.x, p.y) for p in vertices} != {
        (x0, y0), (x0, y1), (x1, y0), (x1, y1)
    }:
        raise ValueError("Parent space is outside rectangle profile")
    if (x1 - x0, y1 - y0) != (child_envelope.width_m, child_envelope.length_m):
        raise ValueError("Child envelope differs from parent dimensions")
    return ParentPlacement(
        parent_source_digest=parent.source_digest, parent_problem_hash=parent.problem_hash,
        parent_root_id=parent.root_id, parent_level_id=floor.node_id, parent_level=level,
        parent_zone_id=node.node_id, origin_x_m=x0, origin_y_m=y0,
    )
