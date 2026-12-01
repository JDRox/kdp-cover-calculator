"""Page-count bands from the KDP trim tables."""

from __future__ import annotations

from decimal import Decimal

import pytest

from kdp_cover import calculate
from kdp_cover.catalog import published_page_bounds
from kdp_cover.papers import Paper


@pytest.mark.parametrize(
    ("pages", "paper", "ok", "code"),
    [
        (24, "white", True, None),
        (23, "white", True, "odd_page_count"),  # prints as 24
        (22, "white", False, "page_count_below_minimum"),
        (828, "white", True, None),
        (829, "white", False, "page_count_above_maximum"),  # prints as 830
        (776, "cream", True, None),
        (777, "cream", False, "page_count_above_maximum"),
        (812, "groundwood", True, None),
        (813, "groundwood", False, "page_count_above_maximum"),
        (71, "standard-color", True, "odd_page_count"),  # prints as 72
        (70, "standard-color", False, "page_count_below_minimum"),
        (600, "standard-color", True, None),
        (601, "standard-color", False, "page_count_above_maximum"),
        (24, "premium-color", True, None),
        (828, "premium-color", True, None),
    ],
)
def test_6x9_bands(pages: int, paper: str, ok: bool, code: str | None) -> None:
    cover = calculate(pages, "6x9", paper=paper)
    assert cover.ok is ok
    codes = {notice.code for notice in cover.notices}
    if code is None:
        assert codes == set()
    else:
        assert code in codes


@pytest.mark.parametrize(
    ("marketplace", "trim", "paper", "pages", "ok", "code"),
    [
        ("com", "8.5x11", "white", 590, True, None),
        ("com", "8.5x11", "white", 591, False, "page_count_above_maximum"),
        ("com", "8.5x11", "cream", 550, True, None),
        ("com", "8.5x11", "cream", 551, False, "page_count_above_maximum"),
        ("com", "8.5x11", "groundwood", 578, True, None),
        ("com", "8.5x11", "groundwood", 579, False, "page_count_above_maximum"),
        ("com", "8.5x11", "premium-color", 590, True, None),
        ("com", "8.5x8.5", "standard-color", 600, True, None),
        ("com", "8.25x6", "white", 800, True, None),
        ("com", "8.25x6", "white", 801, False, "page_count_above_maximum"),
        ("com", "8.25x8.25", "cream", 750, True, None),
        ("com", "8.25x8.25", "cream", 751, False, "page_count_above_maximum"),
        ("com", "8.25x6", "groundwood", 784, True, None),
        ("com", "8.25x6", "groundwood", 785, False, "page_count_above_maximum"),
        ("com", "8.27x11.69", "white", 780, True, None),
        ("com", "8.27x11.69", "white", 781, False, "page_count_above_maximum"),
        ("com", "8.27x11.69", "cream", 730, True, None),
        ("com", "8.27x11.69", "groundwood", 764, True, None),
        ("com", "8.27x11.69", "premium-color", 590, True, None),
        ("com", "8.27x11.69", "premium-color", 591, False, "page_count_above_maximum"),
        ("com", "8.27x11.69", "standard-color", 100, False, "paper_not_offered"),
        ("com", "8.27x11.69", "standard-color", 72, False, "paper_not_offered"),
        ("jp", "8.27x11.69", "premium-color", 780, True, None),
        ("jp", "8.27x11.69", "premium-color", 590, True, None),
        ("jp", "8.27x11.69", "premium-color", 781, False, "page_count_above_maximum"),
        ("jp", "8.27x11.69", "standard-color", 100, False, "paper_not_offered"),
        ("jp", "8.27x11.69", "white", 780, True, None),
        ("jp", "5.83x8.27", "cream", 776, True, None),
        ("jp", "4.06x7.17", "white", 828, True, None),
        ("com", "5.83x8.27", "white", 100, True, "custom_page_limit_unpublished"),
    ],
)
def test_special_trim_bands(
    marketplace: str,
    trim: str,
    paper: str,
    pages: int,
    ok: bool,
    code: str | None,
) -> None:
    cover = calculate(pages, trim, paper=paper, marketplace=marketplace)
    assert cover.ok is ok
    if code is None:
        assert cover.notices == ()
    else:
        assert code in {notice.code for notice in cover.notices}


def test_japan_a4_premium_maximum_is_higher_than_amazon_com() -> None:
    com = calculate(700, "8.27x11.69", paper="premium-color", marketplace="com")
    jp = calculate(700, "8.27x11.69", paper="premium-color", marketplace="jp")
    assert com.ok is False
    assert jp.ok is True
    assert com.page_maximum == 590
    assert jp.page_maximum == 780


def test_widest_published_bounds_come_from_the_tables() -> None:
    assert published_page_bounds(Paper.WHITE) == (24, 828)
    assert published_page_bounds(Paper.CREAM) == (24, 776)
    assert published_page_bounds(Paper.GROUNDWOOD) == (24, 812)
    assert published_page_bounds(Paper.STANDARD_COLOR) == (72, 600)
    assert published_page_bounds(Paper.PREMIUM_COLOR) == (24, 828)


def test_custom_size_outside_every_published_maximum() -> None:
    cover = calculate(900, width="7.1", height="9.5", paper="white")
    assert cover.trim_is_catalog is False
    assert cover.ok is False
    assert cover.errors[0].code == "page_count_above_published_maximum"


def test_custom_size_inside_the_widest_band_is_a_warning() -> None:
    cover = calculate(200, width="7.1", height="9.5", paper="cream")
    assert cover.ok is True
    assert cover.warnings[0].code == "custom_page_limit_unpublished"
    assert cover.page_minimum == 24
    assert cover.page_maximum == 776


def test_interior_margins_follow_the_published_bands() -> None:
    expected = {
        24: ("0.375", "0.25", "0.375"),
        150: ("0.375", "0.25", "0.375"),
        151: ("0.5", "0.25", "0.375"),
        300: ("0.5", "0.25", "0.375"),
        301: ("0.625", "0.25", "0.375"),
        500: ("0.625", "0.25", "0.375"),
        501: ("0.75", "0.25", "0.375"),
        700: ("0.75", "0.25", "0.375"),
        701: ("0.875", "0.25", "0.375"),
        828: ("0.875", "0.25", "0.375"),
    }
    for pages, (gutter, outside, bleed) in expected.items():
        margins = calculate(pages, "6x9").interior_margins
        assert margins is not None
        assert margins.gutter.inches == Decimal(gutter)
        assert margins.outside.inches == Decimal(outside)
        assert margins.outside_with_bleed.inches == Decimal(bleed)
    # 829 prints as 830, which is past both the margin table and the 6 x 9 maximum.
    assert calculate(829, "6x9").interior_margins is None


def test_standard_color_on_an_unlisted_size_still_uses_72_and_600() -> None:
    low = calculate(50, width="7.2", height="10", paper="standard-color")
    high = calculate(601, width="7.2", height="10", paper="standard-color")
    mid = calculate(72, width="7.2", height="10", paper="standard-color")
    assert low.errors[0].code == "page_count_below_minimum"
    assert high.errors[0].code == "page_count_above_published_maximum"
    assert mid.ok
    assert mid.warnings[0].code == "custom_page_limit_unpublished"
