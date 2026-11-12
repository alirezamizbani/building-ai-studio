import json
from decimal import Decimal, localcontext

import pytest
from pydantic import ValidationError

from building_ai.contracts.geometry import Point2D, Point3D


def test_points_accept_integers_decimals_and_numeric_strings():
    assert Point2D(x=1, y="-.25") == Point2D(x=Decimal(1), y=Decimal("-0.25"))
    point = Point3D(x="-1.5", y=Decimal("2.005"), z="+3e-2")
    assert (point.x, point.y, point.z) == (Decimal("-1.5"), Decimal("2.005"), Decimal("0.03"))


@pytest.mark.parametrize(
    "value",
    [1.25, True, False, Decimal("NaN"), Decimal("Infinity"), "-Infinity", "nan", "bad", "1_0"],
)
def test_invalid_coordinates_are_rejected(value):
    with pytest.raises(ValidationError):
        Point2D(x=value, y=0)
    with pytest.raises(ValidationError):
        Point3D(x=0, y=0, z=value)


@pytest.mark.parametrize("payload", ['{"x": 1.0, "y": 0}', '{"x": true, "y": 0}'])
def test_json_does_not_coerce_float_or_boolean(payload):
    with pytest.raises(ValidationError):
        Point2D.model_validate_json(payload)


@pytest.mark.parametrize(("model", "extra"), [(Point2D, {}), (Point3D, {"z": 0})])
def test_points_are_frozen_and_forbid_extras(model, extra):
    point = model(x=0, y=0, **extra)
    with pytest.raises(ValidationError, match="frozen"):
        point.x = Decimal(1)
    with pytest.raises(ValidationError, match="extra"):
        model(x=0, y=0, **extra, frame="unknown")


@pytest.mark.parametrize(("model", "extra"), [(Point2D, {}), (Point3D, {"z": 0})])
def test_point_json_round_trip_preserves_exact_representation(model, extra):
    coordinate = Decimal("12345678901234567890.123456789012345678900")
    with localcontext() as context:
        context.prec = 3
        point = model(x=coordinate, y="-0.00", **extra)
        payload = point.model_dump_json()
        assert json.loads(payload)["x"] == str(coordinate)
        restored = model.model_validate_json(payload)
    assert restored == point
    assert restored.x.as_tuple() == coordinate.as_tuple()
    assert restored.y.as_tuple() == Decimal("-0.00").as_tuple()
