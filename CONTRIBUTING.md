# Contributing

Thanks for helping. The useful change is usually a small one: a trim KDP has added, a factor KDP has changed, or a report that is easier to read.

## Setup

Python 3.9 or newer.

```bash
pip install -e ".[dev]"
ruff check src tests
ruff format --check src tests
pytest
```

GitHub Actions runs Ruff, then pytest on Python 3.9, 3.10, 3.11, 3.12, and 3.13.

## Numbers come from KDP Help

Do not invent a spine factor, a bleed, a trim size, or a page-count limit.

* Put the inch figure KDP prints into `src/kdp_cover/constants.py` or `src/kdp_cover/catalog.py`.
* Name the help page and the URL in a comment next to the change.
* Keep arithmetic in inches. Convert to millimetres with `25.4`. KDP's parenthetical millimetres are rounded; do not multiply by those.
* If two help pages disagree, follow the more specific current page and say so in the comment and in the README. Do not average them.
* Add a test that fails if the number changes. The 300-page, 6 x 9 in, white-paper case (spine 0.6756 in, cover 12.9256 x 9.25 in) is the regression check for the basic formula.
* If you change CLI text that the README shows, update the sample. `tests/test_cli.py` compares that sample to `kdp-cover`.

The date the pages were checked is `CHECKED_ON` in `src/kdp_cover/constants.py`. Update it when you re-read a page, including in the README.

## Code

* Library code lives in `src/kdp_cover`. Tests live in `tests`.
* No runtime dependencies. The PDF guide uses the standard library on purpose.
* Stay compatible with Python 3.9. No `match` statements, and no `X | Y` unions on values that exist at runtime without `from __future__ import annotations`.
* `ruff format` is the formatter. Line length is 100.

## Pull requests

* Describe which help page you used.
* Add a line to `CHANGELOG.md` under the next version.
* This project is not affiliated with Amazon. Don't add badges, download counts, or wording that implies otherwise.
