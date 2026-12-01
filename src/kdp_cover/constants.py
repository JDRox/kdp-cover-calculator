"""Published KDP paperback figures used by the calculator.

Checked against KDP Help on 2026-12-01. Inch values are the inputs to the
formulas. Where a help page also prints millimetres, that figure is recorded
next to the constant as documentation; conversion for output uses 25.4.

Create a Paperback Cover
https://kdp.amazon.com/en_US/help/topic/G201953020

* Cover width = bleed + back cover width + spine width + front cover width + bleed
* Cover height = bleed + trim height + bleed
* Bleed 0.125 in, which KDP also writes as 3.2 mm (exactly 3.175 mm).
* Spine text: the rejection rule is "less than 79 pages". The same page also
  says "more than 79 pages" and "at least 79 pages". Cover Creator and Cover
  Studio require 80. This package treats an uploaded cover as eligible at 79
  and records 80 for Cover Creator.
* Spine text stays 0.0625 in (KDP writes 1.6 mm; exactly 1.5875 mm) inside
  each edge of the spine. The same allowance is the fold-line variance.
* The page also says the spine may shift "0.0125 in (3.2 mm)". Those two
  quantities are not equal (0.0125 in is 0.3175 mm; 3.2 mm is about 0.126 in).
  That sentence is not used. The explicit 0.0625 in spine margin is.
* Cover text stays at least 0.125 in inside the trim. Content that should not
  be trimmed stays at least 0.25 in from the outside edge of the file, which
  is the same inset once the 0.125 in bleed is included.

Paperback Submission Guidelines
https://kdp.amazon.com/en_US/help/topic/G201857950

* Same cover equations, bleed, and 0.0625 in spine margin.
* "We'll calculate your page count based on your manuscript file, rounding up
  to an even number if necessary."
* Page-count table transcribed in ``catalog.py``.
* Minimum page count 24, except where a paper's own row says otherwise
  (standard color is 72).

Print Options
https://kdp.amazon.com/en_US/help/topic/G201834180

* Custom trim: width 4-8.5 in, height 6-11.69 in.
* Large trim: width more than 6.12 in, or height more than 9 in. Height of
  exactly 9 in (the 6 x 9 trim) is a regular trim.
* Cover stock is 80 lb. Glossy and matte do not change the spine factor.
* Japan trim table transcribed in ``catalog.py``. The page says standard
  color is currently unavailable for Amazon.co.jp.

Set Trim Size, Bleed, and Margins
https://kdp.amazon.com/en_US/help/topic/GVBQ3CMEQW3W2VL6

* Interior margin table below.
* Repeats the trim and page-count tables, including the blank standard-color
  cell for 8.27 x 11.69 in.

Barcodes
https://kdp.amazon.com/en_US/help/topic/G5HDYGP4BXLX4RUW

* Suggested barcode 2 x 1.2 in (KDP writes 50.8 x 30.5 mm).
* Minimum barcode 1.4 x 0.8 in (KDP writes 35.56 x 20.3 mm). KDP prints the
  minimum height as ".8".
* At least 0.25 in from the spine and from the trim (KDP writes 6.3 mm here;
  elsewhere it writes 6.4 mm for 0.25 in). Exact 0.25 in is 6.35 mm.
* White background, 100% black.

Color Ink Options
https://kdp.amazon.com/en_US/help/topic/GX56BFPW4BKNPGFW

* Standard color minimum 72 pages; premium color minimum 24.
* "Standard color is not available for the A4 paper size, 8.27 x 11.69 in."

KDP Print Publishing Guidelines (PDF, December 2017)
https://m.media-amazon.com/images/G/01/kindle-publication/KDP_Print_Publishing_Guidelines_01_24_2018._CB1516837113_.pdf

* Worked example used as a regression check: 300 pages, 6 x 9 in, white
  paper, spine 0.6756 in, cover 12.9256 x 9.25 in.
* Places the barcode with its bottom 0.25 in above the bottom trim and its
  right edge 0.25 in left of the spine. The current barcode page only says
  "at least" 0.25 in, so this package uses the 2017 coordinates as the
  suggested box (they satisfy the current minimum) and says so in the report.
* Where the PDF disagrees with current help (one color factor, bleed written
  as 3 mm), the current help pages win.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

CHECKED_ON = "2026-12-01"

# 0.125 in. KDP writes "3.2 mm"; 0.125 * 25.4 = 3.175.
BLEED_IN = Decimal("0.125")
BLEED_MM_AS_KDP_WRITES_IT = Decimal("3.2")

# Text inset inside the trim line on the front and back cover.
COVER_SAFE_INSET_IN = Decimal("0.125")

# Space between spine text and each edge of the spine, and the fold variance.
SPINE_MARGIN_IN = Decimal("0.0625")

# Uploaded-cover rule. Cover Creator / Cover Studio use 80.
SPINE_TEXT_MIN_PAGES = 79
COVER_CREATOR_SPINE_TEXT_MIN_PAGES = 80

BARCODE_SUGGESTED_WIDTH_IN = Decimal("2")
BARCODE_SUGGESTED_HEIGHT_IN = Decimal("1.2")
BARCODE_MINIMUM_WIDTH_IN = Decimal("1.4")
BARCODE_MINIMUM_HEIGHT_IN = Decimal("0.8")
BARCODE_CLEARANCE_IN = Decimal("0.25")

# Recommended minimum image resolution on the cover help page. Pixel counts
# derived from it are a convenience; KDP checks the inch size.
RECOMMENDED_DPI = 300

# Print Options: large when width is greater than 6.12 or height is greater
# than 9. Equal to either boundary is still a regular trim.
LARGE_TRIM_WIDTH_OVER_IN = Decimal("6.12")
LARGE_TRIM_HEIGHT_OVER_IN = Decimal("9")

# Print Options: custom paperback trim range, inclusive.
CUSTOM_WIDTH_MIN_IN = Decimal("4")
CUSTOM_WIDTH_MAX_IN = Decimal("8.5")
CUSTOM_HEIGHT_MIN_IN = Decimal("6")
CUSTOM_HEIGHT_MAX_IN = Decimal("11.69")

# A named trim entered in mm/cm can be a few thousandths of an inch off the
# published inch size because KDP rounds the centimetre column. 0.01 in is
# less than half the gap between the closest listed trims.
CATALOG_MATCH_TOLERANCE_IN = Decimal("0.01")
CATALOG_EXACT_TOLERANCE_IN = Decimal("0.0001")


@dataclass(frozen=True)
class Source:
    title: str
    url: str
    used_for: str


SOURCES: tuple[Source, ...] = (
    Source(
        "Create a Paperback Cover",
        "https://kdp.amazon.com/en_US/help/topic/G201953020",
        "Spine factors for white, cream, standard color, and premium color; "
        "cover equations; bleed; spine text; spine margin.",
    ),
    Source(
        "Paperback Submission Guidelines",
        "https://kdp.amazon.com/en_US/help/topic/G201857950",
        "Cover equations; groundwood spine factor; even page counts; "
        "page-count table; outside-edge clearance.",
    ),
    Source(
        "Print Options",
        "https://kdp.amazon.com/en_US/help/topic/G201834180",
        "Paper weights; glossy and matte cover finish; custom trim range; "
        "large-trim rule; Japan trim table.",
    ),
    Source(
        "Set Trim Size, Bleed, and Margins",
        "https://kdp.amazon.com/en_US/help/topic/GVBQ3CMEQW3W2VL6",
        "Trim list; interior margin table; bleed.",
    ),
    Source(
        "Barcodes",
        "https://kdp.amazon.com/en_US/help/topic/G5HDYGP4BXLX4RUW",
        "Suggested and minimum barcode box; 0.25 in clearance.",
    ),
    Source(
        "Color Ink Options",
        "https://kdp.amazon.com/en_US/help/topic/GX56BFPW4BKNPGFW",
        "Standard color minimum of 72 pages; standard color unavailable at A4.",
    ),
    Source(
        "KDP Print Publishing Guidelines (December 2017)",
        "https://m.media-amazon.com/images/G/01/kindle-publication/"
        "KDP_Print_Publishing_Guidelines_01_24_2018._CB1516837113_.pdf",
        "Worked 300-page example and the suggested barcode coordinates. "
        "Current help pages win where this PDF disagrees.",
    ),
)


# Interior margins by printed page count.
# Set Trim Size, Bleed, and Margins, and Paperback Submission Guidelines.
# Columns: first page, last page, gutter in, outside in, outside-with-bleed in.
# KDP's parenthetical millimetres (9.6, 12.7, 15.9, 19.1, 22.3, 6.4) are
# rounded. 0.375 in is exactly 9.525 mm, not 9.6.
INTERIOR_MARGIN_BANDS: tuple[tuple[int, int, str, str, str], ...] = (
    (24, 150, "0.375", "0.25", "0.375"),
    (151, 300, "0.5", "0.25", "0.375"),
    (301, 500, "0.625", "0.25", "0.375"),
    (501, 700, "0.75", "0.25", "0.375"),
    (701, 828, "0.875", "0.25", "0.375"),
)
