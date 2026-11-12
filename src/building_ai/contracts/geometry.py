"""Immutable local geometry with exact coordinates in metres."""

from decimal import Decimal, InvalidOperation
from fractions import Fraction
from itertools import pairwise
from typing import Annotated, Self

from pydantic import BaseModel, BeforeValidator, ConfigDict, model_validator

from building_ai.foundation.units import to_si

__all__ = [
    "BoundingBox2D",
    "LineSegment2D",
    "Point2D",
    "Point3D",
    "Polygon2D",
    "Polyline2D",
]


def _coordinate_in_metres(value: object) -> Decimal:
    if isinstance(value, Decimal) or (isinstance(value, int) and not isinstance(value, bool)):
        return to_si(value, "m")
    if isinstance(value, str) and value.isascii() and "_" not in value and value == value.strip():
        try:
            return to_si(Decimal(value), "m")
        except InvalidOperation as error:
            raise ValueError("Invalid decimal coordinate") from error
    raise ValueError("Coordinates require a Decimal, integer, or numeric string")


_MetreCoordinate = Annotated[Decimal, BeforeValidator(_coordinate_in_metres)]


class _GeometryModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Point2D(_GeometryModel):
    """A point in the local XY plane."""

    x: _MetreCoordinate
    y: _MetreCoordinate


def _coordinates(point: Point2D) -> tuple[Decimal, Decimal]:
    return point.x, point.y


class Point3D(_GeometryModel):
    """A point in the local XYZ frame."""

    x: _MetreCoordinate
    y: _MetreCoordinate
    z: _MetreCoordinate


class LineSegment2D(_GeometryModel):
    """A segment with distinct endpoints."""

    start: Point2D
    end: Point2D

    @model_validator(mode="after")
    def _validate_endpoints(self) -> Self:
        if _coordinates(self.start) == _coordinates(self.end):
            raise ValueError("Segment endpoints must be distinct")
        return self


class Polyline2D(_GeometryModel):
    """An open sequence of at least two points."""

    points: tuple[Point2D, ...]

    @model_validator(mode="after")
    def _validate_points(self) -> Self:
        coordinates = [_coordinates(point) for point in self.points]
        if len(coordinates) < 2:
            raise ValueError("An open polyline requires at least two points")
        if any(first == second for first, second in pairwise(coordinates)):
            raise ValueError("Consecutive polyline points must be distinct")
        if coordinates[0] == coordinates[-1]:
            raise ValueError("A polyline must be open")
        return self


class Polygon2D(_GeometryModel):
    """An implicitly closed ring with nonzero signed area."""

    vertices: tuple[Point2D, ...]

    @model_validator(mode="after")
    def _validate_ring(self) -> Self:
        coordinates = [_coordinates(point) for point in self.vertices]
        if len(set(coordinates)) < 3:
            raise ValueError("A polygon requires at least three distinct vertices")
        if coordinates[0] == coordinates[-1]:
            raise ValueError("The closing polygon vertex must be implicit")
        if any(first == second for first, second in pairwise(coordinates)):
            raise ValueError("Consecutive polygon vertices must be distinct")

        # Exact rational arithmetic makes the shoelace check independent of Decimal precision.
        ring = [(Fraction(x), Fraction(y)) for x, y in coordinates]
        twice_signed_area = sum(
            x * next_y - next_x * y
            for (x, y), (next_x, next_y) in pairwise([*ring, ring[0]])
        )
        if twice_signed_area == 0:
            raise ValueError("Polygon signed area must be nonzero")
        return self


class BoundingBox2D(_GeometryModel):
    """An axis-aligned box that may have zero width or height."""

    min_point: Point2D
    max_point: Point2D

    @model_validator(mode="after")
    def _validate_bounds(self) -> Self:
        if self.min_point.x > self.max_point.x or self.min_point.y > self.max_point.y:
            raise ValueError("Bounding box minimum must not exceed maximum on either axis")
        return self
