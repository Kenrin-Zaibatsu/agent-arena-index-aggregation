"""Every condition of every safeguard of `src/figure8.py` is made to stop once.

A safeguard is an `if ...: raise PlotError(...)`. It may join several
conditions with `or`. `guards.stop_clauses` lists the conditions from the
source, so a new one without a case here fails
`test_every_condition_of_figure8_has_a_case`. Each case changes the drawing,
the labels or the solver's answer so that the one condition it is written for
holds and the others of its safeguard do not, and names the message it expects.
`tests/mutation_check.py` takes each safeguard out in turn, and then each
condition alone, and requires the cases written for it to fail.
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
from guards import clause, slug, stop_clauses, stops

AXIS8 = (1200, 1300, 1400)
AXIS11 = tuple(range(1200, 1451, 50))
AXIS1A = (800, 1000, 1200, 1400)
EDGE1A = "31.572"
IDENTITY = [[int(i == j) for i in range(9)] for j in range(9)]
ONES = [[1] * 9]
NINTH = F(1, 9)
BAR1 = "314.633635 252.98 m\n329.596407 252.98 l\n\nS"
BAR2 = "296.994253 242.18 m\n314.2398 242.18 l\n\nS"
# The first three dots of Figure 8: the first is placed, the later ones are drawn relative to the one before.
DOTS8 = ("1 0 0 1 322.115020945 252.98 cm /P0 Do", "1 0 0 1 -16.4979942273 -10.8 cm /P0 Do",
         "1 0 0 1 -7.5996988766 -10.8 cm /P0 Do")
# The first dot of each panel of Figure 7a, and the last one drawn in each, which has the lowest index.
FIRST7 = ("143.7241818182 97.6109321168 cm /M0 Do", "297.7241818182 101.3584588366 cm /M1 Do",
          "451.7241818182 103.2873582167 cm /M2 Do")
LAST7 = r"1 0 0 1 (-2\.7292727273) [-\d.]+ cm /M{panel} Do\nQ"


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


def _first_two_rows_exchanged(stream):
    """The second dot is drawn first and the first second, each with its own bar: rows out of order, nothing else."""
    x1, x2, x3 = (Decimal(text.split()[4]) for text in DOTS8)
    y1, y2, y3 = (Decimal(text.split()[5]) for text in DOTS8)
    for old, (dx, dy) in zip(DOTS8, ((x1 + x2, y1 + y2), (-x2, -y2), (x2 + x3, y2 + y3))):
        stream = _swap(stream, old, f"1 0 0 1 {dx} {dy} cm /P0 Do")
    return _bars_exchanged(stream)


def _one_more(stream, marker):
    """The last mark of this kind is drawn a second time on the same spot."""
    last = list(re.finditer(r"cm /" + marker + r" Do", stream))[-1].end()
    return stream[:last] + f"\n1 0 0 1 0 0 cm /{marker} Do" + stream[last:]


def _last_position(stream, panel, step):
    """Move the dot that a panel of Figure 7a draws last; nothing is drawn relative to it."""
    found = list(re.finditer(LAST7.format(panel=panel), stream))
    assert len(found) == 1, panel
    return stream[:found[0].start(1)] + str(step) + stream[found[0].end(1):]


def _lowest_position_moved(stream):
    # The same small step for the lowest index in all three panels: they still agree, the
    # twenty highest positions stay where they are, and one position is off the two-decimal grid.
    for panel in range(3):
        stream = _last_position(stream, panel, Decimal("-2.7292727273") + Decimal("0.0005"))
    return stream


def _middle_tick_gone(stream):
    tick = re.search(r"272\.460487 [\d.]+ m\n272\.460487 [\d.]+ l\n\nB", stream).group(0)
    return _swap(stream, tick, tick.replace("\n272.460487", "\n272.460687"))


def _one_dot_moved(data):
    dots = _dots(data)
    return [dots[0] + F(1, 100), *dots[1:]]


def _solver(monkeypatch, value, solution):
    """A solver that reports success with this answer, whatever it is asked."""
    monkeypatch.setattr(exact_lp, "solve", lambda *a, **k: (exact_lp.OPTIMAL, value, solution))


def _witness(monkeypatch, value, shares, last):
    _solver(monkeypatch, value, [*shares, last])
    return figure8._minimax(IDENTITY, [F(0)] * 9, [])


def _multipliers(monkeypatch, rows, multipliers):
    """Every row has an error of 2 for the weights (1, 0); the solver answers with these multipliers."""
    _solver(monkeypatch, F(0), [*multipliers, F(2), F(0)])
    return figure8._dual(rows, [0] * len(rows), [2] * len(rows), 2, 1)


def _signals(data):
    """What `_drawn_signals` is given by the build."""
    dots = _dots(data)
    points = figure8._scatter(_stream(1210), dots)[4]
    alignment = figure8._plot(_stream(1248), AXIS11, data["figure11"])[0]
    capability = dict(zip((row["model"] for row in data["figure8"]), dots, strict=True))
    return points, alignment, data["figure12"], capability


def _a_second_model_for_one_row(data):
    points, alignment, table, capability = _signals(data)
    first = figure8._drawn_signals(points, alignment, table, capability)[0][0]
    twin = (first["index"] + 1, list(first["heights"].values()))
    return figure8._drawn_signals([*points, twin], alignment, table, capability)


def _figure8_dot_elsewhere(data):
    points, alignment, table, capability = _signals(data)
    named = next(row for row in figure8._drawn_signals(points, alignment, table, capability)[0] if row["in_figure8"])
    return figure8._drawn_signals(points, alignment, table,
                                  {**capability, named["model"]: capability[named["model"]] + F(1, 50)})


def _panels_named_in_another_order(monkeypatch):
    first, second, third = figure8.SIGNAL_AXES
    monkeypatch.setattr(figure8, "SIGNAL_AXES", (second, first, third))
    source.check_pdf()
    with pymupdf.open(source.PDF) as pdf:
        return figure8._signal_axes(pdf)


def _second_frame(stream):
    """One of the times the PDF sets the frame of Figure 1a, it is wider."""
    flat = " ".join(stream.split())
    frame = re.search(r"(?<![\d.])" + re.escape(EDGE1A) + r" [\d.]+ ([\d.]+) [\d.]+ re W n", flat)
    return flat[:frame.start(1)] + frame.group(1) + "1" + flat[frame.end(1):]


def _bars1a():
    return figure8._bars(_stream(990), EDGE1A, AXIS1A)[0]


# (the fixed piece of the message, the number of the condition, a name for the case, what to run)
CASES = [
    ("missing on page", 1, "form_of_another_page",
     lambda data, mp: _form(28, 1210, AXIS8)),
    ("unexpected tick labels on page", 1, "labels_not_on_the_page",
     lambda data, mp: _form(28, 1232, (1200, 1300, 1500))),
    ("missing or disordered ticks", 1, "one_tick_gone",
     lambda data, mp: _plot(data, _middle_tick_gone)),
    ("missing or disordered ticks", 1, "two_ticks_for_three_labels",
     lambda data, mp: figure8._axis([F(1), F(2)], AXIS8)),
    ("missing or disordered ticks", 2, "ticks_out_of_order",
     lambda data, mp: figure8._axis([F(1), F(3), F(2)], AXIS8)),
    ("inconsistent tick spacing", 1, "middle_tick_moved",
     lambda data, mp: _plot(data, lambda s: s.replace("272.460487", "272.460687"))),
    ("expected 20 dots, bars and labels", 1, "one_dot_drawn_twice",
     lambda data, mp: _plot(data, lambda s: _one_more(s, "P0"))),
    ("expected 20 dots, bars and labels", 2, "one_bar_gone",
     lambda data, mp: _plot(data, lambda s: _swap(s, "329.596407 252.98 l", "329.596407 252.99 l"))),
    ("expected 20 dots, bars and labels", 3, "one_row_of_labels_gone",
     lambda data, mp: _plot(data, rows=data["figure8"][:19])),
    ("dot and bar rows do not align", 1, "first_two_rows_exchanged",
     lambda data, mp: _plot(data, _first_two_rows_exchanged)),
    ("dot and bar rows do not align", 2, "two_bars_exchanged",
     lambda data, mp: _plot(data, _bars_exchanged)),
    ("dot outside bar", 1, "bar_starts_past_its_dot",
     lambda data, mp: _plot(data, lambda s: _swap(s, "314.633635 252.98 m", "323.000000 252.98 m"))),
    ("dot and bar midpoint disagree", 1, "bar_end_moved",
     lambda data, mp: _plot(data, lambda s: _swap(s, "314.633635 252.98 m", "314.633735 252.98 m"))),
    ("centre or half-width does not round to the label", 1, "index_label_raised",
     lambda data, mp: _plot(data, rows=_label(data, 0))),
    ("centre or half-width does not round to the label", 2, "half_width_label_raised",
     lambda data, mp: _plot(data, rows=_label(data, 1))),
    ("expected four ticks per panel of Figure 7a", 1, "one_tick_gone",
     lambda data, mp: figure8._scatter(
         _swap(_stream(1210), "74.181818 25 m\n74.181818 22.5 l", "74.181818 25 m\n74.181819 22.5 l"), _dots(data))),
    ("expected 73 distinct positions in Figure 7a", 1, "one_position_drawn_twice",
     lambda data, mp: figure8._scatter(_one_more(_stream(1210), "M0"), _dots(data))),
    ("expected 73 distinct positions in Figure 7a", 2, "two_models_at_one_position",
     lambda data, mp: figure8._scatter(_last_position(_stream(1210), 0, 0), _dots(data))),
    ("Figure 7a panels disagree", 1, "one_panel_moved",
     lambda data, mp: figure8._scatter(
         _swap(_stream(1210), FIRST7[1], FIRST7[1].replace("297.7241818182", "297.8241818182")), _dots(data))),
    ("Figure 7a positions are not two-decimal numbers", 1, "lowest_position_moved",
     lambda data, mp: figure8._scatter(_lowest_position_moved(_stream(1210)), _dots(data))),
    ("Figure 7a and Figure 8 disagree", 1, "one_dot_moved_by_a_hundredth",
     lambda data, mp: figure8._scatter(_stream(1210), _one_dot_moved(data))),
    ("Figure 7a and Figure 8 disagree", 1, "other_numbers",
     lambda data, mp: figure8._scatter(_stream(1210), list(range(20)))),
    ("unexpected signal axis in Figure 7a", 1, "panels_named_in_another_order",
     lambda data, mp: _panels_named_in_another_order(mp)),
    ("two models of Figure 7a give one dot of Figure 11", 1, "a_second_model_with_the_same_heights",
     lambda data, mp: _a_second_model_for_one_row(data)),
    ("a model of Figures 8 and 12 stands at another index in Figure 7a", 1, "figure8_dot_elsewhere",
     lambda data, mp: _figure8_dot_elsewhere(data)),
    ("expected one frame around a panel with bars", 1, "a_second_frame",
     lambda data, mp: figure8._bars(_second_frame(_stream(990)), EDGE1A, AXIS1A)),
    ("unexpected number of bars in a panel", 1, "one_bar_fewer_expected",
     lambda data, mp: figure8._same_index(_bars1a(), _dots(data), 70)),
    ("the highest bars of a panel are not the dots of Figure 8", 1, "one_dot_moved_by_a_hundredth",
     lambda data, mp: figure8._same_index(_bars1a(), _one_dot_moved(data), 71)),
    # No row has the claimed error of 1, so the solver is asked for multipliers of no rows and finds none.
    ("bad dual multipliers", 1, "no_row_reaches_the_claimed_error",
     lambda data, mp: figure8._dual([[1], [1]], [1, 1], [0, 0], 1, 1)),
    # Rows (2, 0) and (2, 1): the multipliers (-1, 2) add to one and would prove 2; all weight on the second share gives 1.
    ("bad dual multipliers", 2, "a_negative_multiplier",
     lambda data, mp: _multipliers(mp, [[2, 0], [2, 1]], [F(-1), F(2)])),
    # One row (2, 1): the multiplier 2 is not negative and would prove 2; all weight on the second share gives 1.
    ("bad dual multipliers", 3, "multipliers_that_do_not_add_to_one",
     lambda data, mp: _multipliers(mp, [[2, 1]], [F(2)])),
    # The residuals supplied would imply an error of 1; both rows have zero error for the only admissible weight.
    ("lower and upper bounds disagree", 1, "claimed_error_too_high",
     lambda data, mp: figure8._dual([[1], [1]], [1, 1], [1, -1], 1, 1)),
    # Nine labels of 1 and a target of 1: with a first share of -1 the others would have to add to 2.
    ("a fixed share is negative", 1, "first_share_minus_one",
     lambda data, mp: figure8._minimax(ONES, [F(1)], [F(-1)])),
    ("no optimal minimax solution", 1, "fixed_shares_above_one",
     lambda data, mp: figure8._minimax(IDENTITY, [F(0)] * 9, [F(1), F(1)])),
    # The identity matrix with target zero: the error of a set of weights is its largest share.
    ("bad primal witness", 1, "a_negative_share",
     lambda data, mp: _witness(mp, F(1, 3), [-NINTH, 3 * NINTH] + [NINTH] * 7, F(1, 3))),
    ("bad primal witness", 2, "shares_that_do_not_add_to_one",
     lambda data, mp: _witness(mp, NINTH, [NINTH] * 8 + [F(0)], NINTH)),
    ("bad primal witness", 3, "the_last_unknown_is_not_the_reported_error",
     lambda data, mp: _witness(mp, NINTH, [NINTH] * 9, F(0))),
    ("bad primal witness", 4, "the_reported_error_is_not_the_error_of_the_weights",
     lambda data, mp: _witness(mp, F(0), [NINTH] * 9, F(0))),
    # Nine labels of 1, all rounded down, and a dot at 2.1: the worst error is exactly 0.6, and
    # every weighted mean of the scores lies below 2, so the dot is not within a tenth of it.
    ("a fit under one-sided rounding lies exactly on the allowance", 1, "nine_ones_and_a_dot_at_2_1",
     lambda data, mp: figure8._minimax(ONES, [F(21, 10) - F(1, 2)], [], figure8.OPEN_END["down"])),
]


def test_every_condition_of_figure8_has_a_case():
    path = SRC / "figure8.py"
    in_source = [(key, number) for key, number, _, _ in stop_clauses(path, "PlotError")]
    guards = [key for key, _, _ in stops(path, "PlotError")]
    # Every `raise PlotError` of the file is the whole body of an `if`, so the list misses none.
    assert path.read_text(encoding="utf-8").count("raise PlotError(") == len(guards)
    assert sorted(set(in_source)) == sorted({(key, number) for key, number, _, _ in CASES})
    assert len(guards) == len(set(guards)) == len({slug(key) for key in guards})
    assert sorted(set(guards)) == sorted({key for key, _ in in_source})


def test_the_unchanged_drawing_passes(data, monkeypatch):
    """The cases above stop because of their change and of nothing else."""
    dots = _dots(data)
    assert len(dots) == 20
    assert figure8._scatter(_stream(1210), dots)[1] < F(1, 200)
    assert _form(28, 1232, AXIS8) == _stream(1232)
    assert figure8._minimax(IDENTITY, [F(0)] * 9, [])["minimax"] == NINTH
    bars = _bars1a()
    assert len(bars) == 71 and figure8._same_index(bars, dots, 71) < figure8.DRAWN
    # Flattened as the case of the second frame flattens it, the stream reads the same.
    assert figure8._bars(" ".join(_stream(990).split()), EDGE1A, AXIS1A)[0] == bars
    found, without = figure8._drawn_signals(*_signals(data))
    assert (len(found), len(without)) == (17, 3)
    source.check_pdf()
    with pymupdf.open(source.PDF) as pdf:
        figure8._signal_axes(pdf)
    # Honest answers of a solver pass where the invented ones of the cases stop.
    assert _witness(monkeypatch, NINTH, [NINTH] * 9, NINTH)["minimax"] == NINTH
    monkeypatch.undo()
    assert figure8._dual([[2, 0], [2, 1]], [0, 0], [0, 1], 1, 1)["lower_bound"] == 1
    assert figure8._minimax(ONES, [F(1)], [F(0)])["minimax"] == 0


def test_on_the_allowance_a_fit_counts_only_where_both_ends_can_be_reached():
    """Nine labels of 1 and a dot at 1.6. Rounded to nearest, the scores can all be 1.5,
    a tenth below the dot, so a worst error of exactly 0.6 counts as a fit."""
    on_it = figure8._minimax(ONES, [F(16, 10)], [], figure8.OPEN_END["nearest"])
    assert on_it["minimax"] == F(6, 10) and on_it["fits"] and not on_it["tolerance_must_exceed_it"]
    # Below the allowance nothing stops, whichever way the signals were rounded.
    for way in ("down", "up"):
        assert figure8._minimax(ONES, [F(159, 100)], [], figure8.OPEN_END[way])["fits"]


def test_a_threshold_must_be_exceeded_where_the_deciding_row_lies_at_the_excluded_end():
    """One row of nine ones. Its error has the sign of labels minus target.

    Rounded down, the scores stay below their labels plus one, so the weighted
    labels can fall short of the centred target by half a point only in the
    limit: an error of minus one half cannot be reached. Rounded up it is the
    error of plus one half that cannot.
    """
    assert figure8.OPEN_END == {"nearest": 0, "down": -1, "up": 1}
    short = figure8._minimax(ONES, [F(3, 2)], [], figure8.OPEN_END["down"])        # labels 1, target 1.5: error -0.5
    assert short["dual"]["terms"] == [{"row": 1, "sign": -1, "multiplier": 1}]
    assert short["tolerance_must_exceed_it"]
    assert not figure8._minimax(ONES, [F(3, 2)], [], figure8.OPEN_END["up"])["tolerance_must_exceed_it"]
    over = figure8._minimax(ONES, [F(1, 2)], [], figure8.OPEN_END["up"])           # labels 1, target 0.5: error +0.5
    assert over["dual"]["terms"] == [{"row": 1, "sign": 1, "multiplier": 1}]
    assert over["tolerance_must_exceed_it"]
    assert not figure8._minimax(ONES, [F(1, 2)], [], figure8.OPEN_END["down"])["tolerance_must_exceed_it"]
    for target in (F(1, 2), F(3, 2)):
        assert not figure8._minimax(ONES, [target], [], figure8.OPEN_END["nearest"])["tolerance_must_exceed_it"]


@pytest.mark.parametrize("key, number, name, run", CASES,
                         ids=[f"{slug(key)}-{clause(number)}{name}" for key, number, name, _ in CASES])
def test_figure8_guard(key, number, name, run, data, monkeypatch):
    with pytest.raises(figure8.PlotError, match=re.escape(key)):
        run(data, monkeypatch)
