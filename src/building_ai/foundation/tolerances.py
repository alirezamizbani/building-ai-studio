"""Exact comparisons of finite SI inputs under explicit tolerances."""

from collections.abc import Sequence
from fractions import Fraction

from .units import _PI, _SI_UNITS, _finite_decimal, _Number

_TAU = 2 * Fraction(_PI)


def _nonnegative(value: _Number, name: str) -> Fraction:
    number = _finite_decimal(value, name)
    if number < 0:
        raise ValueError(f"{name} must be nonnegative")
    return Fraction(number)


def is_close(
    a: _Number,
    b: _Number,
    *,
    unit: str,
    abs_tol: _Number = 0,
    rel_tol: _Number = 0,
) -> bool:
    """Compare scalars in the explicitly declared common SI unit."""
    if not isinstance(unit, str):
        raise TypeError("Common SI unit must be a string")
    if unit not in _SI_UNITS:
        raise ValueError(f"Expected a supported common SI unit, got {unit!r}")
    first = Fraction(_finite_decimal(a, "First value"))
    second = Fraction(_finite_decimal(b, "Second value"))
    absolute = _nonnegative(abs_tol, "Absolute tolerance")
    relative = _nonnegative(rel_tol, "Relative tolerance")
    return abs(first - second) <= max(absolute, relative * max(abs(first), abs(second)))


def points_are_close(
    a: Sequence[_Number],
    b: Sequence[_Number],
    *,
    abs_tol: _Number = 0,
) -> bool:
    """Compare 2D or 3D coordinates by Euclidean distance in metres."""
    if len(a) not in (2, 3) or len(a) != len(b):
        raise ValueError("Expected two points of the same dimension (2D or 3D)")
    tolerance = _nonnegative(abs_tol, "Distance tolerance")
    squared_distance = sum(
        (
            Fraction(_finite_decimal(first, "Coordinate"))
            - Fraction(_finite_decimal(second, "Coordinate"))
        ) ** 2
        for first, second in zip(a, b, strict=True)
    )
    return squared_distance <= tolerance**2


def angles_are_close(a: _Number, b: _Number, *, abs_tol: _Number = 0) -> bool:
    """Compare directed angles by their shortest wrapped separation in radians."""
    first = Fraction(_finite_decimal(a, "First angle"))
    second = Fraction(_finite_decimal(b, "Second angle"))
    tolerance = _nonnegative(abs_tol, "Angular tolerance")
    remainder = (first - second) % _TAU
    return min(remainder, _TAU - remainder) <= tolerance
