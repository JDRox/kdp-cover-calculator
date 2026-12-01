"""The trim catalog stays faithful to the help-page tables."""

from __future__ import annotations

from decimal import Decimal
from itertools import combinations

from kdp_cover.catalog import TRIMS, is_large_trim, list_trims, within_custom_range
from kdp_cover.constants import (
    CUSTOM_HEIGHT_MAX_IN,
    CUSTOM_HEIGHT_MIN_IN,
    CUSTOM_WIDTH_MAX_IN,
    CUSTOM_WIDTH_MIN_IN,
    SOURCES,
)
from kdp_cover.models import Marketplace
from kdp_cover.papers import Paper
from kdp_cover.report import render_trim_table


def test_marketplace_counts() -> None:
    assert len(list_trims("com")) == 16
    assert len(list_trims("jp")) == 12
    assert len(TRIMS) == 28


def test_every_listed_trim_is_inside_the_custom_range() -> None:
    for spec in TRIMS:
        assert within_custom_range(spec.width_in, spec.height_in)
        assert CUSTOM_WIDTH_MIN_IN <= spec.width_in <= CUSTOM_WIDTH_MAX_IN
        assert CUSTOM_HEIGHT_MIN_IN <= spec.height_in <= CUSTOM_HEIGHT_MAX_IN


def test_listed_trims_are_farther_apart_than_the_match_tolerance() -> None:
    for marketplace in ("com", "jp"):
        specs = list_trims(marketplace)
        for left, right in combinations(specs, 2):
            gap = max(abs(left.width_in - right.width_in), abs(left.height_in - right.height_in))
            assert gap > Decimal("0.02")


def test_large_trim_flag_matches_the_published_rule() -> None:
    regular = {
        ("com", "5", "8"),
        ("com", "5.06", "7.81"),
        ("com", "5.25", "8"),
        ("com", "5.5", "8.5"),
        ("com", "6", "9"),
        ("jp", "4.06", "7.17"),
        ("jp", "4.13", "6.81"),
        ("jp", "4.41", "6.85"),
        ("jp", "5", "7.4"),
        ("jp", "5.04", "7.17"),
        ("jp", "5.83", "8.27"),
        ("jp", "5.98", "8.58"),
        ("jp", "5.98", "8.94"),
    }
    for spec in TRIMS:
        key = (spec.marketplace, format(spec.width_in, "f"), format(spec.height_in, "f"))
        assert spec.large is (key not in regular)
        assert spec.large is is_large_trim(spec.width_in, spec.height_in)


def test_standard_color_is_absent_where_the_help_pages_say_so() -> None:
    for spec in TRIMS:
        band = spec.limits[Paper.STANDARD_COLOR]
        if spec.marketplace == "jp" or (
            spec.width_in == Decimal("8.27") and spec.height_in == Decimal("11.69")
        ):
            assert band is None
        else:
            assert band == (72, 600)


def test_a4_premium_bands_differ_by_marketplace() -> None:
    com = next(
        spec
        for spec in list_trims("com")
        if spec.width_in == Decimal("8.27") and spec.height_in == Decimal("11.69")
    )
    jp = next(
        spec
        for spec in list_trims("jp")
        if spec.width_in == Decimal("8.27") and spec.height_in == Decimal("11.69")
    )
    assert com.limits[Paper.PREMIUM_COLOR] == (24, 590)
    assert jp.limits[Paper.PREMIUM_COLOR] == (24, 780)
    assert com.limits[Paper.WHITE] == (24, 780)
    assert com.limits[Paper.CREAM] == (24, 730)
    assert com.limits[Paper.GROUNDWOOD] == (24, 764)


def test_trim_table_marks_a4_standard_color_and_has_no_trailing_space() -> None:
    text = render_trim_table(Marketplace.COM)
    a4 = next(line for line in text.splitlines() if line.startswith("8.27 x 11.69 in"))
    assert "large" in a4
    assert "not offered" in a4
    assert a4.rstrip().endswith("24-590")
    assert "24-780" in a4 and "24-730" in a4 and "24-764" in a4
    assert all(not line.endswith(" ") for line in text.splitlines())
    japan = render_trim_table(Marketplace.JP)
    assert "currently unavailable" in japan
    assert "not offered" in japan


def test_sources_are_https_help_pages() -> None:
    urls = [source.url for source in SOURCES]
    assert len(urls) == len(set(urls))
    assert any(url.endswith("G201953020") for url in urls)
    assert any(url.endswith("G201857950") for url in urls)
    assert all(url.startswith("https://") for url in urls)
