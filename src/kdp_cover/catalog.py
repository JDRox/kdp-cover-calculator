"""KDP paperback trim sizes and the page-count band for each paper.

Transcribed from Paperback Submission Guidelines, Print Options, and Set Trim
Size, Bleed, and Margins (KDP Help, checked 2026-12-01). Sizes are the inch
values KDP prints. The centimetre column on those pages is rounded and is
kept here only as a comment.

Page bands are ``(minimum, maximum)`` inclusive, or ``None`` when that paper
is not offered at that size.

Two blank cells in the help tables are interpreted as "not offered", because
the surrounding text says so:

* 8.27 x 11.69 in on amazon.com has four numbers under five headings. Color
  Ink Options says standard color is not available at that A4 size. The
  remaining number matches premium color on the third-party checks of the
  same table, and white / cream / groundwood match the neighbouring rows'
  pattern (780 / 730 / 764). Premium color at this size is 24-590 on
  amazon.com.
* The same A4 size on amazon.co.jp lists premium color as 24-780. Standard
  color is blank there as well.

Print Options says "Standard color is currently unavailable for
Amazon.co.jp." The Japan table still prints a 72-600 standard-color column
for the other sizes. This package follows the explicit sentence and marks
standard color as not offered for every Japan trim. The commented tuples
record the column the table prints, so a later change on that page is easy
to apply.

Bands below, in order: white, cream, groundwood, standard color, premium color.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from kdp_cover.constants import (
    CATALOG_EXACT_TOLERANCE_IN,
    CATALOG_MATCH_TOLERANCE_IN,
    CUSTOM_HEIGHT_MAX_IN,
    CUSTOM_HEIGHT_MIN_IN,
    CUSTOM_WIDTH_MAX_IN,
    CUSTOM_WIDTH_MIN_IN,
    LARGE_TRIM_HEIGHT_OVER_IN,
    LARGE_TRIM_WIDTH_OVER_IN,
)
from kdp_cover.errors import KdpInputError
from kdp_cover.papers import Paper

# (min, max) or None when that ink and paper is not offered.
# Evaluated at import, so this cannot use the 3.10 `X | None` syntax.
PageBand = Optional[tuple[int, int]]

_COMMON: tuple[PageBand, ...] = (
    (24, 828),
    (24, 776),
    (24, 812),
    (72, 600),
    (24, 828),
)
# 8.25 x 6 in and 8.25 x 8.25 in.
_EIGHT_QUARTER: tuple[PageBand, ...] = (
    (24, 800),
    (24, 750),
    (24, 784),
    (72, 600),
    (24, 800),
)
# 8.5 x 8.5 in and 8.5 x 11 in.
_EIGHT_HALF: tuple[PageBand, ...] = (
    (24, 590),
    (24, 550),
    (24, 578),
    (72, 600),
    (24, 590),
)
# 8.27 x 11.69 in on amazon.com. Standard color is not offered.
_A4_COM: tuple[PageBand, ...] = (
    (24, 780),
    (24, 730),
    (24, 764),
    None,
    (24, 590),
)
# Japan sizes whose white / cream / groundwood / premium columns match the
# common US band. Standard color is not offered on amazon.co.jp (see module
# docstring). The help table prints (72, 600) in the standard-color column.
_JP_COMMON: tuple[PageBand, ...] = (
    (24, 828),
    (24, 776),
    (24, 812),
    None,
    (24, 828),
)
# 8.27 x 10.12 in on amazon.co.jp. The table prints standard color as
# (72, 600); it is marked not offered because standard color is unavailable
# on that marketplace.
_JP_A4_SHORT: tuple[PageBand, ...] = (
    (24, 780),
    (24, 730),
    (24, 764),
    None,
    (24, 780),
)
# 8.27 x 11.69 in on amazon.co.jp. Premium color is 24-780 here, not the
# 24-590 published for the same trim on amazon.com.
_JP_A4: tuple[PageBand, ...] = (
    (24, 780),
    (24, 730),
    (24, 764),
    None,
    (24, 780),
)

# (marketplace, width in, height in, bands). Centimetre text is KDP's label.
_ROWS: tuple[tuple[str, str, str, tuple[PageBand, ...]], ...] = (
    # amazon.com
    ("com", "5", "8", _COMMON),  # 12.7 x 20.32 cm
    ("com", "5.06", "7.81", _COMMON),  # 12.85 x 19.84 cm
    ("com", "5.25", "8", _COMMON),  # 13.34 x 20.32 cm
    ("com", "5.5", "8.5", _COMMON),  # 13.97 x 21.59 cm
    ("com", "6", "9", _COMMON),  # 15.24 x 22.86 cm
    ("com", "6.14", "9.21", _COMMON),  # 15.6 x 23.39 cm
    ("com", "6.69", "9.61", _COMMON),  # 16.99 x 24.41 cm
    ("com", "7", "10", _COMMON),  # 17.78 x 25.4 cm
    ("com", "7.44", "9.69", _COMMON),  # 18.9 x 24.61 cm
    ("com", "7.5", "9.25", _COMMON),  # 19.05 x 23.5 cm
    ("com", "8", "10", _COMMON),  # 20.32 x 25.4 cm
    ("com", "8.25", "6", _EIGHT_QUARTER),  # 20.96 x 15.24 cm
    ("com", "8.25", "8.25", _EIGHT_QUARTER),  # 20.96 x 20.96 cm
    ("com", "8.5", "8.5", _EIGHT_HALF),  # 21.59 x 21.59 cm
    ("com", "8.5", "11", _EIGHT_HALF),  # 21.59 x 27.94 cm
    ("com", "8.27", "11.69", _A4_COM),  # 21 x 29.7 cm
    # amazon.co.jp
    ("jp", "4.06", "7.17", _JP_COMMON),  # 10.3 x 18.2 cm
    ("jp", "4.13", "6.81", _JP_COMMON),  # 10.5 x 17.3 cm
    ("jp", "4.41", "6.85", _JP_COMMON),  # 11.2 x 17.4 cm
    ("jp", "5", "7.4", _JP_COMMON),  # 12.7 x 18.8 cm
    ("jp", "5.04", "7.17", _JP_COMMON),  # 12.8 x 18.2 cm
    ("jp", "5.83", "8.27", _JP_COMMON),  # 14.8 x 21.0 cm
    ("jp", "5.98", "8.58", _JP_COMMON),  # 15.2 x 21.8 cm
    ("jp", "5.98", "8.94", _JP_COMMON),  # 15.2 x 22.7 cm
    ("jp", "7.17", "10.12", _JP_COMMON),  # 18.2 x 25.7 cm
    ("jp", "7.17", "8.11", _JP_COMMON),  # 18.2 x 20.6 cm
    ("jp", "8.27", "10.12", _JP_A4_SHORT),  # 21.0 x 25.7 cm
    ("jp", "8.27", "11.69", _JP_A4),  # 21.0 x 29.7 cm
)


@dataclass(frozen=True)
class TrimSpec:
    marketplace: str
    width_in: Decimal
    height_in: Decimal
    limits: dict[Paper, PageBand]

    @property
    def name(self) -> str:
        return f"{_trim_number(self.width_in)} x {_trim_number(self.height_in)} in"

    @property
    def large(self) -> bool:
        return is_large_trim(self.width_in, self.height_in)


def _trim_number(value: Decimal) -> str:
    text = f"{value.normalize():f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def _build(row: tuple[str, str, str, tuple[PageBand, ...]]) -> TrimSpec:
    marketplace, width, height, bands = row
    papers = tuple(Paper)
    if len(bands) != len(papers):
        raise RuntimeError(
            f"{width} x {height} has {len(bands)} page bands, expected {len(papers)}"
        )
    limits = dict(zip(papers, bands))
    return TrimSpec(marketplace, Decimal(width), Decimal(height), limits)


TRIMS: tuple[TrimSpec, ...] = tuple(_build(row) for row in _ROWS)


def list_trims(marketplace: str) -> tuple[TrimSpec, ...]:
    return tuple(spec for spec in TRIMS if spec.marketplace == marketplace)


def is_large_trim(width_in: Decimal, height_in: Decimal) -> bool:
    return width_in > LARGE_TRIM_WIDTH_OVER_IN or height_in > LARGE_TRIM_HEIGHT_OVER_IN


def within_custom_range(width_in: Decimal, height_in: Decimal) -> bool:
    return (
        CUSTOM_WIDTH_MIN_IN <= width_in <= CUSTOM_WIDTH_MAX_IN
        and CUSTOM_HEIGHT_MIN_IN <= height_in <= CUSTOM_HEIGHT_MAX_IN
    )


def match_trim(
    width_in: Decimal, height_in: Decimal, marketplace: str
) -> tuple[TrimSpec, Decimal] | None:
    """Return the listed trim within tolerance, and the worse-axis gap.

    The gap is the larger of the width and height differences, in inches.
    """
    found: list[tuple[Decimal, TrimSpec]] = []
    for spec in list_trims(marketplace):
        gap = max(abs(spec.width_in - width_in), abs(spec.height_in - height_in))
        if gap <= CATALOG_MATCH_TOLERANCE_IN:
            found.append((gap, spec))
    if not found:
        return None
    found.sort(key=lambda item: item[0])
    if len(found) > 1 and found[0][0] == found[1][0]:
        raise KdpInputError(
            "that size is equally close to two KDP trims; enter the width and height "
            "KDP prints for the trim you want"
        )
    return found[0][1], found[0][0]


def is_exact_catalog_match(gap_in: Decimal) -> bool:
    return gap_in <= CATALOG_EXACT_TOLERANCE_IN


def published_page_bounds(paper: Paper) -> tuple[int, int]:
    """Lowest minimum and highest maximum KDP publishes for this paper.

    Taken from the trim tables, not from a separate constant, so the table
    stays the only place a band is written down. A custom size uses these as
    a hard outer bound: a count outside them is illegal at every listed trim.
    A count inside them still is not approval for an unlisted size.
    """
    bands = [band for spec in TRIMS if (band := spec.limits[paper]) is not None]
    if not bands:
        raise KdpInputError(f"no published page-count band for {paper.value}")
    return min(band[0] for band in bands), max(band[1] for band in bands)
