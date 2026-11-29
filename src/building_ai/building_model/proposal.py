"""Versioned research proposal in section 05; never an accepted BuildingPlan.

Reuse canonical Space/Boundary and SI primitives. Missing site/brief/access semantics
remain explicit rather than inventing a rectangular site or a circulation room.
"""

from typing import Literal, Self

from pydantic import Field, model_validator

from building_ai.contracts.geometry import LineSegment2D

from .brief import FrozenModel, Measure
from .plan import Space


class ProposalWall(FrozenModel):
    source_id: str
    line: LineSegment2D
    owner_ids: tuple[str, ...]
    thickness_m: Measure = Field(gt=0)
    height_m: Measure = Field(gt=0)


class ProposalOpening(FrozenModel):
    source_id: str
    kind: Literal["door", "front_door", "window"]
    wall_id: str
    line: LineSegment2D
    owner_id: str
    target_id: str | None
    width_m: Measure = Field(gt=0)
    height_m: Measure = Field(gt=0)
    sill_m: Measure = Field(ge=0)


class ArchitecturalProposal(FrozenModel):
    proposal_version: Literal["architecture-proposal-01.0"] = (
        "architecture-proposal-01.0"
    )
    engine: Literal["text2floorplan"] = "text2floorplan"
    units: Literal["m"] = "m"
    coordinate_transform: Literal["x=raw_x*scale;y=-raw_y*scale"]
    metres_per_source_unit: Measure = Field(gt=0)
    source_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    spaces: tuple[Space, ...] = Field(min_length=1, max_length=100)
    walls: tuple[ProposalWall, ...] = Field(min_length=1, max_length=1000)
    openings: tuple[ProposalOpening, ...] = Field(max_length=1000)
    gaps: tuple[str, ...]
    acceptance: Literal["RESEARCH_ONLY_NOT_BUILDING_PLAN"] = (
        "RESEARCH_ONLY_NOT_BUILDING_PLAN"
    )

    @model_validator(mode="after")
    def bounded_geometry(self) -> Self:
        points = []
        for space in self.spaces:
            if len(space.boundary.polygon.vertices) > 1000:
                raise ValueError("Proposal polygon has too many vertices")
            points.extend(space.boundary.polygon.vertices)
        for item in (*self.walls, *self.openings):
            points.extend((item.line.start, item.line.end))
        if any(p.x.copy_abs() > 100000 or p.y.copy_abs() > 100000 for p in points):
            raise ValueError("Proposal coordinates exceed bounded import extent")
        return self
