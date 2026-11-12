"""Engineering units and explicit Decimal conversions."""

from decimal import MAX_EMAX, MIN_EMIN, ROUND_HALF_EVEN, Context, Decimal, Inexact

_Number = Decimal | int
_PI = Decimal("3.1415926535897932384626433832795028841971693993751")

# Each entry names the reference unit and its scale as a numerator and denominator.
_UNITS = {
    "mm": ("m", Decimal("0.001"), Decimal(1)),
    "cm": ("m", Decimal("0.01"), Decimal(1)),
    "m": ("m", Decimal(1), Decimal(1)),
    "mm²": ("m²", Decimal("0.000001"), Decimal(1)),
    "cm²": ("m²", Decimal("0.0001"), Decimal(1)),
    "m²": ("m²", Decimal(1), Decimal(1)),
    "cm³": ("m³", Decimal("0.000001"), Decimal(1)),
    "m³": ("m³", Decimal(1), Decimal(1)),
    "N": ("N", Decimal(1), Decimal(1)),
    "kN": ("N", Decimal(1000), Decimal(1)),
    "N·m": ("N·m", Decimal(1), Decimal(1)),
    "kN·m": ("N·m", Decimal(1000), Decimal(1)),
    "Pa": ("Pa", Decimal(1), Decimal(1)),
    "kPa": ("Pa", Decimal(1000), Decimal(1)),
    "MPa": ("Pa", Decimal(1000000), Decimal(1)),
    "g": ("kg", Decimal("0.001"), Decimal(1)),
    "kg": ("kg", Decimal(1), Decimal(1)),
    "s": ("s", Decimal(1), Decimal(1)),
    "min": ("s", Decimal(60), Decimal(1)),
    "deg": ("rad", _PI, Decimal(180)),
    "rad": ("rad", Decimal(1), Decimal(1)),
}
_SI_UNITS = frozenset(reference for reference, _, _ in _UNITS.values())


def _finite_decimal(value: _Number, name: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (Decimal, int)):
        raise TypeError(f"{name} must be a Decimal or int")
    number = Decimal(value)
    if not number.is_finite():
        raise ValueError(f"{name} must be finite")
    return number


def _unit(symbol: str) -> tuple[str, Decimal, Decimal]:
    if not isinstance(symbol, str):
        raise TypeError("Unit must be a string")
    try:
        return _UNITS[symbol]
    except KeyError as error:
        raise ValueError(f"Unsupported unit: {symbol!r}") from error


def _digit_count(value: Decimal) -> int:
    return len(value.as_tuple().digits)


def _context(precision: int) -> Context:
    return Context(prec=precision, rounding=ROUND_HALF_EVEN, Emin=MIN_EMIN, Emax=MAX_EMAX)


def convert_unit(value: _Number, from_unit: str, to_unit: str) -> Decimal:
    """Convert between units of the same quantity without rounding exact results."""
    source_si, source_numerator, source_denominator = _unit(from_unit)
    target_si, target_numerator, target_denominator = _unit(to_unit)
    if source_si != target_si:
        raise ValueError(f"Incompatible units: {from_unit!r} and {to_unit!r}")
    number = _finite_decimal(value, "Value")
    if from_unit == to_unit:
        return number

    numerator_digits = sum(map(_digit_count, (number, source_numerator, target_denominator)))
    denominator_digits = sum(map(_digit_count, (source_denominator, target_numerator)))
    # A terminating quotient needs at most this many digits to absorb factors of 2 and 5.
    exact = _context(numerator_digits + 4 * denominator_digits)
    exact.traps[Inexact] = True
    numerator = exact.multiply(exact.multiply(number, source_numerator), target_denominator)
    denominator = exact.multiply(source_denominator, target_numerator)
    try:
        return exact.divide(numerator, denominator)
    except Inexact:
        return _context(50).divide(numerator, denominator)


def to_si(value: _Number, unit: str) -> Decimal:
    """Convert to the registered reference unit for the input quantity."""
    reference, _, _ = _unit(unit)
    return convert_unit(value, unit, reference)
