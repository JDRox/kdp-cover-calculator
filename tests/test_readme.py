"""The README cites the same help pages and factors the code uses."""

from __future__ import annotations

from pathlib import Path

from kdp_cover.constants import CHECKED_ON, SOURCES
from kdp_cover.papers import list_papers
from kdp_cover.units import format_number

ROOT = Path(__file__).resolve().parents[1]


def test_readme_cites_every_source_and_factor() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert CHECKED_ON in readme
    for source in SOURCES:
        assert source.url in readme
    for spec in list_papers():
        assert format_number(spec.inches_per_page, 6) in readme
    assert "not affiliated" in readme.lower() or "Not affiliated" in readme
    assert "PyPI" in readme
    for name in ("CONTRIBUTING.md", "CHANGELOG.md"):
        assert (ROOT / name).is_file()
