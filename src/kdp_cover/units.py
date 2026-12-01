"""Inch measurements, with an exact millimetre conversion.

KDP states cover formulas in inches. The millimetre figures in parentheses on
the help pages are rounded (0.125 in is exactly 3.175 mm, which KDP writes as
3.2 mm). Arithmetic in this package stays in inches and converts with
``1 in = 25.4 mm``.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from kdp_cover.errors import KdpInputError

MM_PER_INCH = Decimal("25.4")
CM_PER_INCH = Decimal("2.54")


@dataclass(frozen=True)
class Length:
    """A distance stored in inches."""

    inches: Decimal

    def __post_init__(self) -> None:
        if not isinstance(self.inches, Decimal):
            raise TypeError("Length.inches must be Decimal, not float")

    @property
    def mm(self) -> Decimal:
        return self.inches * MM_PER_INCH

    def __add__(self, other: Length) -> Length:
        return Length(self.inches + other.inches)

    def __sub__(self, other: Length) -> Length:
        return Length(self.inches - other.inches)

    def __mul__(self, factor: int | Decimal) -> Length:
        multiplier = factor if isinstance(factor, Decimal) else Decimal(factor)
        return Length(self.inches * multiplier)

    def __truediv__(self, factor: int | Decimal) -> Length:
        divisor = factor if isinstance(factor, Decimal) else Decimal(factor)
        return Length(self.inches / divisor)


def length_in(value: Decimal | int | str) -> Length:
    return Length(_decimal(value))


def _decimal(value: Decimal | int | str | float) -> Decimal:
    if isinstance(value, bool) or value is None:
        raise KdpInputError(f"expected a number, got {value!r}")
    if isinstance(value, Decimal):
        return value
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, float):
        # str(5.06) is "5.06"; this avoids binary float residue for the
        # one- and two-decimal trim sizes KDP publishes.
        return Decimal(str(value))
    if isinstance(value, str):
        try:
            return Decimal(value.strip())
        except InvalidOperation as exc:
            raise KdpInputError(f"expected a number, got {value!r}") from exc
    raise KdpInputError(f"expected a number, got {value!r}")


def to_inches(value: Decimal | int | str | float, unit: str) -> Decimal:
    """Convert a value in ``in``, ``mm``, or ``cm`` to inches."""
    quantity = _decimal(value)
    normalized = unit.strip().lower()
    if normalized in {"in", "inch", "inches"}:
        return quantity
    if normalized in {"mm", "millimetre", "millimeter", "millimetres", "millimeters"}:
        return quantity / MM_PER_INCH
    if normalized in {"cm", "centimetre", "centimeter", "centimetres", "centimeters"}:
        return quantity / CM_PER_INCH
    raise KdpInputError("unit must be in, mm, or cm")


def format_in(value: Decimal) -> str:
    """Inches for reports: at least 4 decimal places, up to 6.

    Spine factors have 6 decimal places, so a page count times a factor is
    exact at 6 places. Trailing zeros are kept through the fourth place so
    ``9.25`` reads as ``9.2500`` next to ``0.6756``.
    """
    exact = value.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    whole, frac = f"{exact:.6f}".split(".")
    frac = frac.rstrip("0")
    if len(frac) < 4:
        frac = frac.ljust(4, "0")
    return f"{whole}.{frac}"


def format_mm(value: Decimal) -> str:
    """Millimetres for reports, rounded half up to 3 decimal places."""
    return f"{value.quantize(Decimal('0.001'), rounding=ROUND_HALF_UP):.3f}"


def format_number(value: Decimal, places: int = 4) -> str:
    """Fixed decimal places, trailing zeros removed, for names and factors."""
    quant = Decimal("1").scaleb(-places)
    text = f"{value.quantize(quant, rounding=ROUND_HALF_UP):f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def json_number(value: Decimal) -> str:
    """Exact-enough decimal string for JSON (up to 8 places, zeros stripped)."""
    exact = value.quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP)
    text = f"{exact:.8f}".rstrip("0").rstrip(".")
    return "0" if text in {"", "-0"} else text


def to_pixels(length: Length, dpi: int = 300) -> int:
    dots = (length.inches * Decimal(dpi)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(dots)
