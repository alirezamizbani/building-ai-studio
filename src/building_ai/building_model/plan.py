"""Canonical model for MVP-PLAN-01; existing public contracts remain unmodified."""

import hashlib
from decimal import Decimal
from fractions import Fraction
from typing import Literal, Self

from pydantic import field_validator, model_validator

from building_ai.contracts.elements import ElementRecord, RelationRecord
from building_ai.contracts.geometry import Point2D, Polygon2D
from building_ai.contracts.project import ProjectSpec
from building_ai.foundation.identifiers import derive_uuid, normalize_uuid

from .brief import FrozenModel, Measure


def stable_id(project_id: str, kind: str, key: str) -> str:
    return derive_uuid(project_id, kind, key)


def rectangle(x0, y0, x1, y1) -> Polygon2D:
    return Polygon2D(
        vertices=tuple(
            Point2D(x=x, y=y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
        )
    )


def polygon_area(polygon: Polygon2D) -> Decimal:
    vertices = [(Fraction(p.x), Fraction(p.y)) for p in polygon.vertices]
    area = (
        abs(
            sum(
                a * d - c * b
                for (a, b), (c, d) in zip(
                    vertices, vertices[1:] + vertices[:1], strict=True
                )
            )
        )
        / 2
    )
    return Decimal(area.numerator) / Decimal(area.denominator)


class Boundary(FrozenModel):
    element: ElementRecord
    polygon: Polygon2D

    def area_m2(self) -> Decimal:
        return polygon_area(self.polygon)


class Space(FrozenModel):
    element: ElementRecord
    role: str
    label: str
    boundary: Boundary

    def area_m2(self) -> Decimal:
        return self.boundary.area_m2()


class Access(FrozenModel):
    relation: RelationRecord
    opening: Boundary
    clear_width_m: Measure
    exterior: bool = False


class Adjacency(FrozenModel):
    relation: RelationRecord
    interface: Boundary  # Wall strip separating facing clear-space boundaries.


class Floor(FrozenModel):
    element: ElementRecord
    elevation_m: Measure
    boundary: Boundary
    spaces: tuple[Space, ...]
    walls: tuple[Boundary, ...]
    adjacencies: tuple[Adjacency, ...]
    accesses: tuple[Access, ...]


class DesignVersion(FrozenModel):
    version_id: str
    parent_version_id: str | None
    label: str

    @field_validator("version_id", "parent_version_id")
    @classmethod
    def canonical_version(cls, value):
        return normalize_uuid(value) if value is not None else None


class BuildingPlan(FrozenModel):
    units: Literal["m"] = "m"
    coordinate_convention: Literal["LOCAL_XY_Z_UP"] = "LOCAL_XY_Z_UP"
    model_version: Literal["mvp-plan-01.1"] = "mvp-plan-01.1"
    project: ProjectSpec
    site_boundary: Boundary
    floor: Floor
    design_version: DesignVersion
    brief_sha256: str
    family: str
    scope: str = "Concept geometry and explicit brief only; no regulatory or professional approval"

    @model_validator(mode="after")
    def identities_and_references(self) -> Self:
        spaces = self.floor.spaces
        elements = [
            self.floor.element,
            *(s.element for s in spaces),
            self.site_boundary.element,
            self.floor.boundary.element,
            *(s.boundary.element for s in spaces),
            *(w.element for w in self.floor.walls),
            *(a.interface.element for a in self.floor.adjacencies),
            *(a.opening.element for a in self.floor.accesses),
        ]
        ids = [e.element_id for e in elements]
        if len(ids) != len(set(ids)):
            raise ValueError("Model contains duplicate element IDs")
        nodes = {s.element.element_id for s in spaces} | {self.project.site.site_id}
        for s in spaces:
            if s.element.geometry_ref != s.boundary.element.element_id:
                raise ValueError("Space geometry reference is inconsistent")
        relations = [a.relation for a in self.floor.accesses] + [
            a.relation for a in self.floor.adjacencies
        ]
        if len({r.relation_id for r in relations}) != len(relations):
            raise ValueError("Duplicate relation IDs")
        if any(
            r.source_element_id not in nodes or r.target_element_id not in nodes
            for r in relations
        ):
            raise ValueError("Orphan access or adjacency reference")
        if len({s.role for s in spaces}) != len(spaces):
            raise ValueError("Space roles must be unique")
        return self

    def digest(self) -> str:
        return hashlib.sha256(self.model_dump_json().encode()).hexdigest()
