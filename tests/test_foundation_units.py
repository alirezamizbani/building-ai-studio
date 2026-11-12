from decimal import Decimal, localcontext

import pytest

from building_ai.foundation.units import convert_unit, to_si


@pytest.mark.parametrize(
    ("value", "unit", "si_unit", "expected"),
    [
        (1000, "mm", "m", "1"),
        (1, "cm", "m", "0.01"),
        (1, "mm²", "m²", "0.000001"),
        (1, "cm²", "m²", "0.0001"),
        (1, "cm³", "m³", "0.000001"),
        (1, "kN", "N", "1000"),
        (1, "kN·m", "N·m", "1000"),
        (1, "kPa", "Pa", "1000"),
        (1, "MPa", "Pa", "1000000"),
        (1, "g", "kg", "0.001"),
        (1, "min", "s", "60"),
    ],
)
def test_exact_conversions_to_and_from_si(value, unit, si_unit, expected):
    converted = to_si(value, unit)
    assert isinstance(converted, Decimal)
    assert converted == Decimal(expected)
    assert convert_unit(converted, si_unit, unit) == Decimal(value)


def test_exact_conversion_is_independent_of_ambient_precision():
    value = Decimal("12345678901234567890.1234")
    with localcontext() as context:
        context.prec = 4
        assert to_si(value, "mm") == Decimal("12345678901234567.8901234")
        assert convert_unit(value, "m", "m").as_tuple() == value.as_tuple()


def test_repeating_conversion_uses_fifty_significant_digits():
    with localcontext() as context:
        context.prec = 4
        actual = convert_unit(1, "s", "min")
    assert actual == Decimal("0.016666666666666666666666666666666666666666666666667")
    assert len(actual.as_tuple().digits) == 50


def test_angle_conversion_uses_documented_pi():
    pi = Decimal("3.1415926535897932384626433832795028841971693993751")
    assert to_si(180, "deg") == pi
    assert convert_unit(pi, "rad", "deg") == Decimal(180)
    assert to_si(1, "deg") == Decimal("0.017453292519943295769236907684886127134428718885417")


@pytest.mark.parametrize("value", [Decimal("NaN"), Decimal("Infinity"), Decimal("-Infinity")])
def test_nonfinite_values_are_rejected_even_for_identity(value):
    with pytest.raises(ValueError, match="finite"):
        convert_unit(value, "m", "m")


@pytest.mark.parametrize("value", [True, False, 1.25, float("nan"), float("inf")])
def test_float_and_boolean_inputs_are_rejected(value):
    with pytest.raises(TypeError, match="Decimal or int"):
        to_si(value, "m")


def test_unknown_and_incompatible_units_are_rejected():
    with pytest.raises(ValueError, match="Unsupported unit"):
        to_si(1, "")
    with pytest.raises(ValueError, match="Incompatible units"):
        convert_unit(1, "m", "m²")
    with pytest.raises(ValueError, match="Incompatible units"):
        convert_unit(1, "N", "N·m")
