"""Amazon KDP paperback spine and full-wrap cover calculator.

The formulas and the trim tables are the ones KDP publishes. See
``kdp_cover.constants`` for the help-page citations and the date they were
checked. This project is not affiliated with Amazon.
"""

from __future__ import annotations

from kdp_cover.calculate import calculate, spine_width
from kdp_cover.catalog import list_trims
from kdp_cover.errors import KdpInputError
from kdp_cover.models import CoverFinish, CoverResult, Marketplace, ReadingDirection
from kdp_cover.papers import Paper, list_papers

__version__ = "0.1.0"

__all__ = [
    "CoverFinish",
    "CoverResult",
    "KdpInputError",
    "Marketplace",
    "Paper",
    "ReadingDirection",
    "__version__",
    "calculate",
    "list_papers",
    "list_trims",
    "spine_width",
]
