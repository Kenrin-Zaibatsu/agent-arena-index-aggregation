"""Every condition of every safeguard of `src/figure8.py` is made to stop once.

A safeguard is an `if ...: raise PlotError(...)`. It may join several
conditions with `or`. `guards.stop_clauses` lists the conditions from the
source, so a new one without a case here fails
`test_every_condition_of_figure8_has_a_case`. Each case changes the drawing,
the labels or the solver's answer so that the one condition it is written for
holds and the others of its safeguard do not, and names the message it expects.
`tests/mutation_check.py` takes each safeguard out in turn, and then each
condition alone, and requires the cases written for it to fail.

A case with a condition number is made so that nothing else stops it: with
its condition taken out the code goes on to its end. That holds for a
safeguard with one condition as for one with several, and the planted-fault
check tries it for every numbered case: the removal of a condition counts
only if each of its cases then fails because nothing stopped. Four conditions
have no such input, and `mutation_check.BACKED` names for each how its cases
then end. The counts of dots and of bars in Figure 8: a count other than 20
leaves the two lists of rows unequal in length, and the next safeguard stops.
The agreement of the three panels of Figure 7a: where another panel differs
from the first, the code fails when it looks up a position of the first panel
there; where the first panel itself is changed, a later safeguard on its
positions can stop before that. The free share of a fit: with all nine fixed
and summing to one, the code fails when it looks for the smallest free share;
with another sum the safeguard on the solver's answer stops. The check asks
of the cases of these four that they fail in exactly the way named.

A case numbered 0 belongs to its safeguard as a whole: a plainer fault of the
same kind, which a later safeguard would stop as well or on which the code
would fail. It is selected only when the whole safeguard is taken out, and
there any failure counts.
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
FIRST = [1] + [0] * 8          # a row that reads the first signal only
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


def _second_bar_on_the_first_line(stream):
    """The bar of the second row is drawn at the height of the first row; its two ends stay where they are."""
    return _swap(stream, BAR2, BAR2.replace("242.18", "252.98"))


def _second_row_on_the_first_line(stream):
    """The second dot and its bar are drawn at the height of the first row; the third row stays where it is."""
    x2, x3 = (text.split()[4] for text in DOTS8[1:])
    stream = _swap(stream, DOTS8[1], f"1 0 0 1 {x2} 0 cm /P0 Do")
    stream = _swap(stream, DOTS8[2], f"1 0 0 1 {x3} -21.6 cm /P0 Do")
    return _second_bar_on_the_first_line(stream)


def _in_every_panel(stream, change):
    """The same change in the three panels of Figure 7a, so that they still agree with each other."""
    for panel in range(3):
        stream = change(stream, panel)
    return stream


def _a_bar_that_begins_at_its_dot(data):
    """The first bar begins exactly at its dot and ends a billionth of a unit further on.

    The dot is then not inside its bar. It lies almost on the middle of the bar, and with a
    printed half-width of 0 for that row the bar is as wide as its label says, so no later
    safeguard has anything to object to.
    """
    rows = copy.deepcopy(data["figure8"])
    rows[0]["cells"]["Index"] = (rows[0]["cells"]["Index"][0], 0)
    return _plot(data, lambda s: _swap(s, BAR1, "322.115020945 252.98 m\n322.115020946 252.98 l\n\nS"), rows=rows)


def _a_thirteenth_tick(stream):
    """One more tick of the same kind after the twelve of Figure 7a; the twelve stay where they are."""
    ticks = list(re.finditer(r"([\d.]+) 25 m\n\1 22.5 l\n\nB", stream))
    assert len(ticks) == 12
    end = ticks[-1].end()
    return stream[:end] + "\n500 25 m\n500 22.5 l\n\nB" + stream[end:]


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


def _failure_reported(monkeypatch, call):
    """The real solver, except that it reports its answer number `call` as a failure and leaves the numbers in.

    With numbers that would pass every later check, only the check of the status can stop.
    """
    real, calls = exact_lp.solve, []

    def solve(*a, **k):
        calls.append(None)
        status, value, solution = real(*a, **k)
        return (exact_lp.INFEASIBLE if len(calls) == call else status), value, solution

    monkeypatch.setattr(exact_lp, "solve", solve)


def _failed(monkeypatch, call, run):
    _failure_reported(monkeypatch, call)
    return run()


def _room_reported(monkeypatch, room):
    """The proof shows a row at the excluded end; the second calculation is made to say that there is room."""
    monkeypatch.setattr(figure8, "_room_at_excluded_end", lambda *a: (room, None))
    return figure8._minimax(ONES, [F(3, 2)], [], figure8.OPEN_END["down"])


def _shares_reported(monkeypatch, shares):
    """Nine labels of 10, rounded down, with the centred target 9.4: the worst error is 0.6, exactly
    on the allowance, and there is room at the excluded end. The second calculation is made to
    report these shares with that room."""
    monkeypatch.setattr(figure8, "_room_at_excluded_end", lambda *a: (F(6, 5), shares))
    return figure8._minimax([[F(10)] * 9], [F(94, 10)], [], figure8.OPEN_END["down"])


def _first_answer(monkeypatch, value, solution):
    """The first question gets this answer, reported as a success; later ones go to the real solver."""
    real, calls = exact_lp.solve, []

    def solve(*a, **k):
        calls.append(None)
        return (exact_lp.OPTIMAL, value, solution) if len(calls) == 1 else real(*a, **k)

    monkeypatch.setattr(exact_lp, "solve", solve)


def _answered(monkeypatch, rows, targets, value, shares):
    """The fit of these rows is answered with these shares and this error; the later questions get honest answers."""
    _first_answer(monkeypatch, value, [*shares, value])
    return figure8._minimax(rows, targets, [])


def _witness(monkeypatch, value, shares, last):
    """The fit is answered with these shares and this error; the proof of the lower bound is worked out honestly."""
    _first_answer(monkeypatch, value, [*shares, last])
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


def _a_second_model_for_one_row(data, in_figure8=True):
    """A second drawn model with the heights of the first row found, one index point further on.

    For a row whose model is in Figure 8 the second model also stands at the wrong index, which
    a later safeguard sees. For a row whose model is not, nothing else is known about it.
    """
    points, alignment, table, capability = _signals(data)
    first = next(row for row in figure8._drawn_signals(points, alignment, table, capability)[0]
                 if row["in_figure8"] == in_figure8)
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
    ("missing or disordered ticks", 0, "one_tick_gone",
     lambda data, mp: _plot(data, _middle_tick_gone)),
    ("missing or disordered ticks", 0, "two_ticks_for_three_labels",
     lambda data, mp: figure8._axis([F(1), F(2)], AXIS8)),
    ("missing or disordered ticks", 0, "ticks_out_of_order",
     lambda data, mp: figure8._axis([F(1), F(3), F(2)], AXIS8)),
    # A fourth tick a hair before the last one. The first three still lie where the three labels say.
    ("missing or disordered ticks", 1, "a_tick_drawn_twice_a_hair_apart",
     lambda data, mp: figure8._axis([F(1), F(2), F(3) - F(1, 10 ** 8), F(3)], AXIS8)),
    # Read from right to left, three evenly spaced ticks are evenly spaced as well.
    ("missing or disordered ticks", 2, "ticks_from_right_to_left",
     lambda data, mp: figure8._axis([F(3), F(2), F(1)], AXIS8)),
    ("inconsistent tick spacing", 1, "middle_tick_moved",
     lambda data, mp: _plot(data, lambda s: s.replace("272.460487", "272.460687"))),
    ("expected 20 dots, bars and labels", 1, "one_dot_drawn_twice",
     lambda data, mp: _plot(data, lambda s: _one_more(s, "P0"))),
    ("expected 20 dots, bars and labels", 2, "one_bar_gone",
     lambda data, mp: _plot(data, lambda s: _swap(s, "329.596407 252.98 l", "329.596407 252.99 l"))),
    ("expected 20 dots, bars and labels", 3, "one_row_of_labels_gone",
     lambda data, mp: _plot(data, rows=data["figure8"][:19])),
    ("dot and bar rows do not align", 0, "first_two_rows_exchanged",
     lambda data, mp: _plot(data, _first_two_rows_exchanged)),
    ("dot and bar rows do not align", 0, "two_bars_exchanged",
     lambda data, mp: _plot(data, _bars_exchanged)),
    # Each dot keeps its bar and its place in the order; only the heights of the rows are wrong.
    ("dot and bar rows do not align", 1, "two_rows_drawn_on_one_line",
     lambda data, mp: _plot(data, _second_row_on_the_first_line)),
    ("dot and bar rows do not align", 2, "a_bar_drawn_on_the_line_above",
     lambda data, mp: _plot(data, _second_bar_on_the_first_line)),
    ("dot outside bar", 0, "bar_starts_past_its_dot",
     lambda data, mp: _plot(data, lambda s: _swap(s, "314.633635 252.98 m", "323.000000 252.98 m"))),
    ("dot outside bar", 1, "a_bar_that_begins_at_its_dot",
     lambda data, mp: _a_bar_that_begins_at_its_dot(data)),
    ("dot and bar midpoint disagree", 1, "bar_end_moved",
     lambda data, mp: _plot(data, lambda s: _swap(s, "314.633635 252.98 m", "314.633735 252.98 m"))),
    ("centre or half-width does not round to the label", 1, "index_label_raised",
     lambda data, mp: _plot(data, rows=_label(data, 0))),
    ("centre or half-width does not round to the label", 2, "half_width_label_raised",
     lambda data, mp: _plot(data, rows=_label(data, 1))),
    ("expected four ticks per panel of Figure 7a", 0, "one_tick_gone",
     lambda data, mp: figure8._scatter(
         _swap(_stream(1210), "74.181818 25 m\n74.181818 22.5 l", "74.181818 25 m\n74.181819 22.5 l"), _dots(data))),
    # A thirteenth tick after the others: the first twelve are the ticks of the three panels as before.
    ("expected four ticks per panel of Figure 7a", 1, "a_thirteenth_tick",
     lambda data, mp: figure8._scatter(_a_thirteenth_tick(_stream(1210)), _dots(data))),
    ("expected 73 distinct positions in Figure 7a", 0, "one_position_drawn_twice",
     lambda data, mp: figure8._scatter(_one_more(_stream(1210), "M0"), _dots(data))),
    ("expected 73 distinct positions in Figure 7a", 0, "two_models_at_one_position",
     lambda data, mp: figure8._scatter(_last_position(_stream(1210), 0, 0), _dots(data))),
    # The same fault in all three panels: they agree with each other, and the 20 highest positions are untouched.
    ("expected 73 distinct positions in Figure 7a", 1, "the_lowest_position_drawn_twice_in_every_panel",
     lambda data, mp: figure8._scatter(
         _in_every_panel(_stream(1210), lambda s, panel: _one_more(s, f"M{panel}")), _dots(data))),
    ("expected 73 distinct positions in Figure 7a", 2, "two_models_at_one_position_in_every_panel",
     lambda data, mp: figure8._scatter(
         _in_every_panel(_stream(1210), lambda s, panel: _last_position(s, panel, 0)), _dots(data))),
    # No input is stopped by this safeguard alone (`mutation_check.BACKED`). Here the first mark
    # of the second panel is placed 0.1 further right. Every later mark of a panel is drawn
    # relative to the one before, so all 73 positions of the second panel move with it: the
    # positions of the first panel are then missing in the second, and without the safeguard the
    # code fails when it looks up a height there.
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
    ("two models of Figure 7a give one dot of Figure 11", 0, "a_second_model_with_the_same_heights",
     lambda data, mp: _a_second_model_for_one_row(data)),
    ("two models of Figure 7a give one dot of Figure 11", 1, "a_second_model_for_a_row_outside_figure_8",
     lambda data, mp: _a_second_model_for_one_row(data, in_figure8=False)),
    ("a model of Figures 8 and 12 stands at another index in Figure 7a", 1, "figure8_dot_elsewhere",
     lambda data, mp: _figure8_dot_elsewhere(data)),
    ("expected one frame around a panel with bars", 1, "a_second_frame",
     lambda data, mp: figure8._bars(_second_frame(_stream(990)), EDGE1A, AXIS1A)),
    # The frame of Figure 1a ends at 128.95 in the units of its form; the added stroke stands above it.
    ("a bar reaches beyond the frame of its panel", 1, "a_stroke_above_the_frame",
     lambda data, mp: figure8._bars(_stream(990) + "\n140 300 m\n140 310 l\nS", EDGE1A, AXIS1A)),
    ("unexpected number of bars in a panel", 1, "one_bar_fewer_expected",
     lambda data, mp: figure8._same_index(_bars1a(), _dots(data), 70)),
    ("the highest bars of a panel are not the dots of Figure 8", 1, "one_dot_moved_by_a_hundredth",
     lambda data, mp: figure8._same_index(_bars1a(), _one_dot_moved(data), 71)),
    # No row has the claimed error of 1, so the solver is asked for multipliers of no rows and finds none.
    ("no multipliers for the lower bound", 0, "no_row_reaches_the_claimed_error",
     lambda data, mp: figure8._dual([[1], [1]], [1, 1], [0, 0], 1, 1)),
    # Rows (2, 0) and (2, 1) with errors 0 and 1: the second row alone proves 1, and the solver finds that.
    ("no multipliers for the lower bound", 1, "a_failure_reported_with_usable_numbers",
     lambda data, mp: _failed(mp, 1, lambda: figure8._dual([[2, 0], [2, 1]], [0, 0], [0, 1], 1, 1))),
    # Rows (2, 0) and (2, 1): the multipliers (-1, 2) add to one and would prove 2; all weight on the second share gives 1.
    ("bad dual multipliers", 1, "a_negative_multiplier",
     lambda data, mp: _multipliers(mp, [[2, 0], [2, 1]], [F(-1), F(2)])),
    # One row (2, 1): the multiplier 2 is not negative and would prove 2; all weight on the second share gives 1.
    ("bad dual multipliers", 2, "multipliers_that_do_not_add_to_one",
     lambda data, mp: _multipliers(mp, [[2, 1]], [F(2)])),
    # The residuals supplied would imply an error of 1; both rows have zero error for the only admissible weight.
    ("lower and upper bounds disagree", 1, "claimed_error_too_high",
     lambda data, mp: figure8._dual([[1], [1]], [1, 1], [1, -1], 1, 1)),
    # Nine labels of 1 and a target of 1: with a first share of -1 the others would have to add to 2.
    ("a fixed share is negative", 1, "first_share_minus_one",
     lambda data, mp: figure8._minimax(ONES, [F(1)], [F(-1)])),
    # Nine fixed ninths, nine labels of 10 and a target of 9: the error is 1 and nothing is left to
    # choose. No input is stopped by this safeguard alone (`mutation_check.BACKED`): with these
    # shares, which sum to one, the code fails when it looks for the smallest free share.
    ("every share is fixed and none is left to choose", 1, "nine_fixed_ninths",
     lambda data, mp: figure8._minimax([[F(10)] * 9], [F(9)], [NINTH] * 9)),
    ("no optimal minimax solution", 0, "fixed_shares_above_one",
     lambda data, mp: figure8._minimax(IDENTITY, [F(0)] * 9, [F(1), F(1)])),
    ("no optimal minimax solution", 1, "a_failure_reported_with_usable_numbers",
     lambda data, mp: _failed(mp, 1, lambda: figure8._minimax(IDENTITY, [F(0)] * 9, []))),
    # The identity matrix with target zero: the error of a set of weights is its largest share.
    ("bad primal witness", 0, "a_negative_share",
     lambda data, mp: _witness(mp, F(1, 3), [-NINTH, 3 * NINTH] + [NINTH] * 7, F(1, 3))),
    ("bad primal witness", 0, "shares_that_do_not_add_to_one",
     lambda data, mp: _witness(mp, NINTH, [NINTH] * 8 + [F(0)], NINTH)),
    # One row that reads the first signal, which is 1, with its dot at 3. No weights bring it nearer
    # than 2, and the whole weight on the first signal reaches 2. The next two answers reach 2 as
    # well, so the proof of the bound holds for them, but they are no admissible weights.
    ("bad primal witness", 1, "a_negative_share_that_reaches_the_minimum",
     lambda data, mp: _answered(mp, [FIRST], [F(3)], F(2), [F(1), F(-1), F(1)] + [F(0)] * 6)),
    ("bad primal witness", 2, "shares_that_add_to_two_and_reach_the_minimum",
     lambda data, mp: _answered(mp, [FIRST], [F(3)], F(2), [F(1), F(1)] + [F(0)] * 7)),
    ("bad primal witness", 3, "the_last_unknown_is_not_the_reported_error",
     lambda data, mp: _witness(mp, NINTH, [NINTH] * 9, F(0))),
    ("bad primal witness", 0, "the_reported_error_is_not_the_error_of_the_weights",
     lambda data, mp: _witness(mp, F(0), [NINTH] * 9, F(0))),
    # Two rows: nine labels of 1 with the dot at 3, and four times the first signal with the dot at 0.
    # The minimum is 2, reached with at most half the weight on the first signal. With all of it
    # there the second row is 4 off: the reported minimum is right and these weights do not reach it.
    ("bad primal witness", 4, "the_right_minimum_with_weights_that_miss_it",
     lambda data, mp: _answered(mp, [ONES[0], [4] + [0] * 8], [F(3), F(0)], F(2), [F(1)] + [F(0)] * 8)),
    # Nine labels of 1, rounded down, and a centred target of 1.5: the third question to the solver is
    # how far the rows can stay from the excluded end.
    ("no answer about the excluded end of a fit", 1, "a_failure_reported_with_usable_numbers",
     lambda data, mp: _failed(mp, 3, lambda: figure8._minimax(ONES, [F(3, 2)], [], figure8.OPEN_END["down"]))),
    ("the two answers about the excluded end of a fit disagree", 1, "room_where_the_proof_shows_none",
     lambda data, mp: _room_reported(mp, F(1))),
    # The shares reported sum to one and give the worst error 0.6, as nine tens do with any shares
    # of that sum; one of them is negative.
    ("the shares that keep room at the excluded end are no best set", 1, "a_negative_share_reported",
     lambda data, mp: _shares_reported(mp, [F(2), F(-1), *[F(0)] * 7])),
    # Nine labels of 1 and a target of 1: every set of weights is a best one, and the row gives 1 in all.
    ("no range of a row over the best sets of weights", 1, "a_failure_reported_with_usable_numbers",
     lambda data, mp: _failed(mp, 1, lambda: figure8._over_best_sets(ONES, [F(1)], [], F(0), 1))),
    ("the ratios are worked out only for dots above zero and means whose range begins above zero", 1, "a_dot_at_zero",
     lambda data, mp: figure8._ranges([F(0)], [F(1)], F(0))),
    # A weighted mean of 0.25 whose scores may lie half a point lower: the lower end is below zero.
    ("the ratios are worked out only for dots above zero and means whose range begins above zero", 2,
     "a_mean_within_half_a_point_of_zero",
     lambda data, mp: figure8._ranges([F(1)], [F(1, 4)], F(0))),
]


def test_every_condition_of_figure8_has_a_case():
    path = SRC / "figure8.py"
    in_source = [(key, number) for key, number, _, _ in stop_clauses(path, "PlotError")]
    guards = [key for key, _, _ in stops(path, "PlotError")]
    # Every `raise PlotError` of the file is the whole body of an `if`, so the list misses none.
    assert path.read_text(encoding="utf-8").count("raise PlotError(") == len(guards)
    assert sorted(set(in_source)) == sorted({(key, number) for key, number, _, _ in CASES if number})
    # A case numbered 0 is one of a safeguard as a whole.
    assert {key for key, number, _, _ in CASES if not number} <= set(guards)
    assert len(guards) == len(set(guards)) == len({slug(key) for key in guards})
    assert sorted(set(guards)) == sorted({key for key, _ in in_source})


def test_the_unchanged_drawing_passes(data, monkeypatch):
    """The cases above stop because of their change and of nothing else."""
    dots = _dots(data)
    assert len(dots) == 20
    assert figure8._scatter(_stream(1210), dots)[1] < F(1, 200)
    assert _form(28, 1232, AXIS8) == _stream(1232)
    assert figure8._minimax(IDENTITY, [F(0)] * 9, [])["minimax"] == NINTH
    # The made-up rows of the cases of the witness, answered honestly: the minimum is 2 in both.
    assert figure8._minimax([FIRST], [F(3)], [])["minimax"] == 2
    assert figure8._minimax([ONES[0], [4] + [0] * 8], [F(3), F(0)], [])["minimax"] == 2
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
    # A failure reported for a question that is never asked changes nothing, and the cases of the
    # excluded end stop for their change alone.
    _failure_reported(monkeypatch, 4)
    assert figure8._minimax(ONES, [F(3, 2)], [], figure8.OPEN_END["down"])["room_at_excluded_end"] == 0
    monkeypatch.undo()
    assert _room_reported(monkeypatch, F(0))["tolerance_must_exceed_it"]
    monkeypatch.undo()
    assert figure8._ranges([F(1)], [F(3, 4)], F(0)) == {"shift": (F(-1, 4), F(3, 4)), "ratio": (F(4, 5), F(4))}
    assert figure8._over_best_sets(ONES, [F(1)], [], F(0), 1) == (1, 1)
    # The made-up inputs of the cases that nothing else stops, without their fault. A printed
    # half-width of 0 alone is stopped for the half-width, and the thirteenth tick is all that
    # the drawing of its case has more than the PDF.
    rows = copy.deepcopy(data["figure8"])
    rows[0]["cells"]["Index"] = (rows[0]["cells"]["Index"][0], 0)
    with pytest.raises(figure8.PlotError, match="centre or half-width does not round to the label"):
        _plot(data, rows=rows)
    assert _a_thirteenth_tick(_stream(1210)).count(" 25 m\n") == _stream(1210).count(" 25 m\n") + 1
    outside = [row for row in found if not row["in_figure8"]]
    assert len(outside) == 5


def test_on_the_allowance_a_fit_counts_where_the_allowance_itself_is_enough():
    """A worst error of exactly 0.6: half a point of rounding and the tenth allowed for the dot.

    Nine labels of 1 and a dot at 1.6. Rounded to nearest, the scores can all be 1.5, a tenth
    below the dot, so the weights fit. For one-sided rounding the test turns to other numbers:
    nine labels of 10 with the centred target 10.6, and the same labels with the centred target
    9.4, each 0.6 from the labels. If the row then stands at the end that the scores cannot
    reach, a tenth is not enough and the weights do not fit; if it stands at the other end, a
    tenth is enough.
    """
    budget = figure8.HALF + figure8.PLOT_ALLOWANCE
    on_it = figure8._minimax(ONES, [F(16, 10)], [], figure8.OPEN_END["nearest"])
    assert on_it["minimax"] == budget and on_it["fits"] and not on_it["tolerance_must_exceed_it"]
    tens = [[F(10)] * 9]
    # Centred target 10.6. Rounded down the scores lie from 10 up to 11 without 11, and the dot is
    # at 11.1: a tenth below it is 11, which no score reaches. Rounded up they lie above 9 up to 10,
    # and the dot is at 10.1: a tenth below it is 10, which they reach.
    for target, way, room, fits in ((F(106, 10), "down", 0, False), (F(106, 10), "up", F(6, 5), True),
                                    (F(94, 10), "down", F(6, 5), True), (F(94, 10), "up", 0, False)):
        fit = figure8._minimax(tens, [target], [], figure8.OPEN_END[way])
        assert (fit["minimax"], fit["room_at_excluded_end"], fit["fits"]) == (budget, room, fits), (target, way)
        assert fit["tolerance_must_exceed_it"] == (not fits), (target, way)
    # Below the allowance the weights fit and above it they do not, whichever way the signals were rounded.
    for way in ("nearest", "down", "up"):
        assert figure8._minimax(ONES, [F(159, 100)], [], figure8.OPEN_END[way])["fits"], way
        assert not figure8._minimax(ONES, [F(161, 100)], [], figure8.OPEN_END[way])["fits"], way
        assert not figure8._minimax(ONES, [F(39, 100)], [], figure8.OPEN_END[way])["fits"], way


def test_a_fit_without_any_error_is_proved_as_well():
    """One row (10, 14, …, 14) with centred target 12: half the weight on the first signal gives 12 exactly.

    With an error of zero the row lies at both ends at once, and the proof of the lower bound
    needs it with both signs: with the positive sign alone the best bound would be 10 - 12.
    """
    row = [F(10)] + [F(14)] * 8
    for way in ("nearest", "down", "up"):
        fit = figure8._minimax([row], [F(12)], [], figure8.OPEN_END[way])
        assert (fit["minimax"], fit["fits"], fit["tolerance_must_exceed_it"]) == (0, True, False), way
        assert fit["dual"]["lower_bound"] == 0
        assert sorted(term["sign"] for term in fit["dual"]["terms"]) == [-1, 1]
        assert sum(term["multiplier"] for term in fit["dual"]["terms"]) == 1
        assert list(fit["weights"].values())[0] == F(1, 2)
    # A row of nine equal labels on its target needs no choice of weights and is proved the same way.
    assert figure8._minimax([[F(12)] * 9], [F(12)], [])["minimax"] == 0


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
    # A minimum below half a point: labels 1, rounded down, target 1.2. The scores lie from 1 up to 2
    # and the dot at 1.7 is among them, so no tolerance is needed although the row lies at the excluded end.
    below = figure8._minimax(ONES, [F(6, 5)], [], figure8.OPEN_END["down"])
    assert (below["minimax"], below["room_at_excluded_end"], below["excess_over_rounding"]) == (F(1, 5), 0, F(-3, 10))
    assert not below["tolerance_must_exceed_it"]


def test_the_answer_about_the_excluded_end_does_not_depend_on_the_order_of_the_rows():
    """Two rows, (10, 11, …, 11) with centred target 9.25 and (12, 11, …, 11) with 12.75.

    With a share w for the first signal the errors are +(1.75 - w) and -(1.75 - w). Only w = 1 gives
    the minimum 0.75, and then one row lies at each end, so the excluded end cannot be avoided
    whichever way the signals were rounded. One of the two rows alone proves the lower bound: a proof
    with that row only says nothing about the other end.
    """
    rows = [[F(10), *[F(11)] * 8], [F(12), *[F(11)] * 8]]
    targets = [F(37, 4), F(51, 4)]
    alone = []
    for way in ("down", "up"):
        for order in ((0, 1), (1, 0)):
            fit = figure8._minimax([rows[i] for i in order], [targets[i] for i in order], [], figure8.OPEN_END[way])
            assert fit["minimax"] == F(3, 4) and fit["room_at_excluded_end"] == 0, (way, order)
            assert fit["tolerance_must_exceed_it"], (way, order)
            alone.append(any(term["sign"] == figure8.OPEN_END[way] and term["multiplier"] > 0
                             for term in fit["dual"]["terms"]))
    assert False in alone        # for at least one of the four, the proof alone would not have shown it
    # Where some best set avoids the excluded end, the threshold itself is enough. The first row is
    # nine tens with target 9: its error is +1 for all weights. The second is (10, 12, …, 12) with
    # target 12.5: its error runs from -2.5 to -0.5, and a best set may put it at -1 or at -0.5.
    rows, targets = [[F(10)] * 9, [F(10), *[F(12)] * 8]], [F(9), F(25, 2)]
    down = figure8._minimax(rows, targets, [], figure8.OPEN_END["down"])
    assert (down["minimax"], down["room_at_excluded_end"], down["tolerance_must_exceed_it"]) == (1, F(1, 2), False)
    up = figure8._minimax(rows, targets, [], figure8.OPEN_END["up"])
    assert (up["minimax"], up["room_at_excluded_end"], up["tolerance_must_exceed_it"]) == (1, 0, True)
    assert figure8._minimax(rows, targets, [], figure8.OPEN_END["nearest"])["room_at_excluded_end"] is None


def test_a_best_set_has_admissible_shares_and_the_worst_error():
    """`_best_set` asks three things of shares, and each of them alone makes it say no."""
    # Nine tens with target 9 err by +1 for any shares that sum to one. (10, 12, …, 12) with target
    # 12.5 errs by -0.5 - 2w for a share w of the first signal. The minimum of the two rows is 1.
    rows, targets = [[F(10)] * 9, [F(10), *[F(12)] * 8]], [F(9), F(25, 2)]
    assert figure8._minimax(rows, targets, [])["minimax"] == 1
    assert figure8._best_set(rows, targets, [F(0), F(1), *[F(0)] * 7], 1, F(1))
    assert figure8._best_set(rows, targets, [F(1, 4), F(3, 4), *[F(0)] * 7], 1, F(1))
    # A negative share: the sum is one and the errors are +1 and 0.
    assert not figure8._best_set(rows, targets, [F(-1, 4), F(5, 4), *[F(0)] * 7], 1, F(1))
    # Another worst error: the shares are admissible and the second row errs by -2.5.
    assert not figure8._best_set(rows, targets, [F(1), *[F(0)] * 8], 1, F(1))
    # Another sum: nine ones with target 1.6 err by -0.6 for a sum of one and by +0.6 for a sum of 2.2.
    assert figure8._best_set(ONES, [F(8, 5)], [F(1), *[F(0)] * 8], 1, F(3, 5))
    assert not figure8._best_set(ONES, [F(8, 5)], [F(11, 5), *[F(0)] * 8], 1, F(3, 5))


def test_on_the_allowance_the_weights_returned_are_weights_that_fit(monkeypatch):
    """A worst error exactly on the allowance, one-sided rounding, and more than one best set of weights.

    Rounded down: nine labels of 11 with the dot at 10.9, and (9, 10, …, 10) with the dot at 10.1.
    The centred targets are 10.4 and 9.6. With a share w for the first signal the errors are +0.6
    and 0.4 - w. Every w from 0 to 1 is a best set, and w = 1 puts the second row at -0.6, the end
    that rounding down excludes. Rounded up: nine labels of 11 with the dot at 11.1, and
    (11, 10, …, 10) with the dot at 9. The errors are -0.6 and 0.5 + w, the best sets are those
    with w up to 0.1, and w = 0.1 puts the second row at +0.6, the end that rounding up excludes.
    In both a fit exists. The weights returned with it have to be weights for which both rows fit,
    in either order of the rows.
    """
    elevens = [F(11)] * 9
    for way, second, dots, printed, room in (
            ("down", [F(9), *[F(10)] * 8], (F("10.9"), F("10.1")), (11, 10), 1),
            ("up", [F(11), *[F(10)] * 8], (F("11.1"), F(9)), (11, 9), F(1, 10))):
        middle, end = figure8.ROUNDING[way], figure8.OPEN_END[way]
        for order in ((0, 1), (1, 0)):
            rows = [[elevens, second][i] for i in order]
            targets = [dots[i] - middle for i in order]
            fit = figure8._minimax(rows, targets, [], end)
            assert (fit["minimax"], fit["room_at_excluded_end"], fit["fits"]) == (F(3, 5), room, True), (way, order)
            weights = list(fit["weights"].values())
            assert figure8._best_set(rows, targets, weights, 1, F(3, 5)), (way, order)
            # No row of these weights stands at the excluded end, and both rows are counted.
            errors = [figure8._dot(row, weights) - target for row, target in zip(rows, targets)]
            assert all(end * error < F(3, 5) for error in errors), (way, order)
            assert figure8._rows_with_index_label(rows, weights, [dots[i] for i in order],
                                                  [printed[i] for i in order], middle) == 2, (way, order)
    # The best sets at the excluded end do not fit: with them one row is counted.
    assert figure8._rows_with_index_label([elevens, [F(9), *[F(10)] * 8]], [F(1), *[F(0)] * 8],
                                          [F("10.9"), F("10.1")], [11, 10], figure8.HALF) == 1
    assert figure8._rows_with_index_label([elevens, [F(11), *[F(10)] * 8]], [F(1, 10), F(9, 10), *[F(0)] * 7],
                                          [F("11.1"), F(9)], [11, 9], -figure8.HALF) == 1
    # Only on the allowance are the weights exchanged. Nine labels of 10, rounded down: with the
    # centred target 9.5 the worst error is 0.5, inside the allowance, and with 9.4 it is 0.6, on
    # it. Every set of shares is a best one in both. The second calculation is made to report a
    # best set other than the one found first: inside the allowance the first is returned all
    # the same, and on the allowance the reported one.
    tens, down = [[F(10)] * 9], figure8.OPEN_END["down"]
    found = {target: list(figure8._minimax(tens, [target], [], down)["weights"].values())
             for target in (F(95, 10), F(94, 10))}
    for target, error in ((F(95, 10), F(1, 2)), (F(94, 10), F(3, 5))):
        other = [F(0)] * 9
        other[0 if found[target][0] == 0 else 1] = F(1)
        assert other != found[target] and figure8._best_set(tens, [target], other, 1, error)
        monkeypatch.setattr(figure8, "_room_at_excluded_end", lambda *a, other=other, error=error: (2 * error, other))
        fit = figure8._minimax(tens, [target], [], down)
        assert (fit["minimax"], fit["fits"]) == (error, True)
        assert list(fit["weights"].values()) == (found[target] if error < F(3, 5) else other), target
    monkeypatch.undo()


def test_the_frame_of_a_panel_is_read_as_numbers_and_holds_its_bars():
    """The PDF sets the frame of a panel seven times, always the same rectangle. It is compared as
    numbers, and a vertical stroke between the two edges that reaches above or below it stops the
    build. The lower side, the width and the height of a frame and the two ends of a stroke may be
    below zero."""
    stream = " ".join(_stream(990).split())
    frame = "31.572 23.7096 153.4537700787 105.2441007874 re W n"
    assert stream.count(frame) == 7
    unchanged = figure8._bars(stream, EDGE1A, AXIS1A)
    assert len(unchanged[0]) == 71 and unchanged[2] == (F("31.572"), F("31.572") + F("153.4537700787"))
    # Written with one more zero the width is the same number, in one place or in all seven.
    longer = "31.572 23.7096 153.45377007870 105.2441007874 re W n"
    assert figure8._bars(stream.replace(frame, longer, 1), EDGE1A, AXIS1A) == unchanged
    assert figure8._bars(stream.replace(frame, longer), EDGE1A, AXIS1A) == unchanged
    # Another height, lower side or width in one of the seven places is a second frame.
    for other in ("31.572 23.7096 153.4537700787 1 re W n", "31.572 23 153.4537700787 105.2441007874 re W n",
                  "31.572 23.7096 153 105.2441007874 re W n"):
        with pytest.raises(figure8.PlotError, match="expected one frame around a panel with bars"):
            figure8._bars(stream.replace(frame, other, 1), EDGE1A, AXIS1A)
    # The frame runs from 23.7096 up to 128.9537007874. A stroke inside it is one more bar. One that
    # begins below it or ends above it stops the build, also where only a part of it lies outside.
    assert len(figure8._bars(stream + " 140 30 m 140 40 l S", EDGE1A, AXIS1A)[0]) == 72
    assert len(figure8._bars(stream + " 140 23.7096 m 140 128.9537007874 l S", EDGE1A, AXIS1A)[0]) == 72
    # So does one with an end below zero, in either direction: the fresh reader's examples.
    for stroke in ("140 300 m 140 310 l S", "140 20 m 140 23 l S", "140 20 m 140 40 l S",
                   "140 100 m 140 129 l S", "140 40 m 140 20 l S",
                   "140 -5 m 140 40 l S", "140 40 m 140 -5 l S", "140 -50 m 140 -40 l S"):
        with pytest.raises(figure8.PlotError, match="a bar reaches beyond the frame of its panel"):
            figure8._bars(stream + " " + stroke, EDGE1A, AXIS1A)
    # A frame with a number below zero in one of the seven places is a second frame as well.
    for other in ("31.572 -23.7096 153.4537700787 105.2441007874 re W n",
                  "31.572 23.7096 -153.4537700787 105.2441007874 re W n",
                  "31.572 23.7096 153.4537700787 -105.2441007874 re W n"):
        with pytest.raises(figure8.PlotError, match="expected one frame around a panel with bars"):
            figure8._bars(stream.replace(frame, other, 1), EDGE1A, AXIS1A)
    # A stroke left of the panel or right of it is not looked at.
    assert figure8._bars(stream + " 20 300 m 20 310 l S 190 300 m 190 310 l S", EDGE1A, AXIS1A) == unchanged


def test_a_mean_whose_range_begins_at_zero_has_no_ratios_worked_out():
    """The reader's example: a mean of 1 rounded up stands for scores above 0 up to 1. All of them
    are above zero, and the range begins at zero: the build stops there as well, as its message says."""
    stop = "the ratios are worked out only for dots above zero and means whose range begins above zero"
    with pytest.raises(figure8.PlotError, match=stop):
        figure8._ranges([F(1)], [F(1)], figure8.ROUNDING["up"])
    # A range that begins above zero has its ratios: scores above 1 up to 2 and a dot at 1.
    assert figure8._ranges([F(1)], [F(2)], figure8.ROUNDING["up"])["ratio"] == (F(1, 2), F(1))


@pytest.mark.parametrize("key, number, name, run", CASES,
                         ids=[f"{slug(key)}-{clause(number)}{name}" for key, number, name, _ in CASES])
def test_figure8_guard(key, number, name, run, data, monkeypatch):
    with pytest.raises(figure8.PlotError, match=re.escape(key)):
        run(data, monkeypatch)
