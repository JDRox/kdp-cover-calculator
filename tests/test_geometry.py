"""Safe zones, barcode box, and unit conversions."""

from __future__ import annotations

from decimal import Decimal

import pytest

from kdp_cover import calculate
from kdp_cover.constants import (
    BARCODE_CLEARANCE_IN,
    BARCODE_MINIMUM_HEIGHT_IN,
    BARCODE_MINIMUM_WIDTH_IN,
    BARCODE_SUGGESTED_HEIGHT_IN,
    BARCODE_SUGGESTED_WIDTH_IN,
    COVER_SAFE_INSET_IN,
    SPINE_MARGIN_IN,
)
from kdp_cover.errors import KdpInputError

IN = Decimal("1")


def test_example_zones() -> None:
    cover = calculate(300, "6x9")
    bleed = Decimal("0.125")
    spine = Decimal("0.6756")
    assert cover.back_trim.x.inches == bleed
    assert cover.back_trim.width.inches == Decimal("6")
    assert cover.back_trim.height.inches == Decimal("9")
    assert cover.spine_trim.x.inches == bleed + Decimal("6")
    assert cover.spine_trim.width.inches == spine
    assert cover.front_trim.x.inches == bleed + Decimal("6") + spine
    assert cover.full_width.inches == cover.front_trim.right.inches + bleed

    assert cover.back_safe.x.inches == cover.back_trim.x.inches + COVER_SAFE_INSET_IN
    assert cover.back_safe.width.inches == Decimal("6") - COVER_SAFE_INSET_IN - SPINE_MARGIN_IN
    assert cover.front_safe.x.inches == cover.front_trim.x.inches + SPINE_MARGIN_IN
    assert cover.spine_safe.width.inches == spine - SPINE_MARGIN_IN * 2
    assert cover.spine_safe.width.inches == Decimal("0.5506")

    box = cover.barcode_suggested
    assert box.width.inches == BARCODE_SUGGESTED_WIDTH_IN
    assert box.height.inches == BARCODE_SUGGESTED_HEIGHT_IN
    assert box.right.inches == cover.spine_trim.x.inches - BARCODE_CLEARANCE_IN
    assert box.y.inches == cover.back_trim.y.inches + BARCODE_CLEARANCE_IN
    assert box.x.inches == Decimal("3.875")
    assert box.top.inches == Decimal("1.575")

    minimum = cover.barcode_minimum
    assert minimum.width.inches == BARCODE_MINIMUM_WIDTH_IN
    assert minimum.height.inches == BARCODE_MINIMUM_HEIGHT_IN
    assert minimum.right == box.right
    assert minimum.y == box.y


def test_right_to_left_barcode_sits_against_the_spine() -> None:
    cover = calculate(300, "6x9", reading_direction="rtl")
    box = cover.barcode_suggested
    assert box.x.inches == cover.spine_trim.right.inches + BARCODE_CLEARANCE_IN
    assert box.y.inches == cover.back_trim.y.inches + BARCODE_CLEARANCE_IN
    assert cover.back_trim.x.inches > cover.front_trim.x.inches


def test_barcode_warning_when_the_back_cover_is_too_narrow() -> None:
    cover = calculate(80, width="2.2", height="6")
    assert cover.ok is False
    assert "trim_out_of_range" in {notice.code for notice in cover.errors}
    assert "barcode_clearance" in {notice.code for notice in cover.warnings}


def test_marketplace_and_direction_aliases() -> None:
    com = calculate(120, "6x9", marketplace="amazon.com", reading_direction="left to right")
    japan = calculate(
        120, "5.83x8.27", marketplace="amazon.co.jp", reading_direction="right-to-left"
    )
    assert com.marketplace.value == "com"
    assert com.reading_direction.value == "ltr"
    assert japan.marketplace.value == "jp"
    assert japan.trim_is_catalog is True
    assert japan.reading_direction.value == "rtl"
    assert japan.front_trim.x.inches < japan.back_trim.x.inches


def test_millimetre_and_centimetre_inputs_match_6x9() -> None:
    inches = calculate(300, "6x9")
    millimetres = calculate(300, "152.4x228.6mm")
    centimetres = calculate(300, width="15.24", height="22.86", unit="cm")
    quoted = calculate(300, '6"x9"')
    spaced = calculate(300, "6 \u00d7 9 in")
    for other in (millimetres, centimetres, quoted, spaced):
        assert other.trim_width == inches.trim_width
        assert other.trim_height == inches.trim_height
        assert other.spine == inches.spine
        assert other.full_width == inches.full_width
        assert other.trim_is_catalog is True
        assert other.notices == ()


def test_float_width_that_prints_cleanly_matches_the_catalog() -> None:
    cover = calculate(120, width=5.06, height=7.81)
    assert cover.trim_is_catalog is True
    assert cover.trim_width.inches == Decimal("5.06")
    assert cover.trim_height.inches == Decimal("7.81")


def test_near_miss_uses_entered_size_and_catalog_limits() -> None:
    cover = calculate(200, width="6.005", height="9", marketplace="com")
    assert cover.trim_is_catalog is True
    assert cover.trim_name == "6 x 9 in"
    assert cover.trim_width.inches == Decimal("6.005")
    assert cover.page_minimum == 24
    assert cover.page_maximum == 828
    assert "trim_matched_catalog" in {notice.code for notice in cover.warnings}
    assert cover.ok


def test_conflicting_trim_arguments() -> None:
    with pytest.raises(KdpInputError, match="not both"):
        calculate(300, "6x9", width=6, height=9)
    with pytest.raises(KdpInputError, match="both width and height"):
        calculate(300, width=6)
    with pytest.raises(KdpInputError, match="could not read"):
        calculate(300, "huge")
    with pytest.raises(KdpInputError, match="different units"):
        calculate(300, "6mm x 9in")


def test_large_trim_boundaries() -> None:
    assert calculate(80, "6x9").large_trim is False
    assert calculate(80, width="6.12", height="9").large_trim is False
    assert calculate(80, width="6.13", height="9").large_trim is True
    assert calculate(80, width="6", height="9.01").large_trim is True
    assert calculate(80, "7x10").large_trim is True


def test_custom_range_boundaries() -> None:
    inside = calculate(80, width="4", height="6")
    assert inside.ok
    assert "custom_page_limit_unpublished" in {notice.code for notice in inside.warnings}
    assert calculate(80, width="8.5", height="11.69").ok
    too_narrow = calculate(80, width="3.99", height="9")
    too_wide = calculate(80, width="8.51", height="9")
    too_short = calculate(80, width="6", height="5.99")
    too_tall = calculate(80, width="6", height="11.70")
    for cover in (too_narrow, too_wide, too_short, too_tall):
        assert cover.ok is False
        assert cover.errors[0].code == "trim_out_of_range"


def test_zero_trim_is_rejected_before_geometry() -> None:
    with pytest.raises(KdpInputError, match="greater than zero"):
        calculate(80, width="0", height="9")


def test_bleed_millimetres_are_exact() -> None:
    cover = calculate(300, "6x9")
    assert cover.bleed.mm == Decimal("3.175")
    assert IN * Decimal("25.4") == Decimal("25.4")
