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

    The count is a whole number and is divided as one, with its remainder. No quotient is
    worked out in binary floating point, which can lose the last step of a large number or
    of one with many decimals. Python writes a whole number of up to 4,300 digits and stops
    with an error at a longer one; nothing that the build prints comes near that.
    """
    whole, rest = divmod(abs(count), 10 ** places)
    return ("-" if count < 0 else "") + str(whole) + (f".{rest:0{places}d}" if places else "")


def _floor(x, places: int) -> int:
    """The last number with this many decimals that is not above x, as a count of steps."""
    return math.floor(Fraction(x) * 10 ** places)


def _ceil(x, places: int) -> int:
    """The first number with this many decimals that is not below x, as a count of steps."""
    return math.ceil(Fraction(x) * 10 ** places)


def _down(x, places: int = 2) -> str:
    """Rounded down. For an end that a sentence calls “at least”, or the upper end of a range said to fit."""
    return _steps(_floor(x, places), places)


def _up(x, places: int = 2) -> str:
    """Rounded up. For an end that a sentence calls “at most”, or the lower end of a range said to fit."""
    return _steps(_ceil(x, places), places)


def _above(x, places: int = 2) -> str:
    """The smallest number with this many decimals that is larger than x.

    `_up` leaves a number that already has this many decimals as it is. That is wrong where
    x itself does not do: a tolerance that has to be exceeded, or the lower end of a range
    when that end does not fit.
    """
    return _steps(_floor(x, places) + 1, places)


def _below(x, places: int = 2) -> str:
    """The largest number with this many decimals that is smaller than x: for “more than”, and for
    the upper end of a range when that end does not fit."""
    return _steps(_ceil(x, places) - 1, places)


def _inner(low, high, places: int, excluded: str | None = None) -> tuple[int, int]:
    """The first and the last number with this many decimals that a range allows, as counts of steps.

    `excluded` names an end that does not itself fit, "low" or "high"; there the count is that
    of the next number inside. Each count is taken from its own end of the range, so where no
    number with this many decimals lies in the range the first comes out above the last.
    """
    return (_floor(low, places) + 1 if excluded == "low" else _ceil(low, places),
            _ceil(high, places) - 1 if excluded == "high" else _floor(high, places))


def _inward(low, high, places: int, excluded: str | None = None) -> tuple[str, str]:
    """The two ends of a range of values that fit, each rounded inward to this many decimals.

    `excluded` names an end that does not itself fit, "low" or "high"; that end is printed
    as the next number inside. Where no number with this many decimals lies in the range the
    two printed ends pass each other, and then neither lies in the range. `_printable` says
    whether one does.
    """
    first, last = _inner(low, high, places, excluded)
    return _steps(first, places), _steps(last, places)


def _printable(low, high, places: int, excluded: str | None = None) -> bool:
    """Whether a number with this many decimals lies in the range, so that its printed ends do.

    The printed lower end is the first such number that the range allows and the printed upper
    end the last. Where the first is not above the last, both lie in the range and so does every
    value between them. The two are compared as counts of steps and are not written out for it,
    so the answer does not depend on how long a number Python writes.
    """
    first, last = _inner(low, high, places, excluded)
    return first <= last


def _with_sign(number: str) -> str:
    """A number as `_steps` writes it, with its sign in front: the minus sign of print, or a plus."""
    return "\u2212" + number[1:] if number.startswith("-") else "+" + number
