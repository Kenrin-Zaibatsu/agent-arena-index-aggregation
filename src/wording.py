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


def _listed(items: list[str]) -> str:
    """“a”, “a and b”, “a, b and c”, and nothing for no items."""
    return " and ".join(filter(None, [", ".join(items[:-1]), *items[-1:]]))


def _d(x, places: int = 2) -> str:
    return f"{float(x):.{places}f}"


def _signed(x, places: int = 2) -> str:
    return f"{float(x):+.{places}f}".replace("-", "\u2212")


def _steps(count: int, places: int) -> str:
    """`count` steps of the last of this many decimals, written out digit by digit.

    The count is a whole number, and no division is made: a quotient worked out in binary
    floating point can lose the last step of a large number or of one with many decimals.
    """
    whole, rest = divmod(abs(count), 10 ** places)
    return ("-" if count < 0 else "") + str(whole) + (f".{rest:0{places}d}" if places else "")


def _down(x, places: int = 2) -> str:
    """Rounded down. For an end that a sentence calls “at least”, or the upper end of a range said to fit."""
    return _steps(math.floor(Fraction(x) * 10 ** places), places)


def _up(x, places: int = 2) -> str:
    """Rounded up. For an end that a sentence calls “at most”, or the lower end of a range said to fit."""
    return _steps(math.ceil(Fraction(x) * 10 ** places), places)


def _above(x, places: int = 2) -> str:
    """The smallest number with this many decimals that is larger than x.

    `_up` leaves a number that already has this many decimals as it is. That is wrong where
    x itself does not do: a tolerance that has to be exceeded, or the lower end of a range
    when that end does not fit.
    """
    return _steps(math.floor(Fraction(x) * 10 ** places) + 1, places)


def _below(x, places: int = 2) -> str:
    """The largest number with this many decimals that is smaller than x: for “more than”, and for
    the upper end of a range when that end does not fit."""
    return _steps(math.ceil(Fraction(x) * 10 ** places) - 1, places)


def _inward(low, high, places: int, excluded: str | None = None) -> tuple[str, str]:
    """The two ends of a range of values that fit, each rounded inward to this many decimals.

    `excluded` names an end that does not itself fit, "low" or "high"; that end is printed
    as the next number inside. Each printed end is taken from its own end of the range, so in
    a range narrower than one step of the last decimal the two can pass each other, and then
    neither lies in the range. `_printable` says whether they do not.
    """
    return ((_above if excluded == "low" else _up)(low, places),
            (_below if excluded == "high" else _down)(high, places))


def _printable(low, high, places: int, excluded: str | None = None) -> bool:
    """Whether a number with this many decimals lies in the range, so that its printed ends do.

    The printed lower end is the smallest such number that the range allows from below and the
    printed upper end the largest that it allows from above. Where the first is not above the
    second, both lie in the range and so does every value between them.
    """
    first, last = _inward(low, high, places, excluded)
    return Fraction(first) <= Fraction(last)
