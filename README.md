# kdp-cover-calculator

A small Python tool that calculates Amazon KDP paperback spine width and the full-wrap cover file: front, spine, and back, including bleed.

It uses the inch formulas and the trim and page-count tables on KDP Help. Figures were checked on 2026-12-01. KDP changes these pages. Confirm the file in KDP Print Previewer before you publish.

This project is not affiliated with Amazon.

## Install

The package is not on PyPI. Install it from a clone:

```bash
git clone https://github.com/JDRox/kdp-cover-calculator.git
cd kdp-cover-calculator
pip install .
```

Python 3.9 or newer. There are no runtime dependencies. The command is `kdp-cover` (or `python -m kdp_cover`).

## Example

A 300-page, 6 x 9 in book on white paper with a matte cover. Matte is recorded in the report and does not change the size. This is the worked example in KDP's December 2017 print guidelines: spine **0.6756 in**, full cover **12.9256 x 9.25 in**.

```bash
kdp-cover --pages 300 --trim 6x9 --paper white --finish matte
```

<!-- cli-sample: kdp-cover --pages 300 --trim 6x9 --paper white --finish matte -->
```text
KDP paperback cover

Pages:                300
Paper:                Black ink and white paper
Spine factor:         0.002252 in per page (KDP writes 0.0572 mm per page)
Trim:                 6 x 9 in (152.4 x 228.6 mm)
Trim class:           regular (large trim is wider than 6.12 in or taller than 9 in)
Marketplace:          amazon.com
Cover finish:         matte (does not change the dimensions)
Reading direction:    left to right

Spine width:          0.6756 in (17.160 mm)
Full cover:           12.9256 x 9.2500 in
                      328.310 x 234.950 mm
Bleed:                0.1250 in (3.175 mm) on the top, bottom, and outer edges
                      KDP also writes this bleed as 3.2 mm.

Cover width = bleed + trim width + spine + trim width + bleed
            = 0.1250 + 6.0000 + 0.6756 + 6.0000 + 0.1250
            = 12.9256 in
Cover height = bleed + trim height + bleed
             = 0.1250 + 9.0000 + 0.1250
             = 9.2500 in

Spine text:           allowed on an uploaded cover (79 or more pages)
Cover Creator:        allowed (80 or more pages)
Spine safe width:     0.5506 in (13.985 mm), after 0.0625 in inside each side
Cover safe area:      0.1250 in inside the trim, and 0.0625 in off the spine

Barcode:              suggested 2.0000 x 1.2000 in; minimum 1.4000 x 0.8000 in
                      at least 0.2500 in from the spine and the trim, on a white background
                      suggested box, origin bottom-left of the file, y upward:
                      x 3.8750 to 5.8750 in, y 0.3750 to 1.5750 in

Page count check:     300 is within 24-828 for this trim and paper
Interior margins:     gutter at least 0.5000 in; outside at least 0.2500 in
                      (0.3750 in outside if the interior file has bleed)
                      These are for the manuscript, for 151-300 pages.
Pixels at 300 DPI:    3878 x 2775 (nearest pixel; KDP checks the inch size)

Not affiliated with Amazon. Confirm the file in KDP Print Previewer before publishing.
Formulas from KDP Help, checked 2026-12-01.
```

`152.4 x 228.6 mm` is the same trim:

```bash
kdp-cover --pages 300 --width 152.4 --height 228.6 --unit mm --paper white
```

Add `--json` for the same result as JSON, including every rectangle. Add `--template cover-guide.pdf` for a two-page PDF: the wrap at actual size, then this report. The PDF is a guide, not a cover to upload.

```bash
kdp-cover --list-trims
kdp-cover --list-trims --marketplace jp
kdp-cover --list-papers
```

Exit codes: `0` when no published limit is broken, `1` when one is (the report is still printed), `2` when the input cannot be read.

## Library

```python
from decimal import Decimal

from kdp_cover import calculate, spine_width

cover = calculate(300, "6x9", paper="white", finish="matte")
cover.spine.inches          # Decimal("0.6756")
cover.full_width.inches      # Decimal("12.9256")
cover.full_height.inches     # Decimal("9.25")
cover.spine_text_allowed     # True
cover.ok                     # True

# page count times the factor, with no even-page rounding
spine_width(300, "cream").inches  # Decimal("0.75")
```

`calculate` accepts `trim="5.5x8.5"`, `trim="152.4x228.6mm"`, or `width` and `height` with `unit="in"`, `"mm"`, or `"cm"`. Paper names: `white`, `cream`, `groundwood`, `standard-color`, `premium-color` (`colour` spellings work). `finish` is `glossy` or `matte`. `marketplace` is `com` or `jp`. `reading_direction` is `ltr` or `rtl`.

Distances are `Decimal` inches. `.mm` is `inches * 25.4`. `cover.ok` is false when a published limit rejects the book; the geometry is still filled in, and `cover.errors` says why.

## Formulas

From [Create a Paperback Cover](https://kdp.amazon.com/en_US/help/topic/G201953020) and [Paperback Submission Guidelines](https://kdp.amazon.com/en_US/help/topic/G201857950):

```text
spine        = printed page count x inches per page
cover width  = 0.125 + trim width + spine + trim width + 0.125
cover height = 0.125 + trim height + 0.125
```

The bleed is 0.125 in on the top, bottom, and outer edges. There is no bleed between a cover panel and the spine. KDP also writes the bleed as 3.2 mm. 0.125 in is exactly 3.175 mm, and that is what this tool prints. The inch formulas are the ones that are calculated.

KDP rounds a manuscript up to an even page count. An odd `--pages` value is rounded up, the report says so, and the spine uses the even count. `spine_width()` returns the raw product if you want the unrounded multiplication.

| Paper | id | inches / page | mm / page as KDP writes it | 300-page spine |
| --- | --- | --- | --- | --- |
| Black ink, white paper | `white` | 0.002252 | 0.0572 | 0.6756 in |
| Black ink, cream paper | `cream` | 0.0025 | 0.0635 | 0.7500 in |
| Black ink, groundwood paper | `groundwood` | 0.00235 | 0.0596 | 0.7050 in |
| Standard color, white paper | `standard-color` | 0.002252 | 0.0572 | 0.6756 in |
| Premium color, white paper | `premium-color` | 0.002347 | 0.0596 | 0.7041 in |

White, cream, standard color, and premium color are from Create a Paperback Cover. Groundwood is from Paperback Submission Guidelines. Groundwood is included because KDP publishes a factor for it. Standard color uses the same 50-61 lb white paper as black-ink white books ([Print Options](https://kdp.amazon.com/en_US/help/topic/G201834180)), which is why it shares the white-paper factor.

Paperback Submission Guidelines still gives one "color paper" factor of 0.002347 in and does not split standard from premium. This tool follows the cover page, which does split them. The two pages disagree; that is called out here rather than averaged.

Glossy and matte are both 80 lb cover stock. The finish is not part of the spine formula.

## Spine text, safe area, barcode

Uploaded covers: KDP rejects spine text when the book has fewer than 79 pages ([Create a Paperback Cover](https://kdp.amazon.com/en_US/help/topic/G201953020)). The same page also says "more than 79 pages" and "at least 79 pages". Cover Creator and Cover Studio require 80. Because KDP prints an even page count, a book that will actually be printed has either 78 pages or fewer (no spine text) or 80 pages or more (spine text is allowed for an upload and for Cover Creator). Passing 79 rounds to 80 and says so.

Keep spine text 0.0625 in inside each edge of the spine. KDP writes that as 1.6 mm (exactly 1.5875 mm). The same 0.0625 in is the allowance for the fold. One sentence on the cover page equates "0.0125 in" with "3.2 mm". Those are not equal, so that sentence is not used.

Keep other text 0.125 in inside the trim, and 0.0625 in off the spine. Content that must not be trimmed stays 0.25 in from the outside edge of the full file, which is the same inset once bleed is included.

Barcode, from [Barcodes](https://kdp.amazon.com/en_US/help/topic/G5HDYGP4BXLX4RUW): suggested box 2 x 1.2 in, minimum box 1.4 x 0.8 in, at least 0.25 in from the spine and the trim, on white, in 100% black. The current page does not give an exact corner. The December 2017 guidelines put the bottom of the box 0.25 in above the bottom trim and the right edge 0.25 in left of the spine. That placement still meets the current "at least 0.25 in" rule, and it is the suggested box in the report. Right-to-left books put the back cover on the right of the wrap and the barcode on the spine side of that back cover.

The rectangle origin is the bottom-left of the full file, y upward.

Interior gutter and outside margins are included because they depend on the page count. They belong to the manuscript, not the cover. The table is on [Set Trim Size, Bleed, and Margins](https://kdp.amazon.com/en_US/help/topic/GVBQ3CMEQW3W2VL6). KDP's millimetre column there is rounded (0.375 in is 9.525 mm, which KDP writes as 9.6 mm).

## Trims and page counts

`kdp-cover --list-trims` prints every size this tool knows, with the minimum and maximum page count for each paper.

Sixteen sizes are from the amazon.com table and twelve from the amazon.co.jp table, both on [Print Options](https://kdp.amazon.com/en_US/help/topic/G201834180) and [Paperback Submission Guidelines](https://kdp.amazon.com/en_US/help/topic/G201857950). A trim wider than 6.12 in, or taller than 9 in, is a large trim (a different printing cost). 6 x 9 in is a regular trim: height of exactly 9 in is not "more than 9".

A custom size is allowed when the width is 4-8.5 in and the height is 6-11.69 in. Page-count limits for a size that is not in the table are not published. The tool then checks only the widest band published for that paper (for example 24-828 for white paper) and warns that being inside that band is not approval for the custom size.

Two table cells are blank, and the surrounding text says why:

* Standard color is not offered for 8.27 x 11.69 in ([Color Ink Options](https://kdp.amazon.com/en_US/help/topic/GX56BFPW4BKNPGFW)). On amazon.com, premium color at that size stops at 590 pages. On amazon.co.jp, premium color at that size stops at 780.
* Print Options says standard color is currently unavailable for Amazon.co.jp. The Japan table still prints 72-600 for most sizes. This tool follows the explicit sentence and marks standard color as not offered on `jp`. The numbers the table prints are in a comment in `src/kdp_cover/catalog.py`.

## Units

Calculations stay in inches. Millimetres in the output are `inches x 25.4`, not KDP's rounded parentheticals. Trim sizes are the inch values KDP prints. A size entered in millimetres or centimetres is matched to a listed trim when it is within 0.01 in, which covers the rounded centimetre column. The cover then uses the size you typed unless the match is exact (152.4 mm is exactly 6 in).

Pixel width and height at 300 DPI are rounded half up from the inch size. KDP checks the inches. 300 DPI is the minimum they state for cover images.

## Where the numbers come from

Checked 2026-12-01.

* [Create a Paperback Cover](https://kdp.amazon.com/en_US/help/topic/G201953020) — white, cream, standard color, and premium color factors; cover equations; bleed; spine text; 0.0625 in spine margin.
* [Paperback Submission Guidelines](https://kdp.amazon.com/en_US/help/topic/G201857950) — the same equations; groundwood factor 0.00235 in; even page counts; the page-count table.
* [Print Options](https://kdp.amazon.com/en_US/help/topic/G201834180) — paper weights; glossy and matte; custom trim range; large-trim rule; the Japan table.
* [Set Trim Size, Bleed, and Margins](https://kdp.amazon.com/en_US/help/topic/GVBQ3CMEQW3W2VL6) — trim list and interior margins.
* [Barcodes](https://kdp.amazon.com/en_US/help/topic/G5HDYGP4BXLX4RUW) — suggested and minimum barcode box, and the 0.25 in clearance.
* [Color Ink Options](https://kdp.amazon.com/en_US/help/topic/GX56BFPW4BKNPGFW) — standard color starts at 72 pages; standard color is not available at A4.
* [KDP Print Publishing Guidelines (PDF, December 2017)](https://m.media-amazon.com/images/G/01/kindle-publication/KDP_Print_Publishing_Guidelines_01_24_2018._CB1516837113_.pdf) — the 300-page worked example and the suggested barcode corner. Where this PDF disagrees with a current help page (one color factor, bleed written as 3 mm), the current help page wins.

The same notes are in `src/kdp_cover/constants.py` and `src/kdp_cover/catalog.py`.

## Roadmap

Good first issues, if you want somewhere to start:

* **Compare papers.** A `--compare` flag that prints the spine and full cover for every paper at one page count and trim. The factors are already in `kdp_cover.papers`.
* **CSV batch.** Read page count, trim, and paper from a CSV and write the cover size for each row. Decide what a row that fails validation should do.
* **SVG guide.** `kdp_cover.template` writes a PDF with the standard library. An SVG of the same rectangles would open in Inkscape. No extra dependencies.
* **Margins only.** `kdp-cover --margins 320` should print the interior gutter and outside minimums for that page count, without asking for a trim.

A larger change, not a first issue: hardcover covers. The spine and the hinge are different. Start from [Create a Hardcover Cover](https://kdp.amazon.com/en_US/help/topic/GDTKFJPNQCBTMRV6) and do not reuse the paperback factors.

See [CONTRIBUTING.md](CONTRIBUTING.md). Please don't invent a factor, a trim, or a page limit. If a help page is unclear, write the uncertainty down the way the A4 and Japan notes do.

## Development

```bash
pip install -e ".[dev]"
ruff check src tests
ruff format --check src tests
pytest
```

## License

[MIT](LICENSE).
