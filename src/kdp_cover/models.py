"""Values returned by a cover calculation."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from kdp_cover.units import Length


class CoverFinish(Enum):
    """Cover lamination. It does not change spine or cover size.

    Print Options: covers are 80 lb white stock with a glossy or matte finish.
    https://kdp.amazon.com/en_US/help/topic/G201834180
    """

    GLOSSY = "glossy"
    MATTE = "matte"

    @property
    def label(self) -> str:
        return "glossy" if self is CoverFinish.GLOSSY else "matte"


class Marketplace(Enum):
    COM = "com"
    JP = "jp"

    @property
    def label(self) -> str:
        if self is Marketplace.COM:
            return "amazon.com"
        return "amazon.co.jp"


class ReadingDirection(Enum):
    """Which side of the wrap is the front cover.

    Create a Paperback Cover: right-to-left books place the front cover to the
    left of the spine and the barcode at the lower left of the back cover.
    """

    LTR = "ltr"
    RTL = "rtl"

    @property
    def label(self) -> str:
        if self is ReadingDirection.LTR:
            return "left to right"
        return "right to left"


@dataclass(frozen=True)
class Rect:
    """A rectangle on the full cover file.

    The origin is the bottom-left corner of the file, including bleed.
    ``x`` increases to the right and ``y`` increases upward.
    """

    x: Length
    y: Length
    width: Length
    height: Length

    @property
    def right(self) -> Length:
        return self.x + self.width

    @property
    def top(self) -> Length:
        return self.y + self.height


@dataclass(frozen=True)
class Notice:
    severity: str
    code: str
    message: str


@dataclass(frozen=True)
class InteriorMargins:
    """Minimum interior margins for a printed page count.

    These apply to the manuscript, not to the cover file.
    """

    page_min: int
    page_max: int
    gutter: Length
    outside: Length
    outside_with_bleed: Length


@dataclass(frozen=True)
class CoverResult:
    page_count_entered: int
    page_count: int
    paper: str
    paper_label: str
    spine_factor_in: Decimal
    #: Millimetres per page as the KDP help page prints them, rounding included.
    spine_factor_mm_as_kdp_writes_it: Decimal
    finish: CoverFinish | None
    marketplace: Marketplace
    reading_direction: ReadingDirection
    trim_width: Length
    trim_height: Length
    trim_name: str | None
    trim_is_catalog: bool
    #: How far the entered size sits from the listed trim, or None if unlisted.
    catalog_gap_in: Decimal | None
    large_trim: bool
    spine: Length
    bleed: Length
    full_width: Length
    full_height: Length
    back_trim: Rect
    spine_trim: Rect
    front_trim: Rect
    back_safe: Rect
    front_safe: Rect
    spine_safe: Rect
    barcode_suggested: Rect
    barcode_minimum: Rect
    spine_text_allowed: bool
    cover_creator_spine_text_allowed: bool
    paper_offered: bool
    page_minimum: int | None
    page_maximum: int | None
    interior_margins: InteriorMargins | None
    pixels_width: int
    pixels_height: int
    notices: tuple[Notice, ...]

    @property
    def page_count_was_rounded_up(self) -> bool:
        return self.page_count != self.page_count_entered

    @property
    def errors(self) -> tuple[Notice, ...]:
        return tuple(notice for notice in self.notices if notice.severity == "error")

    @property
    def warnings(self) -> tuple[Notice, ...]:
        return tuple(notice for notice in self.notices if notice.severity == "warning")

    @property
    def ok(self) -> bool:
        return not self.errors
