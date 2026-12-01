"""Paperback ink and paper options, and the spine factor for each.

Per-page thickness is the inch figure KDP publishes. The millimetre figure
stored alongside it is the parenthetical value KDP prints, which is rounded
and is not used for arithmetic.

Sources, checked 2026-12-01:

* Create a Paperback Cover
  https://kdp.amazon.com/en_US/help/topic/G201953020
  White 0.002252 in (0.0572 mm), cream 0.0025 in (0.0635 mm),
  premium color 0.002347 in (0.0596 mm), standard color 0.002252 in (0.0572 mm).

* Paperback Submission Guidelines
  https://kdp.amazon.com/en_US/help/topic/G201857950
  Groundwood 0.00235 in (0.0596 mm). The same page gives one "color paper"
  factor of 0.002347 in and does not split standard from premium. The cover
  page above does split them, and it matches the paper weights on Print
  Options: standard color uses the same 50-61 lb white paper as black-ink
  white paper, so it shares that spine factor. This package follows the
  cover page for standard versus premium color.

* Print Options
  https://kdp.amazon.com/en_US/help/topic/G201834180
  Paper weights and the glossy / matte cover finish. Finish is not an input
  to the spine formula.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from kdp_cover.errors import KdpInputError


class Paper(Enum):
    WHITE = "white"
    CREAM = "cream"
    GROUNDWOOD = "groundwood"
    STANDARD_COLOR = "standard-color"
    PREMIUM_COLOR = "premium-color"


@dataclass(frozen=True)
class PaperSpec:
    paper: Paper
    label: str
    inches_per_page: Decimal
    #: Parenthetical mm/page as KDP writes it. Not used for arithmetic.
    kdp_stated_mm_per_page: Decimal


PAPERS: dict[Paper, PaperSpec] = {
    Paper.WHITE: PaperSpec(
        Paper.WHITE,
        "Black ink and white paper",
        Decimal("0.002252"),
        Decimal("0.0572"),
    ),
    Paper.CREAM: PaperSpec(
        Paper.CREAM,
        "Black ink and cream paper",
        Decimal("0.0025"),
        Decimal("0.0635"),
    ),
    Paper.GROUNDWOOD: PaperSpec(
        Paper.GROUNDWOOD,
        "Black ink and groundwood paper",
        Decimal("0.00235"),
        Decimal("0.0596"),
    ),
    Paper.STANDARD_COLOR: PaperSpec(
        Paper.STANDARD_COLOR,
        "Standard color ink and white paper",
        Decimal("0.002252"),
        Decimal("0.0572"),
    ),
    Paper.PREMIUM_COLOR: PaperSpec(
        Paper.PREMIUM_COLOR,
        "Premium color ink and white paper",
        Decimal("0.002347"),
        Decimal("0.0596"),
    ),
}


_ALIASES = {
    "white": Paper.WHITE,
    "cream": Paper.CREAM,
    "groundwood": Paper.GROUNDWOOD,
    "ground-wood": Paper.GROUNDWOOD,
    "standard": Paper.STANDARD_COLOR,
    "standard-color": Paper.STANDARD_COLOR,
    "standard-colour": Paper.STANDARD_COLOR,
    "standardcolor": Paper.STANDARD_COLOR,
    "standardcolour": Paper.STANDARD_COLOR,
    "premium": Paper.PREMIUM_COLOR,
    "premium-color": Paper.PREMIUM_COLOR,
    "premium-colour": Paper.PREMIUM_COLOR,
    "premiumcolor": Paper.PREMIUM_COLOR,
    "premiumcolour": Paper.PREMIUM_COLOR,
}


def list_papers() -> tuple[PaperSpec, ...]:
    return tuple(PAPERS[paper] for paper in Paper)


def resolve_paper(value: Paper | str) -> PaperSpec:
    if isinstance(value, Paper):
        return PAPERS[value]
    key = value.strip().lower().replace("_", "-").replace(" ", "-")
    if key in {"color", "colour"}:
        raise KdpInputError("paper 'color' is ambiguous; use standard-color or premium-color")
    try:
        return PAPERS[_ALIASES[key]]
    except KeyError as exc:
        known = ", ".join(paper.value for paper in Paper)
        raise KdpInputError(f"unknown paper {value!r}; expected one of: {known}") from exc
