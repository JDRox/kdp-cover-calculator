"""CLI exit codes, JSON, and the README sample."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from kdp_cover import __version__

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = re.compile(r"<!-- cli-sample: (kdp-cover .+?) -->\n```text\n(.*?)```", re.DOTALL)


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "kdp_cover", *args],
        check=False,
        capture_output=True,
        text=True,
    )


def test_readme_samples_match_the_cli() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    samples = SAMPLE.findall(readme)
    assert samples, "README is missing a <!-- cli-sample: kdp-cover ... --> block"
    for command, expected in samples:
        args = command.split()[1:]
        completed = run(*args)
        assert completed.returncode == 0
        assert completed.stdout == expected
        assert completed.stderr == ""


def test_json_matches_the_worked_example() -> None:
    completed = run("--pages", "300", "--trim", "6x9", "--paper", "white", "--json")
    assert completed.returncode == 0
    payload = json.loads(completed.stdout)
    assert payload["ok"] is True
    assert payload["spine_width_in"] == "0.6756"
    assert payload["spine_width_mm"] == "17.16024"
    assert payload["full_cover_width_in"] == "12.9256"
    assert payload["full_cover_height_in"] == "9.25"
    assert payload["full_cover_width_mm"] == "328.31024"
    assert payload["bleed_mm"] == "3.175"
    assert payload["pixels_at_300_dpi"] == {"width": 3878, "height": 2775}
    assert payload["page_limits"]["minimum"] == 24
    assert payload["page_limits"]["maximum"] == 828
    assert payload["notices"] == []
    assert payload["cover_finish_affects_dimensions"] is False
    assert any(source["url"].endswith("G201953020") for source in payload["sources"])


def test_failure_still_prints_a_report_and_exits_1() -> None:
    completed = run("--pages", "900", "--trim", "6x9", "--paper", "cream")
    assert completed.returncode == 1
    assert "Errors:" in completed.stdout
    assert "0.7500" not in completed.stdout  # 900, not the 300-page example
    assert "Spine width:" in completed.stdout


def test_bad_input_exits_2_without_a_report() -> None:
    missing = run("--trim", "6x9")
    assert missing.returncode == 2
    assert missing.stdout == ""
    rejected = run("--pages", "0", "--trim", "6x9")
    assert rejected.returncode == 2
    assert "positive integer" in rejected.stderr
    unknown = run("--pages", "10", "--trim", "6x9", "--paper", "color")
    assert unknown.returncode == 2
    assert "ambiguous" in unknown.stderr


def test_lists_and_version() -> None:
    trims = run("--list-trims")
    assert trims.returncode == 0
    assert "6 x 9 in" in trims.stdout
    assert "not offered" in trims.stdout
    japan = run("--list-trims", "--marketplace", "jp")
    assert "4.06 x 7.17 in" in japan.stdout
    papers = run("--list-papers")
    assert "0.002252" in papers.stdout
    assert "0.002347" in papers.stdout
    assert "0.00235" in papers.stdout
    version = run("--version")
    assert version.returncode == 0
    assert __version__ in version.stdout
    help_text = run("--help")
    assert help_text.returncode == 0
    assert "6x9" in help_text.stdout


def test_list_flags_reject_a_book() -> None:
    completed = run("--list-trims", "--pages", "300", "--trim", "6x9")
    assert completed.returncode == 2


def test_package_version_matches_pyproject() -> None:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert f'version = "{__version__}"' in text
