"""FCM: confirmed, use-agnostic floor allocation problem (area only)."""

import hashlib
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from .brief import FrozenModel, Measure

Area = Annotated[Measure, Field(ge=0, le=100000, multiple_of=Decimal("0.01"))]
PositiveArea = Annotated[Area, Field(gt=0)]
FloorIndex = Annotated[int, Field(strict=True, ge=1, le=30)]


class FloorCapacity(FrozenModel):
    level: FloorIndex
    gross_limit_m2: PositiveArea
    reserved_m2: Area

    @model_validator(mode="after")
    def reserve(self) -> Self:
        if self.reserved_m2 >= self.gross_limit_m2:
            raise ValueError("Reserved area must be below gross capacity")
        return self


class SpaceGroup(FrozenModel):
    group_id: Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")]
    label: Annotated[str, Field(min_length=1, max_length=100)]
    count: Annotated[int, Field(strict=True, ge=1, le=500)]
    area_each_m2: PositiveArea
    allowed_levels: tuple[FloorIndex, ...] = ()


class FloorRelation(FrozenModel):
    """Directional group presence or positive-length boundary contact, never access."""

    relation_id: Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")]
    source: str
    target: str
    kind: Literal["REQUIRES_SAME_LEVEL", "SEPARATE_LEVELS", "REQUIRES_ADJACENCY"]


class SpatialProgram(FrozenModel):
    """Explicit area budget; no inferred coverage, regulations or geometric fit."""

    site_area_m2: PositiveArea
    floors: Annotated[tuple[FloorCapacity, ...], Field(min_length=1, max_length=30)]
    groups: Annotated[tuple[SpaceGroup, ...], Field(min_length=1, max_length=40)]
    relations: Annotated[tuple[FloorRelation, ...], Field(max_length=80)] = ()
    gross_total_limit_m2: PositiveArea | None = None
    source_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")] | None = None

    @model_validator(mode="after")
    def consistent(self) -> Self:
        levels = tuple(f.level for f in self.floors)
        if levels != tuple(range(1, len(levels) + 1)):
            raise ValueError("Levels must be ordered consecutive IDs starting at 1")
        if len({g.group_id for g in self.groups}) != len(self.groups):
            raise ValueError("Group IDs must be unique")
        if any(f.gross_limit_m2 > self.site_area_m2 for f in self.floors):
            raise ValueError("Per-floor gross area cannot exceed site in this profile")
        if any(set(g.allowed_levels) - set(levels) or len(set(g.allowed_levels)) != len(g.allowed_levels)
               for g in self.groups):
            raise ValueError("Unknown or repeated allowed level")
        ids = {g.group_id for g in self.groups}
        if len({r.relation_id for r in self.relations}) != len(self.relations):
            raise ValueError("Duplicate relation IDs")
        keys = set()
        for relation in self.relations:
            if relation.source == relation.target or {relation.source, relation.target} - ids:
                raise ValueError("Relation references unknown or identical groups")
            ends = (relation.source, relation.target)
            if relation.kind == "SEPARATE_LEVELS":
                ends = tuple(sorted(ends))
            key = (relation.kind, *ends)
            if key in keys:
                raise ValueError("Duplicate relation")
            keys.add(key)
        if sum(g.count for g in self.groups) > 1000:
            raise ValueError("Maximum 1000 space instances in this profile")
        return self

    def digest(self) -> str:
        return hashlib.sha256(self.model_dump_json().encode()).hexdigest()
