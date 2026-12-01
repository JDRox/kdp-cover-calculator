"""Apply KDP's paperback cover formulas.

Spine width is the printed page count times the per-page factor for the ink
and paper. The printed page count is the count you pass when it is even, and
the next even number when it is odd, because KDP rounds a manuscript up.

    cover width  = 0.125 + trim width + spine + trim width + 0.125
    cover height = 0.125 + trim height + 0.125

Factors, bleed, and the page-count tables live in ``constants`` and
``catalog`` with the help-page citations.
"""

from __future__ import annotations

from decimal import Decimal

from kdp_cover.catalog import (
    is_exact_catalog_match,
    is_large_trim,
    match_trim,
    published_page_bounds,
    within_custom_range,
)
from kdp_cover.constants import (
    BARCODE_CLEARANCE_IN,
    BARCODE_SUGGESTED_HEIGHT_IN,
    BARCODE_SUGGESTED_WIDTH_IN,
    BLEED_IN,
    COVER_CREATOR_SPINE_TEXT_MIN_PAGES,
    CUSTOM_HEIGHT_MAX_IN,
    CUSTOM_HEIGHT_MIN_IN,
    CUSTOM_WIDTH_MAX_IN,
    CUSTOM_WIDTH_MIN_IN,
    INTERIOR_MARGIN_BANDS,
    RECOMMENDED_DPI,
    SPINE_TEXT_MIN_PAGES,
)
from kdp_cover.errors import KdpInputError
from kdp_cover.geometry import build_geometry
from kdp_cover.models import (
    CoverFinish,
    CoverResult,
    InteriorMargins,
    Marketplace,
    Notice,
    ReadingDirection,
)
from kdp_cover.papers import Paper, PaperSpec, resolve_paper
from kdp_cover.parse import (
    parse_direction,
    parse_finish,
    parse_marketplace,
    parse_trim_size,
    parse_unit,
    printed_page_count,
    require_page_count,
)
from kdp_cover.units import Length, format_number, length_in, to_inches, to_pixels


def spine_width(page_count: int, paper: Paper | str) -> Length:
    """Return ``page_count`` times the KDP factor, with no even-page rounding.

    ``calculate`` rounds an odd count up before it uses this, because that is
    the page count KDP prints. Call this when you want the raw product.
    """
    count = require_page_count(page_count)
    spec = resolve_paper(paper)
    return Length(spec.inches_per_page * count)


def calculate(
    page_count: int,
    trim: str | None = None,
    *,
    width: Decimal | int | str | float | None = None,
    height: Decimal | int | str | float | None = None,
    unit: str = "in",
    paper: Paper | str = Paper.WHITE,
    finish: CoverFinish | str | None = None,
    marketplace: Marketplace | str = Marketplace.COM,
    reading_direction: ReadingDirection | str = ReadingDirection.LTR,
) -> CoverResult:
    """Calculate a paperback cover from a page count, trim, and paper.

    Pass either ``trim`` (``"6x9"``, ``"152.4x228.6mm"``) or both ``width``
    and ``height``. Dimensions are inches unless ``unit`` or the trim text
    says ``mm`` or ``cm``.

    The result always includes the cover geometry when the inputs can be
    read. ``result.ok`` is false when KDP would reject the book for its trim,
    paper, or page count. Those cases are notices, not exceptions.
    """
    entered = require_page_count(page_count)
    spec = resolve_paper(paper)
    chosen_finish = parse_finish(finish)
    chosen_market = parse_marketplace(marketplace)
    direction = parse_direction(reading_direction)
    trim_width, trim_height, trim_name, in_catalog, gap = _resolve_trim(
        trim=trim,
        width=width,
        height=height,
        unit=unit,
        marketplace=chosen_market,
    )
    printed = printed_page_count(entered)
    spine = Length(spec.inches_per_page * printed)
    geometry = build_geometry(
        trim_width=trim_width,
        trim_height=trim_height,
        spine=spine,
        reading_direction=direction,
    )
    large = is_large_trim(trim_width.inches, trim_height.inches)
    offered, minimum, maximum = _page_band(
        in_catalog=in_catalog,
        gap=gap,
        width=trim_width.inches,
        height=trim_height.inches,
        marketplace=chosen_market,
        paper=spec,
    )
    notices = _notices(
        entered=entered,
        printed=printed,
        spec=spec,
        trim_width=trim_width.inches,
        trim_height=trim_height.inches,
        trim_label=_trim_label(trim_width.inches, trim_height.inches),
        marketplace=chosen_market,
        in_catalog=in_catalog,
        trim_name=trim_name,
        gap=gap,
        in_range=within_custom_range(trim_width.inches, trim_height.inches),
        offered=offered,
        minimum=minimum,
        maximum=maximum,
        barcode_fits=geometry.barcode_fits,
    )
    return CoverResult(
        page_count_entered=entered,
        page_count=printed,
        paper=spec.paper.value,
        paper_label=spec.label,
        spine_factor_in=spec.inches_per_page,
        spine_factor_mm_as_kdp_writes_it=spec.kdp_stated_mm_per_page,
        finish=chosen_finish,
        marketplace=chosen_market,
        reading_direction=direction,
        trim_width=trim_width,
        trim_height=trim_height,
        trim_name=trim_name,
        trim_is_catalog=in_catalog,
        catalog_gap_in=gap,
        large_trim=large,
        spine=spine,
        bleed=length_in(BLEED_IN),
        full_width=geometry.full_width,
        full_height=geometry.full_height,
        back_trim=geometry.back_trim,
        spine_trim=geometry.spine_trim,
        front_trim=geometry.front_trim,
        back_safe=geometry.back_safe,
        front_safe=geometry.front_safe,
        spine_safe=geometry.spine_safe,
        barcode_suggested=geometry.barcode_suggested,
        barcode_minimum=geometry.barcode_minimum,
        spine_text_allowed=printed >= SPINE_TEXT_MIN_PAGES,
        cover_creator_spine_text_allowed=printed >= COVER_CREATOR_SPINE_TEXT_MIN_PAGES,
        paper_offered=offered,
        page_minimum=minimum,
        page_maximum=maximum,
        interior_margins=_interior_margins(printed),
        pixels_width=to_pixels(geometry.full_width, RECOMMENDED_DPI),
        pixels_height=to_pixels(geometry.full_height, RECOMMENDED_DPI),
        notices=tuple(notices),
    )


def _resolve_trim(
    *,
    trim: str | None,
    width: Decimal | int | str | float | None,
    height: Decimal | int | str | float | None,
    unit: str,
    marketplace: Marketplace,
) -> tuple[Length, Length, str | None, bool, Decimal | None]:
    has_trim = trim is not None and str(trim).strip() != ""
    has_width = width is not None
    has_height = height is not None
    if has_trim and (has_width or has_height):
        raise KdpInputError("pass a trim size or a width and height, not both")
    if has_trim:
        assert trim is not None
        width_in, height_in = parse_trim_size(trim)
    elif has_width or has_height:
        if not has_width or not has_height:
            raise KdpInputError("pass both width and height")
        assert width is not None and height is not None
        chosen_unit = parse_unit(unit)
        width_in = to_inches(width, chosen_unit)
        height_in = to_inches(height, chosen_unit)
    else:
        raise KdpInputError("pass a trim size, or a width and height")
    if width_in <= 0 or height_in <= 0:
        raise KdpInputError("trim width and height must be greater than zero")

    matched = match_trim(width_in, height_in, marketplace.value)
    if matched is None:
        return length_in(width_in), length_in(height_in), None, False, None
    spec, gap = matched
    exact = is_exact_catalog_match(gap)
    # An exact hit uses the published inch size, so 152.4 mm becomes 6 in
    # rather than a repeating fraction that is equal only after rounding.
    if exact:
        return length_in(spec.width_in), length_in(spec.height_in), spec.name, True, gap
    return length_in(width_in), length_in(height_in), spec.name, True, gap


def _page_band(
    *,
    in_catalog: bool,
    gap: Decimal | None,
    width: Decimal,
    height: Decimal,
    marketplace: Marketplace,
    paper: PaperSpec,
) -> tuple[bool, int | None, int | None]:
    """Return offered, minimum, maximum.

    A listed trim (including one matched within 0.01 in) uses that trim's
    published band. An unlisted size has no size-specific band: the caller
    then checks the paper's global published floor and ceiling.
    """
    if not in_catalog or gap is None:
        low, high = published_page_bounds(paper.paper)
        return True, low, high
    matched = match_trim(width, height, marketplace.value)
    if matched is None:
        low, high = published_page_bounds(paper.paper)
        return True, low, high
    spec, _gap = matched
    band = spec.limits[paper.paper]
    if band is None:
        return False, None, None
    return True, band[0], band[1]


def _notices(
    *,
    entered: int,
    printed: int,
    spec: PaperSpec,
    trim_width: Decimal,
    trim_height: Decimal,
    trim_label: str,
    marketplace: Marketplace,
    in_catalog: bool,
    trim_name: str | None,
    gap: Decimal | None,
    in_range: bool,
    offered: bool,
    minimum: int | None,
    maximum: int | None,
    barcode_fits: bool,
) -> list[Notice]:
    notices: list[Notice] = []
    if not in_range and not in_catalog:
        notices.append(
            Notice(
                "error",
                "trim_out_of_range",
                (
                    f"Trim {trim_label} is outside the custom range KDP publishes: "
                    f"width {format_number(CUSTOM_WIDTH_MIN_IN, 2)}-"
                    f"{format_number(CUSTOM_WIDTH_MAX_IN, 2)} in, "
                    f"height {format_number(CUSTOM_HEIGHT_MIN_IN, 2)}-"
                    f"{format_number(CUSTOM_HEIGHT_MAX_IN, 2)} in."
                ),
            )
        )
    if not offered:
        notices.append(
            Notice(
                "error",
                "paper_not_offered",
                (
                    f"{spec.label} is not offered for {trim_name or trim_label} "
                    f"on {marketplace.label}."
                ),
            )
        )
    elif minimum is not None and maximum is not None:
        if not in_catalog:
            if printed < minimum:
                notices.append(
                    Notice(
                        "error",
                        "page_count_below_minimum",
                        (
                            f"{printed} pages is below {minimum}, the lowest page count "
                            f"KDP publishes for {spec.label}."
                        ),
                    )
                )
            elif printed > maximum:
                notices.append(
                    Notice(
                        "error",
                        "page_count_above_published_maximum",
                        (
                            f"{printed} pages is above {maximum}, the highest page count "
                            f"KDP publishes for {spec.label} on any listed trim."
                        ),
                    )
                )
            else:
                notices.append(
                    Notice(
                        "warning",
                        "custom_page_limit_unpublished",
                        (
                            f"{trim_label} is not in KDP's trim table for {marketplace.label}. "
                            f"No size-specific page-count limit is published. {printed} pages is "
                            f"inside the widest published band for this paper "
                            f"({minimum}-{maximum}), which is not approval for this size."
                        ),
                    )
                )
        elif printed < minimum:
            notices.append(
                Notice(
                    "error",
                    "page_count_below_minimum",
                    (
                        f"{printed} pages is below the minimum of {minimum} for "
                        f"{spec.label} at {trim_name or trim_label}."
                    ),
                )
            )
        elif printed > maximum:
            notices.append(
                Notice(
                    "error",
                    "page_count_above_maximum",
                    (
                        f"{printed} pages is above the maximum of {maximum} for "
                        f"{spec.label} at {trim_name or trim_label}."
                    ),
                )
            )
    if gap is not None and trim_name is not None and not is_exact_catalog_match(gap):
        notices.append(
            Notice(
                "warning",
                "trim_matched_catalog",
                (
                    f"The size you entered is {format_number(gap, 4)} in away from the "
                    f"listed trim {trim_name} on {marketplace.label}. Page limits use that "
                    "trim. The cover dimensions use the size you entered."
                ),
            )
        )
    if entered != printed:
        notices.append(
            Notice(
                "warning",
                "odd_page_count",
                (
                    f"KDP rounds the manuscript up to an even page count. "
                    f"{entered} pages will be printed as {printed}, and the dimensions "
                    f"above use {printed}."
                ),
            )
        )
    if not barcode_fits:
        notices.append(
            Notice(
                "warning",
                "barcode_clearance",
                (
                    "The suggested "
                    f"{format_number(BARCODE_SUGGESTED_WIDTH_IN, 1)} x "
                    f"{format_number(BARCODE_SUGGESTED_HEIGHT_IN, 1)} in barcode does not "
                    "fit on the back cover with "
                    f"{format_number(BARCODE_CLEARANCE_IN, 2)} in clearance from the spine "
                    "and the trim. The minimum box is smaller; see the barcode section."
                ),
            )
        )
    return notices


def _interior_margins(page_count: int) -> InteriorMargins | None:
    for first, last, gutter, outside, outside_bleed in INTERIOR_MARGIN_BANDS:
        if first <= page_count <= last:
            return InteriorMargins(
                page_min=first,
                page_max=last,
                gutter=length_in(gutter),
                outside=length_in(outside),
                outside_with_bleed=length_in(outside_bleed),
            )
    return None


def _trim_label(width_in: Decimal, height_in: Decimal) -> str:
    return f"{format_number(width_in, 4)} x {format_number(height_in, 4)} in"
