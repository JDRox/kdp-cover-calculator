"""Turn CLI and library inputs into the enums the calculator uses."""

from __future__ import annotations

import re
from decimal import Decimal

from kdp_cover.errors import KdpInputError
from kdp_cover.models import CoverFinish, Marketplace, ReadingDirection
from kdp_cover.units import to_inches

_TRIM = re.compile(
    r"""
    ^\s*
    (?P<w>\d+(?:\.\d+)?)
    \s*(?P<wu>inches|inch|in|mm|cm|")?
    \s*[xX\u00d7]\s*
    (?P<h>\d+(?:\.\d+)?)
    \s*(?P<hu>inches|inch|in|mm|cm|")?
    \s*$
    """,
    re.VERBOSE,
)

_UNIT_ALIASES = {
    "in": "in",
    "inch": "in",
    "inches": "in",
    '"': "in",
    "mm": "mm",
    "cm": "cm",
}


def require_page_count(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise KdpInputError("page count must be a positive integer")
    if value < 1:
        raise KdpInputError("page count must be a positive integer")
    return value


def printed_page_count(page_count: int) -> int:
    """Even page count KDP prints.

    Paperback Submission Guidelines: KDP calculates the page count from the
    manuscript and rounds up to an even number when it has to.
    """
    if page_count % 2 == 0:
        return page_count
    return page_count + 1


def parse_finish(value: CoverFinish | str | None) -> CoverFinish | None:
    if value is None or value == "":
        return None
    if isinstance(value, CoverFinish):
        return value
    key = value.strip().lower()
    if key in {"glossy", "gloss"}:
        return CoverFinish.GLOSSY
    if key in {"matte", "matt", "mat"}:
        return CoverFinish.MATTE
    raise KdpInputError("cover finish must be glossy or matte")


def parse_marketplace(value: Marketplace | str) -> Marketplace:
    if isinstance(value, Marketplace):
        return value
    key = value.strip().lower().replace("_", "")
    if key in {"com", "us", "amazon.com", "kdp.amazon.com"}:
        return Marketplace.COM
    if key in {"jp", "japan", "co.jp", "amazon.co.jp", "kdp.amazon.co.jp"}:
        return Marketplace.JP
    raise KdpInputError("marketplace must be com or jp")


def parse_direction(value: ReadingDirection | str) -> ReadingDirection:
    if isinstance(value, ReadingDirection):
        return value
    key = value.strip().lower().replace("_", "-")
    if key in {"ltr", "left-to-right", "left to right"}:
        return ReadingDirection.LTR
    if key in {"rtl", "right-to-left", "right to left"}:
        return ReadingDirection.RTL
    raise KdpInputError("reading direction must be ltr or rtl")


def parse_unit(value: str) -> str:
    key = value.strip().lower()
    if key in {"in", "inch", "inches"}:
        return "in"
    if key in {"mm", "millimetre", "millimeter", "millimetres", "millimeters"}:
        return "mm"
    if key in {"cm", "centimetre", "centimeter", "centimetres", "centimeters"}:
        return "cm"
    raise KdpInputError("unit must be in, mm, or cm")


def parse_trim_size(text: str) -> tuple[Decimal, Decimal]:
    """Parse ``6x9``, ``6 x 9 in``, or ``152.4x228.6mm`` into inches."""
    match = _TRIM.match(text)
    if match is None:
        raise KdpInputError(
            f"could not read trim size {text!r}; use a form like 6x9, 6x9in, or 152.4x228.6mm"
        )
    width_unit = match.group("wu")
    height_unit = match.group("hu")
    unit = _one_unit(width_unit, height_unit)
    width = to_inches(match.group("w"), unit)
    height = to_inches(match.group("h"), unit)
    return width, height


def _one_unit(width_unit: str | None, height_unit: str | None) -> str:
    left = _UNIT_ALIASES[width_unit] if width_unit else None
    right = _UNIT_ALIASES[height_unit] if height_unit else None
    if left and right and left != right:
        raise KdpInputError("trim width and height use different units")
    if left:
        return left
    if right:
        return right
    return "in"
