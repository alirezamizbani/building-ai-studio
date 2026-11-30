"""Shared typed read model for qualified spatial geometry, not a solver replacement."""
import hashlib
import json
from decimal import Decimal
from typing import Literal, Self
from uuid import NAMESPACE_URL, uuid5

from pydantic import model_validator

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


class SpatialLevel(FrozenModel):
    node_id: str
    parent_id: str
    level: int
    elevation_m: Measure | None = None
    boundary: Polygon2D
    spaces: tuple[SpatialNode, ...]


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
        if self.root_kind == "child_envelope" and self.parent_zone_id is None:
            raise ValueError("Child requires parent identity")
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
                                                      polygon=s.boundary.polygon) for s in floor.spaces)),),
    )


def project_zoning(program, candidate, *, identity_scope=None, parent_zone_id=None):
    """Local metric frame; unknown elevations remain unknown. Identity scoped to P and parent."""
    if candidate["status"] != "ZONING_PASS":
        raise ValueError("Cannot project unaccepted zoning")
    envelope = candidate["envelope"]
    boundary = rectangle(0, 0, Decimal(envelope["width_m"]), Decimal(envelope["length_m"]))
    key = (identity_scope or program.digest()) + ":" + program.digest() + (":" + parent_zone_id if parent_zone_id else "")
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
                           levels=tuple(levels), parent_zone_id=parent_zone_id)
