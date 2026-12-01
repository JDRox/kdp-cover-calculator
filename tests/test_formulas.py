"""Spine factors and the cover equations KDP publishes.

The 300-page, 6 x 9 in, white-paper case is the worked example in the
December 2017 KDP Print Publishing Guidelines: spine 0.6756 in, cover
12.9256 x 9.25 in.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from kdp_cover import calculate, spine_width
from kdp_cover.constants import BLEED_IN
from kdp_cover.errors import KdpInputError
from kdp_cover.papers import PAPERS, Paper
from kdp_cover.report import render_text
from kdp_cover.units import MM_PER_INCH, format_in

# Official inch factors. KDP's parenthetical millimetres are rounded and are
# not the arithmetic inputs.
FACTORS = {
    Paper.WHITE: Decimal("0.002252"),
    Paper.CREAM: Decimal("0.0025"),
    Paper.GROUNDWOOD: Decimal("0.00235"),
    Paper.STANDARD_COLOR: Decimal("0.002252"),
    Paper.PREMIUM_COLOR: Decimal("0.002347"),
}


def test_published_spine_factors() -> None:
    for paper, factor in FACTORS.items():
        assert PAPERS[paper].inches_per_page == factor


def test_standard_color_matches_white_paper_and_premium_does_not() -> None:
    assert FACTORS[Paper.STANDARD_COLOR] == FACTORS[Paper.WHITE]
    assert FACTORS[Paper.PREMIUM_COLOR] != FACTORS[Paper.WHITE]
    assert FACTORS[Paper.GROUNDWOOD] != FACTORS[Paper.PREMIUM_COLOR]
    # KDP prints 0.0596 mm for both, even though the inch factors differ.
    assert (
        PAPERS[Paper.GROUNDWOOD].kdp_stated_mm_per_page
        == PAPERS[Paper.PREMIUM_COLOR].kdp_stated_mm_per_page
        == Decimal("0.0596")
    )


@pytest.mark.parametrize("paper", list(Paper))
@pytest.mark.parametrize("pages", [1, 24, 79, 80, 300, 828])
def test_raw_spine_is_the_product(paper: Paper, pages: int) -> None:
    assert spine_width(pages, paper).inches == FACTORS[paper] * pages


def test_kdp_worked_example_300_page_white_6x9() -> None:
    cover = calculate(300, "6x9", paper="white", finish="matte")
    assert cover.ok
    assert cover.notices == ()
    assert cover.page_count == 300
    assert cover.spine.inches == Decimal("0.6756")
    assert cover.full_width.inches == Decimal("12.9256")
    assert cover.full_height.inches == Decimal("9.25")
    assert cover.bleed.inches == BLEED_IN == Decimal("0.125")
    assert cover.spine.mm == Decimal("0.6756") * Decimal("25.4")
    # The 2017 PDF also multiplies the rounded 0.0572 mm factor and prints
    # 17.16 mm. That is a different number from the inch result.
    assert cover.spine.mm != Decimal("300") * Decimal("0.0572")
    assert cover.pixels_width == 3878
    assert cover.pixels_height == 2775
    assert cover.spine_text_allowed is True
    assert cover.cover_creator_spine_text_allowed is True
    assert cover.large_trim is False
    assert cover.finish is not None and cover.finish.value == "matte"


@pytest.mark.parametrize(
    ("paper", "spine"),
    [
        ("white", Decimal("0.6756")),
        ("cream", Decimal("0.75")),
        ("groundwood", Decimal("0.705")),
        ("standard-color", Decimal("0.6756")),
        ("premium-color", Decimal("0.7041")),
        ("premium-colour", Decimal("0.7041")),
    ],
)
def test_300_page_spines(paper: str, spine: Decimal) -> None:
    cover = calculate(300, "6x9", paper=paper)
    assert cover.spine.inches == spine
    assert cover.full_width.inches == Decimal("12.25") + spine
    assert cover.full_height.inches == Decimal("9.25")


@pytest.mark.parametrize("paper", list(Paper))
@pytest.mark.parametrize("pages", [24, 80, 151, 300, 590])
@pytest.mark.parametrize("trim", ["5x8", "6x9", "8.5x11", "8.25x6"])
def test_cover_equation_holds_when_limits_fail_too(paper: Paper, pages: int, trim: str) -> None:
    cover = calculate(pages, trim, paper=paper)
    printed = pages if pages % 2 == 0 else pages + 1
    assert cover.page_count == printed
    assert cover.spine.inches == FACTORS[paper] * printed
    assert cover.full_width.inches == (
        cover.bleed.inches * 2 + cover.trim_width.inches * 2 + cover.spine.inches
    )
    assert cover.full_height.inches == cover.bleed.inches * 2 + cover.trim_height.inches
    assert cover.spine.mm == cover.spine.inches * MM_PER_INCH
    assert cover.full_width.mm == cover.full_width.inches * MM_PER_INCH


def test_odd_page_count_uses_the_next_even_number() -> None:
    cover = calculate(301, "6x9", paper="white")
    assert cover.page_count_entered == 301
    assert cover.page_count == 302
    assert cover.page_count_was_rounded_up is True
    assert cover.spine.inches == Decimal("302") * Decimal("0.002252")
    assert spine_width(301, "white").inches == Decimal("301") * Decimal("0.002252")
    assert [notice.code for notice in cover.warnings] == ["odd_page_count"]
    assert cover.ok


def test_seventy_nine_pages_prints_as_eighty_so_both_spine_rules_allow_text() -> None:
    # Printed books are even. 79 is rounded to 80, which clears both the
    # uploaded-cover minimum (79) and the Cover Creator minimum (80).
    cover = calculate(79, "6x9")
    assert cover.page_count == 80
    assert cover.spine_text_allowed is True
    assert cover.cover_creator_spine_text_allowed is True
    assert spine_width(79, "white").inches == Decimal("79") * Decimal("0.002252")


def test_seventy_eight_pages_cannot_carry_spine_text() -> None:
    cover = calculate(78, "6x9")
    assert cover.page_count == 78
    assert cover.spine_text_allowed is False
    assert cover.cover_creator_spine_text_allowed is False
    assert cover.ok


def test_cover_finish_does_not_change_dimensions() -> None:
    bare = calculate(300, "6x9")
    glossy = calculate(300, "6x9", finish="glossy")
    matte = calculate(300, "6x9", finish="mat")
    assert bare.finish is None
    assert glossy.spine == matte.spine == bare.spine
    assert glossy.full_width == matte.full_width == bare.full_width
    assert glossy.full_height == matte.full_height == bare.full_height


def test_reading_direction_does_not_change_the_file_size() -> None:
    ltr = calculate(300, "6x9", reading_direction="ltr")
    rtl = calculate(300, "6x9", reading_direction="rtl")
    assert ltr.full_width == rtl.full_width
    assert ltr.full_height == rtl.full_height
    assert ltr.barcode_suggested.x != rtl.barcode_suggested.x
    assert ltr.front_trim.x.inches > ltr.back_trim.x.inches
    assert rtl.front_trim.x.inches < rtl.back_trim.x.inches


def test_report_formula_lines_add_up() -> None:
    text = render_text(calculate(81, "5.5x8.5", paper="cream"))
    lines = text.splitlines()
    sums = [
        (index, line)
        for index, line in enumerate(lines)
        if line.startswith("            = ") and "+" in line
    ]
    assert len(sums) == 1
    index, line = sums[0]
    parts = [Decimal(piece) for piece in line.split("=", 1)[1].split("+")]
    total = sum(parts, Decimal("0"))
    assert lines[index + 1] == f"            = {format_in(total)} in"
    assert "Warnings:" in text
    assert "Errors:" not in text


def test_happy_path_report_is_ascii_and_has_no_notices() -> None:
    text = render_text(calculate(300, "6x9", paper="white", finish="matte"))
    text.encode("ascii")
    assert "Errors:" not in text
    assert "Warnings:" not in text
    assert "0.6756" in text
    assert "12.9256" in text
    assert "9.2500" in text


@pytest.mark.parametrize(
    "pages",
    [True, False, 0, -4, 1.5, "300"],
)
def test_page_count_must_be_a_positive_integer(pages: object) -> None:
    with pytest.raises(KdpInputError):
        calculate(pages, "6x9")  # type: ignore[arg-type]


def test_ambiguous_color_and_unknown_paper() -> None:
    with pytest.raises(KdpInputError, match="standard-color or premium-color"):
        calculate(300, "6x9", paper="colour")
    with pytest.raises(KdpInputError, match="unknown paper"):
        calculate(300, "6x9", paper="parchment")
