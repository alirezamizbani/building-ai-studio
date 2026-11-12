from decimal import Decimal, localcontext

import pytest
from pydantic import ValidationError

from building_ai.contracts.geometry import (
    BoundingBox2D,
    LineSegment2D,
    Point2D,
    Polygon2D,
    Polyline2D,
)


def _points(*coordinates):
    return tuple(Point2D(x=x, y=y) for x, y in coordinates)


def test_segment_uses_exact_equality():
    start, near = _points((0, 0), ("0.00000000000000000001", 0))
    segment = LineSegment2D(start=start, end=near)
    assert segment.start == start and segment.end == near
    with pytest.raises(ValidationError, match="distinct"):
        LineSegment2D(start=start, end=Point2D(x="0.0", y=0))


def test_polyline_preserves_order_and_accepts_two_points():
    first, second, third = _points((0, 0), (1, 0), (1, 1))
    assert Polyline2D(points=(first, second)).points == (first, second)
    assert Polyline2D(points=[first, third, second]).points == (first, third, second)


def test_polyline_rejects_short_repeated_or_closed_paths():
    first, second, third = _points((0, 0), (1, 0), (1, 1))
    with pytest.raises(ValidationError, match="at least two"):
        Polyline2D(points=(first,))
    with pytest.raises(ValidationError, match="Consecutive"):
        Polyline2D(points=(first, second, second))
    with pytest.raises(ValidationError, match="must be open"):
        Polyline2D(points=(first, second, third, first))


@pytest.mark.parametrize(
    "vertices",
    [
        ((0, 0), (4, 0), (4, 2), (0, 2)),
        ((0, 0), (4, 0), (2, 1), (4, 3), (0, 3)),
        ((0, 0), (0, 2), (4, 2), (4, 0)),
    ],
)
def test_polygon_accepts_rectangular_concave_and_clockwise_rings(vertices):
    points = _points(*vertices)
    assert Polygon2D(vertices=points).vertices == points


def test_polygon_requires_three_distinct_vertices():
    first, second = _points((0, 0), (1, 1))
    with pytest.raises(ValidationError, match="three distinct"):
        Polygon2D(vertices=(first, second))
    with pytest.raises(ValidationError, match="three distinct"):
        Polygon2D(vertices=(first, second, first, second))


def test_polygon_rejects_zero_signed_area():
    with pytest.raises(ValidationError, match="signed area"):
        Polygon2D(vertices=_points((0, 0), (1, 1), (2, 2)))


def test_polygon_rejects_explicit_closure_and_consecutive_repeats():
    first, second, third = _points((0, 0), (1, 0), (0, 1))
    with pytest.raises(ValidationError, match="closing"):
        Polygon2D(vertices=(first, second, third, first))
    with pytest.raises(ValidationError, match="Consecutive"):
        Polygon2D(vertices=(first, second, second, third))


def test_polygon_zero_area_check_is_independent_of_decimal_context():
    vertices = _points(
        ("100000000000000000000", "100000000000000000000"),
        ("100000000000000000000.00001", "100000000000000000000"),
        ("100000000000000000000", "100000000000000000000.00001"),
    )
    with localcontext() as context:
        context.prec = 3
        assert Polygon2D(vertices=vertices).vertices == vertices


def test_structural_validation_can_accept_self_crossing_polygon():
    vertices = _points((0, 0), (4, 4), (0, 4), (3, 0))
    assert Polygon2D(vertices=vertices).vertices == vertices


@pytest.mark.parametrize("maximum", [(2, 2), (0, 2), (2, 0), (0, 0)])
def test_bounding_box_accepts_ordered_and_degenerate_bounds(maximum):
    minimum, upper = _points((0, 0), maximum)
    box = BoundingBox2D(min_point=minimum, max_point=upper)
    assert box.min_point == minimum and box.max_point == upper


@pytest.mark.parametrize("maximum", [(-1, 1), (1, -1)])
def test_bounding_box_rejects_reversed_axis(maximum):
    minimum, upper = _points((0, 0), maximum)
    with pytest.raises(ValidationError, match="minimum"):
        BoundingBox2D(min_point=minimum, max_point=upper)


@pytest.mark.parametrize(
    ("model", "field"),
    [
        (LineSegment2D, "end"),
        (Polyline2D, "points"),
        (Polygon2D, "vertices"),
        (BoundingBox2D, "max_point"),
    ],
)
def test_shape_round_trip_preserves_coordinates_and_is_frozen(model, field):
    precise = Decimal("0.123456789012345678901234567890")
    first, second, third = _points((0, 0), (precise, 0), (0, 1))
    values = {
        LineSegment2D: {"start": first, "end": second},
        Polyline2D: {"points": (first, second, third)},
        Polygon2D: {"vertices": (first, second, third)},
        BoundingBox2D: {"min_point": first, "max_point": second},
    }
    shape = model(**values[model])
    payload = shape.model_dump_json()
    restored = model.model_validate_json(payload)
    assert restored == shape
    assert str(precise) in payload
    with pytest.raises(ValidationError, match="frozen"):
        setattr(restored, field, None)
    with pytest.raises(ValidationError, match="extra"):
        model(**values[model], tolerance=0)
