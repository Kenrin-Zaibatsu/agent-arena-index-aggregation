"""Shared by the two report modules: the guard and the number formats."""
from __future__ import annotations

import math
from fractions import Fraction


class ReportError(RuntimeError):
    """A sentence of the report would not be true of the results."""


def _require(condition: bool, sentence: str) -> None:
    if not condition:
        raise ReportError(f"the results no longer support: {sentence}")


def _both_sides(spread: dict) -> bool:
    """Drawn values minus their printed labels: some above zero, some below, and all within half a point."""
    half = Fraction(1, 2)
    return -half < spread["min"] and spread["min"] < 0 and spread["max"] > 0 and spread["max"] < half


def _d(x, places: int = 2) -> str:
    return f"{float(x):.{places}f}"


def _signed(x, places: int = 2) -> str:
    return f"{float(x):+.{places}f}".replace("-", "\u2212")


def _down(x, places: int = 2) -> str:
    """Rounded down. For an end that a sentence calls “at least”, or the upper end of a range said to fit."""
    scale = 10 ** places
    return f"{math.floor(Fraction(x) * scale) / scale:.{places}f}"


def _up(x, places: int = 2) -> str:
    """Rounded up. For an end that a sentence calls “at most”, or the lower end of a range said to fit."""
    scale = 10 ** places
    return f"{math.ceil(Fraction(x) * scale) / scale:.{places}f}"
