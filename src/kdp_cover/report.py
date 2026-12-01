"""Text and JSON reports, plus the trim and paper listings."""

from __future__ import annotations

import json
from decimal import Decimal

from kdp_cover.catalog import TrimSpec, is_exact_catalog_match, list_trims
from kdp_cover.constants import (
    BARCODE_CLEARANCE_IN,
    BLEED_MM_AS_KDP_WRITES_IT,
    CHECKED_ON,
    COVER_CREATOR_SPINE_TEXT_MIN_PAGES,
    COVER_SAFE_INSET_IN,
    LARGE_TRIM_HEIGHT_OVER_IN,
    LARGE_TRIM_WIDTH_OVER_IN,
    RECOMMENDED_DPI,
    SOURCES,
    SPINE_MARGIN_IN,
    SPINE_TEXT_MIN_PAGES,
)
from kdp_cover.models import CoverResult, Marketplace, Rect
from kdp_cover.papers import Paper, list_papers
from kdp_cover.units import format_in, format_mm, format_number, json_number

_LABEL = 22


def render_text(result: CoverResult) -> str:
    """Plain-text report. ASCII, one trailing newline."""
    lines: list[str] = ["KDP paperback cover", ""]
    if result.errors:
        lines.append("Errors:")
        lines.extend(f"  - {notice.message}" for notice in result.errors)
        lines.append("")
    if result.warnings:
        lines.append("Warnings:")
        lines.extend(f"  - {notice.message}" for notice in result.warnings)
        lines.append("")

    if result.page_count_was_rounded_up:
        lines.append(_row("Pages entered:", str(result.page_count_entered)))
        lines.append(
            _row(
                "Pages used:",
                f"{result.page_count} (KDP rounds an odd manuscript up to an even count)",
            )
        )
    else:
        lines.append(_row("Pages:", str(result.page_count)))
    lines.append(_row("Paper:", result.paper_label))
    lines.append(
        _row(
            "Spine factor:",
            (
                f"{format_number(result.spine_factor_in, 6)} in per page "
                "(KDP writes "
                f"{format_number(result.spine_factor_mm_as_kdp_writes_it, 4)} mm per page)"
            ),
        )
    )
    lines.append(_row("Trim:", _trim_phrase(result)))
    if result.large_trim:
        lines.append(
            _row(
                "Trim class:",
                (
                    "large (wider than "
                    f"{format_number(LARGE_TRIM_WIDTH_OVER_IN, 2)} in or taller than "
                    f"{format_number(LARGE_TRIM_HEIGHT_OVER_IN, 0)} in)"
                ),
            )
        )
    else:
        lines.append(
            _row(
                "Trim class:",
                (
                    "regular (large trim is wider than "
                    f"{format_number(LARGE_TRIM_WIDTH_OVER_IN, 2)} in or taller than "
                    f"{format_number(LARGE_TRIM_HEIGHT_OVER_IN, 0)} in)"
                ),
            )
        )
    lines.append(_row("Marketplace:", result.marketplace.label))
    if result.finish is None:
        lines.append(_row("Cover finish:", "not set (glossy and matte use the same dimensions)"))
    else:
        lines.append(
            _row("Cover finish:", f"{result.finish.label} (does not change the dimensions)")
        )
    lines.append(_row("Reading direction:", result.reading_direction.label))
    lines.append("")
    lines.append(
        _row(
            "Spine width:",
            f"{format_in(result.spine.inches)} in ({format_mm(result.spine.mm)} mm)",
        )
    )
    lines.append(
        _row(
            "Full cover:",
            (f"{format_in(result.full_width.inches)} x {format_in(result.full_height.inches)} in"),
        )
    )
    lines.append(
        _row(
            "",
            (f"{format_mm(result.full_width.mm)} x {format_mm(result.full_height.mm)} mm"),
        )
    )
    lines.append(
        _row(
            "Bleed:",
            (
                f"{format_in(result.bleed.inches)} in ({format_mm(result.bleed.mm)} mm) "
                "on the top, bottom, and outer edges"
            ),
        )
    )
    lines.append(
        _row("", f"KDP also writes this bleed as {format_number(BLEED_MM_AS_KDP_WRITES_IT, 1)} mm.")
    )
    lines.append("")
    lines.append("Cover width = bleed + trim width + spine + trim width + bleed")
    lines.append(
        "            = "
        + " + ".join(
            (
                format_in(result.bleed.inches),
                format_in(result.trim_width.inches),
                format_in(result.spine.inches),
                format_in(result.trim_width.inches),
                format_in(result.bleed.inches),
            )
        )
    )
    lines.append(f"            = {format_in(result.full_width.inches)} in")
    lines.append("Cover height = bleed + trim height + bleed")
    lines.append(
        "             = "
        + " + ".join(
            (
                format_in(result.bleed.inches),
                format_in(result.trim_height.inches),
                format_in(result.bleed.inches),
            )
        )
    )
    lines.append(f"             = {format_in(result.full_height.inches)} in")
    lines.append("")
    if result.spine_text_allowed:
        spine_text = f"allowed on an uploaded cover ({SPINE_TEXT_MIN_PAGES} or more pages)"
    else:
        spine_text = f"not allowed on an uploaded cover (fewer than {SPINE_TEXT_MIN_PAGES} pages)"
    lines.append(_row("Spine text:", spine_text))
    if result.cover_creator_spine_text_allowed:
        creator = f"allowed ({COVER_CREATOR_SPINE_TEXT_MIN_PAGES} or more pages)"
    else:
        creator = f"not allowed (needs {COVER_CREATOR_SPINE_TEXT_MIN_PAGES} pages)"
    lines.append(_row("Cover Creator:", creator))
    lines.append(
        _row(
            "Spine safe width:",
            (
                f"{format_in(result.spine_safe.width.inches)} in "
                f"({format_mm(result.spine_safe.width.mm)} mm), "
                f"after {format_in(Decimal(SPINE_MARGIN_IN))} in inside each side"
            ),
        )
    )
    lines.append(
        _row(
            "Cover safe area:",
            (
                f"{format_in(Decimal(COVER_SAFE_INSET_IN))} in inside the trim, and "
                f"{format_in(Decimal(SPINE_MARGIN_IN))} in off the spine"
            ),
        )
    )
    lines.append("")
    lines.append(
        _row(
            "Barcode:",
            (
                f"suggested {format_in(result.barcode_suggested.width.inches)} x "
                f"{format_in(result.barcode_suggested.height.inches)} in; "
                f"minimum {format_in(result.barcode_minimum.width.inches)} x "
                f"{format_in(result.barcode_minimum.height.inches)} in"
            ),
        )
    )
    lines.append(
        _row(
            "",
            (
                "at least "
                f"{format_in(Decimal(BARCODE_CLEARANCE_IN))} in from the spine and the trim, "
                "on a white background"
            ),
        )
    )
    lines.append(_row("", "suggested box, origin bottom-left of the file, y upward:"))
    box = result.barcode_suggested
    lines.append(
        _row(
            "",
            (
                f"x {format_in(box.x.inches)} to {format_in(box.right.inches)} in, "
                f"y {format_in(box.y.inches)} to {format_in(box.top.inches)} in"
            ),
        )
    )
    lines.append("")
    lines.append(_row("Page count check:", _page_check(result)))
    if result.interior_margins is None:
        lines.append(
            _row(
                "Interior margins:",
                "KDP's margin table covers 24-828 pages and does not include this count",
            )
        )
    else:
        margins = result.interior_margins
        lines.append(
            _row(
                "Interior margins:",
                (
                    f"gutter at least {format_in(margins.gutter.inches)} in; "
                    f"outside at least {format_in(margins.outside.inches)} in"
                ),
            )
        )
        lines.append(
            _row(
                "",
                (
                    f"({format_in(margins.outside_with_bleed.inches)} in outside if the "
                    "interior file has bleed)"
                ),
            )
        )
        lines.append(
            _row(
                "",
                (f"These are for the manuscript, for {margins.page_min}-{margins.page_max} pages."),
            )
        )
    lines.append(
        _row(
            f"Pixels at {RECOMMENDED_DPI} DPI:",
            (
                f"{result.pixels_width} x {result.pixels_height} "
                "(nearest pixel; KDP checks the inch size)"
            ),
        )
    )
    lines.append("")
    lines.append(
        "Not affiliated with Amazon. Confirm the file in KDP Print Previewer before publishing."
    )
    lines.append(f"Formulas from KDP Help, checked {CHECKED_ON}.")
    return "\n".join(lines) + "\n"


def render_json(result: CoverResult) -> str:
    payload = {
        "ok": result.ok,
        "page_count_entered": result.page_count_entered,
        "page_count": result.page_count,
        "page_count_was_rounded_up": result.page_count_was_rounded_up,
        "paper": result.paper,
        "paper_label": result.paper_label,
        "spine_factor_in": json_number(result.spine_factor_in),
        "spine_factor_mm_as_kdp_writes_it": json_number(result.spine_factor_mm_as_kdp_writes_it),
        "cover_finish": None if result.finish is None else result.finish.value,
        "cover_finish_affects_dimensions": False,
        "marketplace": result.marketplace.value,
        "reading_direction": result.reading_direction.value,
        "trim": {
            "width_in": json_number(result.trim_width.inches),
            "height_in": json_number(result.trim_height.inches),
            "width_mm": json_number(result.trim_width.mm),
            "height_mm": json_number(result.trim_height.mm),
            "catalog_name": result.trim_name,
            "in_catalog": result.trim_is_catalog,
            "catalog_gap_in": None
            if result.catalog_gap_in is None
            else json_number(result.catalog_gap_in),
            "large_trim": result.large_trim,
        },
        "spine_width_in": json_number(result.spine.inches),
        "spine_width_mm": json_number(result.spine.mm),
        "bleed_in": json_number(result.bleed.inches),
        "bleed_mm": json_number(result.bleed.mm),
        "bleed_mm_as_kdp_writes_it": json_number(BLEED_MM_AS_KDP_WRITES_IT),
        "full_cover_width_in": json_number(result.full_width.inches),
        "full_cover_height_in": json_number(result.full_height.inches),
        "full_cover_width_mm": json_number(result.full_width.mm),
        "full_cover_height_mm": json_number(result.full_height.mm),
        "spine_text": {
            "allowed_on_uploaded_cover": result.spine_text_allowed,
            "minimum_pages_uploaded_cover": SPINE_TEXT_MIN_PAGES,
            "allowed_in_cover_creator": result.cover_creator_spine_text_allowed,
            "minimum_pages_cover_creator": COVER_CREATOR_SPINE_TEXT_MIN_PAGES,
            "margin_each_side_in": json_number(Decimal(SPINE_MARGIN_IN)),
            "safe_width_in": json_number(result.spine_safe.width.inches),
            "safe_width_mm": json_number(result.spine_safe.width.mm),
        },
        "barcode": {
            "suggested_width_in": json_number(result.barcode_suggested.width.inches),
            "suggested_height_in": json_number(result.barcode_suggested.height.inches),
            "minimum_width_in": json_number(result.barcode_minimum.width.inches),
            "minimum_height_in": json_number(result.barcode_minimum.height.inches),
            "clearance_in": "0.25",
            "placement_note": (
                "The suggested box uses the December 2017 KDP guide: for a left-to-right "
                "book the right edge is 0.25 in left of the spine and the bottom is 0.25 in "
                "above the bottom trim. The current barcode page requires at least 0.25 in "
                "from the spine and the trim, which this box satisfies. Right-to-left books "
                "mirror it onto the back cover."
            ),
            "suggested_box": _rect(result.barcode_suggested),
            "minimum_box": _rect(result.barcode_minimum),
        },
        "zones": {
            "back_trim": _rect(result.back_trim),
            "spine_trim": _rect(result.spine_trim),
            "front_trim": _rect(result.front_trim),
            "back_safe": _rect(result.back_safe),
            "front_safe": _rect(result.front_safe),
            "spine_safe": _rect(result.spine_safe),
        },
        "coordinate_system": (
            "Origin is the bottom-left corner of the full cover file, including bleed. "
            "x increases to the right and y increases upward. Distances are inches."
        ),
        "page_limits": _page_limits(result),
        "interior_margins": _margins_json(result),
        "pixels_at_300_dpi": {"width": result.pixels_width, "height": result.pixels_height},
        "notices": [
            {"severity": notice.severity, "code": notice.code, "message": notice.message}
            for notice in result.notices
        ],
        "sources": [{"title": source.title, "url": source.url} for source in SOURCES],
        "checked_on": CHECKED_ON,
    }
    return json.dumps(payload, indent=2) + "\n"


def render_papers() -> str:
    lines = [
        f"{'Id':<18}{'Paper':<42}{'Inches per page':<18}KDP mm per page",
    ]
    for spec in list_papers():
        lines.append(
            f"{spec.paper.value:<18}{spec.label:<42}"
            f"{format_number(spec.inches_per_page, 6):<18}"
            f"{format_number(spec.kdp_stated_mm_per_page, 4)}"
        )
    lines.append("")
    lines.append(
        "The millimetre column is the figure KDP prints. "
        "Calculations use the inch factor and 25.4 mm per inch."
    )
    lines.append("Cover finish (glossy or matte) is not listed: it does not change the spine.")
    return "\n".join(lines) + "\n"


def render_trim_table(marketplace: Marketplace) -> str:
    headers = ("White", "Cream", "Groundwood", "Standard color", "Premium color")
    lines = [
        f"Trim sizes for {marketplace.label}",
        "",
        f"{'Trim':<18}{'Class':<10}"
        + "".join(f"{header:<16}" for header in headers[:-1])
        + headers[-1],
    ]
    for spec in list_trims(marketplace.value):
        klass = "large" if spec.large else "regular"
        bands = "".join(f"{_band(spec, paper):<16}" for paper in Paper)
        lines.append(f"{spec.name:<18}{klass:<10}{bands.rstrip()}")
    lines.append("")
    lines.append(
        "A large trim is wider than "
        f"{format_number(LARGE_TRIM_WIDTH_OVER_IN, 2)} in or taller than "
        f"{format_number(LARGE_TRIM_HEIGHT_OVER_IN, 0)} in."
    )
    lines.append("Page counts are the inclusive minimum and maximum KDP publishes.")
    if marketplace is Marketplace.JP:
        lines.append(
            "Standard color is marked not offered on amazon.co.jp because Print Options "
            "says it is currently unavailable there. The Japan table still prints a "
            "72-600 column for most sizes; this tool follows the explicit sentence."
        )
    lines.append(
        "8.27 x 11.69 in does not offer standard color. On amazon.com premium color "
        "stops at 590 pages; on amazon.co.jp premium color for that trim stops at 780."
    )
    return "\n".join(lines) + "\n"


def _band(spec: TrimSpec, paper: Paper) -> str:
    band = spec.limits[paper]
    if band is None:
        return "not offered"
    return f"{band[0]}-{band[1]}"


def _row(label: str, value: str) -> str:
    return f"{label:<{_LABEL}}{value}"


def _trim_phrase(result: CoverResult) -> str:
    width = format_number(result.trim_width.inches, 4)
    height = format_number(result.trim_height.inches, 4)
    width_mm = format_number(result.trim_width.mm, 3)
    height_mm = format_number(result.trim_height.mm, 3)
    size = f"{width} x {height} in ({width_mm} x {height_mm} mm)"
    if (
        result.trim_is_catalog
        and result.catalog_gap_in is not None
        and result.trim_name is not None
        and not is_exact_catalog_match(result.catalog_gap_in)
    ):
        return f"{size}, near {result.trim_name}"
    if not result.trim_is_catalog:
        return f"{size}, custom"
    return size


def _page_check(result: CoverResult) -> str:
    if not result.paper_offered:
        return "this paper is not offered for this trim"
    if not result.trim_is_catalog:
        outside = any(
            notice.code in {"page_count_below_minimum", "page_count_above_published_maximum"}
            for notice in result.errors
        )
        if outside:
            return "outside the widest published band for this paper"
        return "no size-specific limit is published for this trim"
    assert result.page_minimum is not None and result.page_maximum is not None
    outside = any(
        notice.code in {"page_count_below_minimum", "page_count_above_maximum"}
        for notice in result.errors
    )
    if outside:
        return f"outside {result.page_minimum}-{result.page_maximum} for this trim and paper"
    return (
        f"{result.page_count} is within {result.page_minimum}-{result.page_maximum} "
        "for this trim and paper"
    )


def _rect(rect: Rect) -> dict[str, str]:
    return {
        "x_in": json_number(rect.x.inches),
        "y_in": json_number(rect.y.inches),
        "width_in": json_number(rect.width.inches),
        "height_in": json_number(rect.height.inches),
    }


def _page_limits(result: CoverResult) -> dict[str, object]:
    if not result.trim_is_catalog:
        return {
            "catalog_trim": False,
            "paper_offered": None,
            "widest_published_minimum": result.page_minimum,
            "widest_published_maximum": result.page_maximum,
        }
    return {
        "catalog_trim": True,
        "paper_offered": result.paper_offered,
        "minimum": result.page_minimum,
        "maximum": result.page_maximum,
    }


def _margins_json(result: CoverResult) -> dict[str, object] | None:
    margins = result.interior_margins
    if margins is None:
        return None
    return {
        "applies_to_page_counts": f"{margins.page_min}-{margins.page_max}",
        "gutter_in": json_number(margins.gutter.inches),
        "outside_in": json_number(margins.outside.inches),
        "outside_with_interior_bleed_in": json_number(margins.outside_with_bleed.inches),
        "note": "Interior-file minimums, not cover-file insets.",
    }
