"""Formatting helpers matching the en-GB strings used by the frontend fixtures."""

from __future__ import annotations


def money(value: float) -> str:
    """Whole-pound currency with thousands separators, e.g. ``£8,887,209``."""

    return f"£{value:,.0f}"


def amount(value: float, digits: int = 2) -> str:
    """Fixed-decimal number with thousands separators."""

    return f"{value:,.{digits}f}"


def pct(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f}%"
