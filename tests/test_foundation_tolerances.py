from decimal import Decimal, localcontext

import pytest

from building_ai.foundation.tolerances import (
    angles_are_close,
    is_close,
    points_are_close,
)
from building_ai.foundation.units import to_si


@pytest.mark.parametrize("value", [-2, 0, 2])
def test_zero_tolerance_accepts_only_exact_equality(value):
    assert is_close(value, value, unit="m")
    assert not is_close(value, value + Decimal("0.00001"), unit="m")


@pytest.mark.parametrize(
    ("value", "expected"),
    [(Decimal("0.099"), True), (Decimal("0.1"), True), (Decimal("0.101"), False)],
)
def test_absolute_tolerance_includes_boundary(value, expected):
    assert is_close(0, -value, unit="m²", abs_tol=Decimal("0.1")) is expected


def test_threshold_uses_larger_of_absolute_and_relative():
    assert is_close(-100, -90, unit="Pa", abs_tol=1, rel_tol=Decimal("0.1"))
    assert not is_close(-100, -89, unit="Pa", abs_tol=1, rel_tol=Decimal("0.1"))
    assert is_close(0, 1, unit="Pa", abs_tol=1, rel_tol=Decimal("0.1"))


@pytest.mark.parametrize("invalid", [-1, Decimal("Infinity"), Decimal("NaN")])
def test_invalid_tolerances_are_rejected(invalid):
    with pytest.raises(ValueError, match="Absolute tolerance"):
        is_close(0, 1, unit="m", abs_tol=invalid)
    with pytest.raises(ValueError, match="Relative tolerance"):
        is_close(0, 1, unit="m", rel_tol=invalid)
    with pytest.raises(ValueError, match="Distance tolerance"):
        points_are_close((0, 0), (1, 1), abs_tol=invalid)
    with pytest.raises(ValueError, match="Angular tolerance"):
        angles_are_close(0, 1, abs_tol=invalid)


@pytest.mark.parametrize("invalid", [Decimal("NaN"), Decimal("Infinity"), Decimal("-Infinity")])
def test_nonfinite_inputs_are_rejected(invalid):
    with pytest.raises(ValueError, match="finite"):
        is_close(0, invalid, unit="m")
    with pytest.raises(ValueError, match="finite"):
        points_are_close((0, 0), (1, invalid))
    with pytest.raises(ValueError, match="finite"):
        angles_are_close(invalid, 0)


def test_scalar_requires_a_supported_common_si_unit():
    with pytest.raises(ValueError, match="SI unit"):
        is_close(1, 1, unit="mm")


def test_euclidean_distance_in_two_and_three_dimensions():
    assert points_are_close((0, 0), (3, 4), abs_tol=5)
    assert not points_are_close((0, 0), (3, 4), abs_tol=4)
    assert points_are_close((0, 0, 0), (1, 2, 2), abs_tol=3)
    assert not points_are_close((0, 0, 0), (1, 2, 2), abs_tol=2)


def test_point_dimensions_must_match_and_be_supported():
    with pytest.raises(ValueError, match="same dimension"):
        points_are_close((0, 0), (0, 0, 0))
    with pytest.raises(ValueError, match="same dimension"):
        points_are_close((0,), (0,))


def test_angles_wrap_around_two_pi():
    angle = to_si(Decimal("359.99"), "deg")
    assert angles_are_close(0, to_si(360, "deg"))
    assert angles_are_close(0, angle, abs_tol=Decimal("0.0002"))
    assert angles_are_close(angle, 0, abs_tol=Decimal("0.0002"))
    assert not angles_are_close(0, angle, abs_tol=Decimal("0.0001"))
    assert angles_are_close(0, Decimal("-0.1"), abs_tol=Decimal("0.1"))


def test_comparison_preserves_inputs_and_ignores_ambient_precision():
    first = [Decimal("1.00000001"), Decimal(0)]
    second = [Decimal("1.00000002"), Decimal(0)]
    originals = (first.copy(), second.copy())
    with localcontext() as context:
        context.prec = 3
        assert not points_are_close(first, second)
        assert points_are_close(first, second, abs_tol=Decimal("0.00000001"))
        assert not is_close(first[0], second[0], unit="m")
    assert (first, second) == originals
