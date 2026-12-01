"""Errors for input this package cannot calculate."""

from __future__ import annotations


class KdpInputError(ValueError):
    """The request is not a calculation KDP's formulas can be applied to.

    A book that KDP would reject (page count, trim, or paper) is not this
    error. Those results still carry dimensions, plus an error notice.
    """
