"""Full-wrap rectangles from a trim size and a spine width.

Cover width and height, from Create a Paperback Cover and Paperback
Submission Guidelines:

    cover width  = bleed + back cover + spine + front cover + bleed
    cover height = bleed + trim height + bleed

The back-cover and front-cover widths are the trim width. Bleed is 0.125 in
on the top, bottom, and outer edges. There is no bleed between a cover panel
and the spine.

Barcode placement uses the December 2017 publishing guidelines for the
left-to-right case (bottom of the box 0.25 in above the bottom trim, right
edge 0.25 in left of the spine). That box meets the current barcode page's
"at least 0.25 in from the spine and the trim" rule. Right-to-left books put
the back cover on the right of the wrap; the box is mirrored so it sits in
the lower-left of that back cover, 0.25 in off the spine.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from kdp_cover.constants import (
    BARCODE_CLEARANCE_IN,
    BARCODE_MINIMUM_HEIGHT_IN,
    BARCODE_MINIMUM_WIDTH_IN,
    BARCODE_SUGGESTED_HEIGHT_IN,
    BARCODE_SUGGESTED_WIDTH_IN,
    BLEED_IN,
    COVER_SAFE_INSET_IN,
    SPINE_MARGIN_IN,
)
from kdp_cover.models import ReadingDirection, Rect
from kdp_cover.units import Length, length_in


@dataclass(frozen=True)
class CoverGeometry:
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

    @property
    def barcode_fits(self) -> bool:
        """True when the suggested box keeps 0.25 in from the spine and trim."""
        return _barcode_fits(self.back_trim, self.barcode_suggested)


def build_geometry(
    *,
    trim_width: Length,
    trim_height: Length,
    spine: Length,
    reading_direction: ReadingDirection,
) -> CoverGeometry:
    bleed = length_in(BLEED_IN)
    if reading_direction is ReadingDirection.LTR:
        back = _panel(bleed, bleed, trim_width, trim_height)
        spine_rect = _panel(back.right, bleed, spine, trim_height)
        front = _panel(spine_rect.right, bleed, trim_width, trim_height)
        back_outside_on_left = True
        front_outside_on_left = False
    else:
        front = _panel(bleed, bleed, trim_width, trim_height)
        spine_rect = _panel(front.right, bleed, spine, trim_height)
        back = _panel(spine_rect.right, bleed, trim_width, trim_height)
        front_outside_on_left = True
        back_outside_on_left = False

    # Panels start one bleed in from the left. The right edge of the file is
    # one bleed past the rightmost panel. Top and bottom bleed match.
    full_width = _right_edge(back, spine_rect, front) + bleed
    full_height = bleed + trim_height + bleed

    return CoverGeometry(
        bleed=bleed,
        full_width=full_width,
        full_height=full_height,
        back_trim=back,
        spine_trim=spine_rect,
        front_trim=front,
        back_safe=_safe(back, outside_on_left=back_outside_on_left),
        front_safe=_safe(front, outside_on_left=front_outside_on_left),
        spine_safe=_spine_safe(spine_rect),
        barcode_suggested=_barcode(back, reading_direction, suggested=True),
        barcode_minimum=_barcode(back, reading_direction, suggested=False),
    )


def _panel(x: Length, y: Length, width: Length, height: Length) -> Rect:
    return Rect(x, y, width, height)


def _right_edge(*rects: Rect) -> Length:
    edge = rects[0].right
    for rect in rects[1:]:
        if rect.right.inches > edge.inches:
            edge = rect.right
    return edge


def _safe(panel: Rect, *, outside_on_left: bool) -> Rect:
    side = length_in(COVER_SAFE_INSET_IN)
    spine_gap = length_in(SPINE_MARGIN_IN)
    if outside_on_left:
        x = panel.x + side
        width = panel.width - side - spine_gap
    else:
        x = panel.x + spine_gap
        width = panel.width - spine_gap - side
    y = panel.y + side
    height = panel.height - side - side
    return Rect(x, y, _at_least_zero(width), _at_least_zero(height))


def _spine_safe(spine: Rect) -> Rect:
    margin = length_in(SPINE_MARGIN_IN)
    vertical = length_in(COVER_SAFE_INSET_IN)
    width = _at_least_zero(Length(spine.width.inches - margin.inches - margin.inches))
    height = _at_least_zero(spine.height - vertical - vertical)
    return Rect(spine.x + margin, spine.y + vertical, width, height)


def _barcode(back: Rect, direction: ReadingDirection, *, suggested: bool) -> Rect:
    clearance = length_in(BARCODE_CLEARANCE_IN)
    if suggested:
        box_width = length_in(BARCODE_SUGGESTED_WIDTH_IN)
        box_height = length_in(BARCODE_SUGGESTED_HEIGHT_IN)
    else:
        box_width = length_in(BARCODE_MINIMUM_WIDTH_IN)
        box_height = length_in(BARCODE_MINIMUM_HEIGHT_IN)
    bottom = back.y + clearance
    # Left-to-right: the spine is the right edge of the back panel, and the
    # 2017 guide puts the barcode's right edge 0.25 in left of that spine.
    # Right-to-left: the spine is the left edge of the back panel.
    if direction is ReadingDirection.LTR:
        right = back.right - clearance
        left = Length(right.inches - box_width.inches)
    else:
        left = back.x + clearance
    return Rect(left, bottom, box_width, box_height)


def _at_least_zero(length: Length) -> Length:
    if length.inches < 0:
        return length_in(Decimal("0"))
    return length


def _barcode_fits(back: Rect, box: Rect) -> bool:
    clearance = BARCODE_CLEARANCE_IN
    inside = (
        box.x.inches >= back.x.inches + clearance
        and box.right.inches <= back.right.inches - clearance
        and box.y.inches >= back.y.inches + clearance
        and box.top.inches <= back.top.inches - clearance
    )
    return inside
