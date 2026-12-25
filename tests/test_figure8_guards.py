"""Every safeguard of `src/figure8.py` is made to stop once.

A safeguard is an `if ...: raise PlotError(...)`. `guards.stops` lists them from
the source, so a new one without a case here fails
`test_every_guard_of_figure8_has_a_case`. Each case changes the drawing, the
labels or the solver's answer just enough for one safeguard, and names the
message it expects. `tests/mutation_check.py` takes each safeguard out in turn
and requires its case to fail.
"""
from __future__ import annotations

import copy
import re
from decimal import Decimal
from fractions import Fraction as F

import pymupdf
import pytest

import exact_lp
import figure8
import source
from conftest import SRC
from guards import slug, stops

AXIS8 = (1200, 1300, 1400)
AXIS7 = (800, 1000, 1200, 1400)
IDENTITY = [[int(i == j) for i in range(9)] for j in range(9)]
BAR1 = "314.633635 252.98 m\n329.596407 252.98 l\n\nS"
BAR2 = "296.994253 242.18 m\n314.2398 242.18 l\n\nS"
# The first dot of each panel of Figure 7a; the later ones are drawn relative to it.
FIRST7 = ("143.7241818182 97.6109321168 cm /M0 Do", "297.7241818182 101.3584588366 cm /M1 Do",
          "451.7241818182 103.2873582167 cm /M2 Do")


def _stream(xref):
    source.check_pdf()
    with pymupdf.open(source.PDF) as pdf:
        return pdf.xref_stream(xref).decode("latin1")


def _swap(text, old, new, count=None):
    """Replace `old`, which must be there exactly once unless a count is given."""
    assert text.count(old) == (1 if count is None else count), old
    return text.replace(old, new)


def _plot(data, change=lambda s: s, rows=None):
    return figure8._plot(change(_stream(1232)), AXIS8, data["figure8"] if rows is None else rows)


def _dots(data):
    return figure8._plot(_stream(1232), AXIS8, data["figure8"])[0]


def _form(page, xref, labels):
    source.check_pdf()
    with pymupdf.open(source.PDF) as pdf:
        return figure8._form(pdf, page, xref, labels)


def _label(data, entry):
    rows = copy.deepcopy(data["figure8"])
    pair = list(rows[0]["cells"]["Index"])
    pair[entry] += 1
    rows[0]["cells"]["Index"] = pair
    return rows


def _bars_exchanged(stream):
    assert stream.count(BAR1) == stream.count(BAR2) == 1
    return stream.replace(BAR1, "@").replace(BAR2, BAR1).replace("@", BAR2)


def _all_panels_moved(stream):
    # The same small step in all three panels: they still agree, off the two-decimal grid.
    for first in FIRST7:
        number = first.split()[0]
        stream = _swap(stream, first, first.replace(number, str(Decimal(number) + Decimal("0.0005"))))
    return stream


def _middle_tick_gone(stream):
    tick = re.search(r"272\.460487 [\d.]+ m\n272\.460487 [\d.]+ l\n\nB", stream).group(0)
    return _swap(stream, tick, tick.replace("\n272.460487", "\n272.460687"))


def _one_dot_moved(data):
    dots = _dots(data)
    return [dots[0] + F(1, 100), *dots[1:]]


def _wrong_witness(monkeypatch):
    # A solver that reports a worst error of zero for weights whose error is 1/9.
    monkeypatch.setattr(exact_lp, "solve", lambda *a, **k: (exact_lp.OPTIMAL, F(0), [F(1, 9)] * 9 + [F(0)]))
    return figure8._minimax(IDENTITY, [F(0)] * 9, [])


# (the fixed piece of the message, a name for the case, what to run)
CASES = [
    ("missing on page", "form_of_another_page",
     lambda data, mp: _form(28, 1210, AXIS8)),
    ("unexpected tick labels on page", "labels_not_on_the_page",
     lambda data, mp: _form(28, 1232, (1200, 1300, 1500))),
    ("missing or disordered ticks", "one_tick_gone",
     lambda data, mp: _plot(data, _middle_tick_gone)),
    ("missing or disordered ticks", "ticks_out_of_order",
     lambda data, mp: figure8._axis([F(1), F(3), F(2)], AXIS8)),
    ("inconsistent tick spacing", "middle_tick_moved",
     lambda data, mp: _plot(data, lambda s: s.replace("272.460487", "272.460687"))),
    ("expected 20 dots, bars and labels", "one_dot_gone",
     lambda data, mp: _plot(data, lambda s: _swap(s, "252.98 cm /P0 Do", "252.98 cm /Other Do"))),
    ("dot and bar rows do not align", "two_bars_exchanged",
     lambda data, mp: _plot(data, _bars_exchanged)),
    ("dot outside bar", "bar_starts_past_its_dot",
     lambda data, mp: _plot(data, lambda s: _swap(s, "314.633635 252.98 m", "323.000000 252.98 m"))),
    ("dot and bar midpoint disagree", "bar_end_moved",
     lambda data, mp: _plot(data, lambda s: _swap(s, "314.633635 252.98 m", "314.633735 252.98 m"))),
    ("centre or half-width does not round to the label", "index_label_raised",
     lambda data, mp: _plot(data, rows=_label(data, 0))),
    ("centre or half-width does not round to the label", "half_width_label_raised",
     lambda data, mp: _plot(data, rows=_label(data, 1))),
    ("expected four ticks per panel of Figure 7a", "one_tick_gone",
     lambda data, mp: figure8._scatter(
         _swap(_stream(1210), "74.181818 25 m\n74.181818 22.5 l", "74.181818 25 m\n74.181819 22.5 l"), _dots(data))),
    ("expected 73 distinct positions in Figure 7a", "one_position_gone",
     lambda data, mp: figure8._scatter(_swap(_stream(1210), FIRST7[0], FIRST7[0].replace("/M0", "/Mx")), _dots(data))),
    ("Figure 7a panels disagree", "one_panel_moved",
     lambda data, mp: figure8._scatter(
         _swap(_stream(1210), FIRST7[1], FIRST7[1].replace("297.7241818182", "297.8241818182")), _dots(data))),
    ("Figure 7a positions are not two-decimal numbers", "all_panels_moved",
     lambda data, mp: figure8._scatter(_all_panels_moved(_stream(1210)), _dots(data))),
    ("Figure 7a and Figure 8 disagree", "one_dot_moved_by_a_hundredth",
     lambda data, mp: figure8._scatter(_stream(1210), _one_dot_moved(data))),
    ("Figure 7a and Figure 8 disagree", "other_numbers",
     lambda data, mp: figure8._scatter(_stream(1210), list(range(20)))),
    ("bad dual multipliers", "no_row_reaches_the_claimed_error",
     lambda data, mp: figure8._dual([[1], [1]], [1, 1], [0, 0], 1, 1)),
    # The residuals supplied would imply an error of 1; both rows have zero error for the only admissible weight.
    ("lower and upper bounds disagree", "claimed_error_too_high",
     lambda data, mp: figure8._dual([[1], [1]], [1, 1], [1, -1], 1, 1)),
    ("no optimal minimax solution", "fixed_shares_above_one",
     lambda data, mp: figure8._minimax(IDENTITY, [F(0)] * 9, [F(1), F(1)])),
    ("bad primal witness", "solver_reports_a_wrong_error",
     lambda data, mp: _wrong_witness(mp)),
]


def test_every_guard_of_figure8_has_a_case():
    path = SRC / "figure8.py"
    in_source = [key for key, _, _ in stops(path, "PlotError")]
    # Every `raise PlotError` of the file is the whole body of an `if`, so the list misses none.
    assert path.read_text(encoding="utf-8").count("raise PlotError(") == len(in_source)
    assert sorted(set(in_source)) == sorted({key for key, _, _ in CASES})
    assert len(in_source) == len(set(in_source)) == len({slug(key) for key in in_source})


def test_the_unchanged_drawing_passes(data):
    """The cases above stop because of their change and of nothing else."""
    dots = _dots(data)
    assert len(dots) == 20
    assert figure8._scatter(_stream(1210), dots)[1] < F(1, 200)
    assert _form(28, 1232, AXIS8) == _stream(1232)
    assert figure8._minimax(IDENTITY, [F(0)] * 9, [])["minimax"] == F(1, 9)


@pytest.mark.parametrize("key, name, run", CASES, ids=[f"{slug(key)}-{name}" for key, name, _ in CASES])
def test_figure8_guard(key, name, run, data, monkeypatch):
    with pytest.raises(figure8.PlotError, match=re.escape(key)):
        run(data, monkeypatch)
