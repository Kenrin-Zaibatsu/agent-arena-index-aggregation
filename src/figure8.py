"""Post hoc check of the plotted Agent Arena Index in Figure 8.

Only the pinned PDF has these form numbers and drawing commands. The
calibration tests compare parts of that drawing. They do not measure error
against the underlying scores. The extra tenth of a point is an assumption.

How the nine signals were rounded is not stated in the paper, so the fit of
the weights is repeated for rounding to nearest, down and up. The signed
differences between the drawings and the printed labels are kept, because
they show which of the three the index itself follows.

Three other drawings of the same PDF are read beside Figure 8. Figures 1a and
6a draw the index on a vertical axis. Figure 7a draws three alignment signals
above the index, more finely than Figure 12 prints them.
"""
from __future__ import annotations

import re
from fractions import Fraction as F
from itertools import accumulate

import pymupdf

import exact_lp
import keyed
import source

HALF = F(1, 2)
PLOT_ALLOWANCE = F(1, 10)
GRID = F(1, 100)             # Figure 7a draws the index to two decimals
GRID_ERROR = F(1, 100000)    # how far a drawn position may lie from such a number
TICKS = F(1, 100000)         # how far a tick may lie from even spacing
COARSE_TICKS = F(1, 10000)   # the same for the axes that the PDF writes with fewer digits
DRAWN = F(1, 10000)          # how far apart two drawings of one value may lie
# Where an exact score lies around its printed label, given as the middle of that
# range: to nearest [-1/2, 1/2], rounded down [0, 1), rounded up (-1, 0].
ROUNDING = {"nearest": F(0), "down": HALF, "up": -HALF}
# The sign of "weighted labels plus middle minus dot" at the end of the range that
# one-sided rounding excludes: a score rounded down never reaches its label plus one,
# and a score rounded up never reaches its label minus one.
OPEN_END = {"nearest": 0, "down": -1, "up": 1}
# The left edge of each panel of Figure 7a as the PDF writes it, with the labels of its vertical axis.
SIGNAL_AXES = (("34", (600, 800, 1000, 1200)), ("188", (400, 600, 800, 1000, 1200)),
               ("342", (500, 900, 1300, 1700)))
SIGNALS = (*keyed.MAIN_SIGNALS, *keyed.TOOL_SIGNALS)


class PlotError(keyed.GateError):
    """The drawing, calibration or proposed optimality certificate failed a check."""


def _form(pdf, page, xref, labels, count=1):
    """Check the form belongs to the page and its scale labels are present."""
    sheet = pdf[page - 1]
    if xref not in {ref for ref, _, parent, _ in sheet.get_xobjects() if not parent}:
        raise PlotError(f"form {xref} missing on page {page}")
    ticks = "\n".join(map(str, labels))
    if sheet.get_text().count(ticks) != count:
        raise PlotError(f"unexpected tick labels on page {page}")
    return pdf.xref_stream(xref).decode("latin1")


def _axis(xs, labels, limit=TICKS):
    """Use the two outer ticks, then check every intermediate tick."""
    if len(xs) != len(labels) or xs != sorted(set(xs)):
        raise PlotError("missing or disordered ticks")

    def index(x):
        return labels[0] + (x - xs[0]) * (labels[-1] - labels[0]) / (xs[-1] - xs[0])

    error = max(abs(index(x) - v) for x, v in zip(xs, labels))
    if error >= limit:
        raise PlotError("inconsistent tick spacing")
    return index, error


def _spread(values):
    """The two ends of a list of signed differences, and how many lie on each side of zero."""
    return {"min": min(values), "max": max(values),
            "above": sum(v > 0 for v in values), "below": sum(v < 0 for v in values)}


def _grid(x):
    """The nearest number with two decimals."""
    return round(x / GRID) * GRID


def _plot(stream, labels, board):
    """Calibrate the horizontal positions of dots and bar ends in one PDF form."""
    ticks = [F(x) for x in re.findall(r"([\d.]+) [\d.]+ m\n\1 [\d.]+ l\n\nB", stream)]
    index, tick_error = _axis(ticks, labels)
    # Each 'cm' translates the prior coordinate system before drawing /P0.
    shifts = re.findall(r"1 0 0 1 ([-\d.]+) ([-\d.]+) cm /P0 Do", stream)
    xs = list(accumulate(F(dx) for dx, _ in shifts))
    ys = list(accumulate(F(dy) for _, dy in shifts))
    lines = re.findall(r"([\d.]+) ([\d.]+) m\n([\d.]+) \2 l\n\nS", stream)
    bars = [(F(lo), F(y), F(hi)) for lo, y, hi in lines if F(y) in ys]
    if len(xs) != 20 or len(bars) != 20 or len(board) != 20:
        raise PlotError("expected 20 dots, bars and labels")
    if ys != sorted(set(ys), reverse=True) or ys != [y for _, y, _ in bars]:
        raise PlotError("dot and bar rows do not align")
    dots = list(map(index, xs))
    spans = [(index(lo), index(hi)) for lo, _, hi in bars]
    if any(not lo < d < hi for d, (lo, hi) in zip(dots, spans)):
        raise PlotError("dot outside bar")
    max_midpoint = max(abs((lo + hi) / 2 - d) for (lo, hi), d in zip(spans, dots))
    if max_midpoint >= F(1, 500000):
        raise PlotError("dot and bar midpoint disagree")
    printed = [r["cells"]["Index"] for r in board]
    label_error = [d - v for d, (v, _) in zip(dots, printed)]
    width_error = [(hi - lo) / 2 - h for (lo, hi), (_, h) in zip(spans, printed)]
    max_label, max_width = max(map(abs, label_error)), max(map(abs, width_error))
    if max_label >= HALF or max_width >= HALF:
        raise PlotError("centre or half-width does not round to the label")
    return dots, spans, {
        "tick_positions": ticks, "tick_labels": labels, "max_tick_error": tick_error,
        "max_midpoint_error": max_midpoint, "max_label_error": max_label,
        "max_half_width_error": max_width,
        # Signed: rounding down would put every dot at or above its label, rounding up at or below.
        "dot_minus_label": _spread(label_error), "half_width_minus_label": _spread(width_error),
    }


def _scatter(stream, dots):
    """Three Figure 7a panels. Compare sorted positions, without inferring names.

    The last item returned is, for each drawn model, its index and its height in
    each of the three panels, read against the panel's vertical axis.
    """
    ticks = [F(x) for x in re.findall(r"([\d.]+) 25 m\n\1 22.5 l\n\nB", stream)]
    if len(ticks) != 12:
        raise PlotError("expected four ticks per panel of Figure 7a")
    rises = re.findall(r"([\d.]+) ([\d.]+) m\n[\d.]+ \2 l\n\nB", stream)
    panels, heights = [], []
    for panel, (edge, labels) in enumerate(SIGNAL_AXES):
        index, _ = _axis(ticks[4 * panel:4 * panel + 4], (800, 1000, 1200, 1400))
        score, _ = _axis([F(y) for x, y in rises if x == edge], labels, COARSE_TICKS)
        shifts = re.findall(r"1 0 0 1 ([-\d.]+) ([-\d.]+) cm /M" + str(panel) + r" Do", stream)
        across = list(map(index, accumulate(F(dx) for dx, _ in shifts)))
        centres = sorted(across, reverse=True)
        if len(centres) != 73 or len(set(centres)) != 73:
            raise PlotError("expected 73 distinct positions in Figure 7a")
        panels.append(centres)
        heights.append(dict(zip(across, map(score, accumulate(F(dy) for _, dy in shifts)))))
    if not panels[0] == panels[1] == panels[2]:
        raise PlotError("Figure 7a panels disagree")
    # Figure 7a carries the index to two decimals: every position lies on that grid.
    grid_error = max(abs(x - _grid(x)) for x in panels[0])
    if grid_error >= GRID_ERROR:
        raise PlotError("Figure 7a positions are not two-decimal numbers")
    # Its highest positions are the dots of Figure 8 rounded to two decimals.
    top = panels[0][:20]
    if any(abs(x - _grid(d)) >= GRID_ERROR for x, d in zip(top, dots, strict=True)):
        raise PlotError("Figure 7a and Figure 8 disagree")
    err = max(abs(x - d) for x, d in zip(top, dots))
    # The panels hold the same positions, so each position has one height in each panel.
    points = [(x, [panel[x] for panel in heights]) for x in panels[0]]
    return top, err, grid_error, len(panels[0]), points


def _signal_axes(pdf):
    """The three panels of Figure 7a are named after the three alignment signals, in the order of the weights."""
    text = pdf[14].get_text()
    for (_, labels), name in zip(SIGNAL_AXES, keyed.ALIGNMENT_WEIGHTS, strict=True):
        if text.count("\n".join([*map(str, labels), name])) != 1:
            raise PlotError("unexpected signal axis in Figure 7a")


def _drawn_signals(points, alignment, table, capability):
    """For each row of Figure 11 the model of Figure 7a whose three heights, weighted, give the row's dot.

    The labels of Figure 12 are not used to find the model, so the comparison of
    its heights with those labels is a test and not a consequence of the search.
    `capability` gives the dot of Figure 8 for the models named there; it is not
    used in the search either. Each row found keeps the distance of the next
    nearest model. The second list returned holds the rows without a model, each
    with the distance of the nearest one.
    """
    names = list(keyed.ALIGNMENT_WEIGHTS)
    weights = list(keyed.ALIGNMENT_WEIGHTS.values())
    rows, without = [], []
    for number, (dot, row) in enumerate(zip(alignment, table, strict=True), start=1):
        distances = sorted(abs(_dot(weights, h) - dot) for _, h in points)
        found = [(x, h) for x, h in points if abs(_dot(weights, h) - dot) < DRAWN]
        if len(found) > 1:
            raise PlotError("two models of Figure 7a give one dot of Figure 11")
        if not found:
            without.append({"row": number, "model": row["model"], "nearest": distances[0]})
        for x, h in found:
            known = row["model"] in capability
            if known and abs(x - _grid(capability[row["model"]])) >= GRID_ERROR:
                raise PlotError("a model of Figures 8 and 12 stands at another index in Figure 7a")
            labels = [row["cells"][name][0] for name in names]
            rows.append({"row": number, "model": row["model"], "index": x, "in_figure8": known,
                         "heights": dict(zip(names, h, strict=True)),
                         "height_minus_label": [v - label for v, label in zip(h, labels, strict=True)],
                         "weighted_heights_minus_dot": _dot(weights, h) - dot,
                         "next_nearest": distances[1]})
    return rows, without


def _bars(stream, edge, labels):
    """One panel with the index on its vertical axis: the middles of its vertical bars, highest first.

    `edge` is the panel's left edge as the PDF writes it. The edge itself is drawn
    as one long vertical line; it is not a bar and is left out. The last item
    returned is the panel's left and right edge, between which the bars were looked for.
    """
    flat = " ".join(stream.split())
    at_edge = r"(?<![\d.])" + re.escape(edge)
    ticks = [F(y) for y in re.findall(at_edge + r" ([\d.]+) m [\d.]+ \1 l B", flat)]
    index, tick_error = _axis(ticks, labels, COARSE_TICKS)
    # The PDF sets the panel's frame again before each group of marks, always the same one: a
    # rectangle that begins at the left edge. Its lower side, width and height are compared as
    # numbers, not as they are written.
    frames = {(F(y), F(wide), F(high)) for y, wide, high in
              re.findall(at_edge + r" (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) re W n", flat)}
    if len(frames) != 1:
        raise PlotError("expected one frame around a panel with bars")
    bottom, wide, high = next(iter(frames))
    left, right, top = F(edge), F(edge) + wide, bottom + high
    # A bar is a vertical stroke between the two edges. The frame cuts off what is drawn outside
    # it, so a stroke that reaches above or below it is no bar as the page shows it.
    lines = [(F(a), F(b)) for x, a, b in re.findall(r"(?<![\d.-])([\d.]+) (-?[\d.]+) m \1 (-?[\d.]+) l S", flat)
             if left < F(x) < right]
    if any(min(a, b) < bottom or max(a, b) > top for a, b in lines):
        raise PlotError("a bar reaches beyond the frame of its panel")
    middles = sorted((index((a + b) / 2) for a, b in lines), reverse=True)
    return middles, tick_error, (left, right)


def _same_index(middles, dots, bars):
    """The highest bars of such a panel against the dots of Figure 8, by position and without names."""
    if len(middles) != bars:
        raise PlotError("unexpected number of bars in a panel")
    worst = max(abs(m - d) for m, d in zip(middles[:len(dots)], dots, strict=True))
    if worst >= DRAWN:
        raise PlotError("the highest bars of a panel are not the dots of Figure 8")
    return worst


def _dot(x, y):
    return sum(a * b for a, b in zip(x, y, strict=True))


def _dual(a, b, residuals, t, z):
    """Prove that no nonnegative shares summing to z give a worst absolute error below t.

    Row errors are e_i = a_i w - b_i. Take the binding rows with their signs
    s_i and nonnegative multipliers lambda_i summing to one. A row whose error is
    +t binds with the sign +1 and one whose error is -t with -1; at t = 0 the
    two are the same error, and the row is taken with both signs. Write c_j for the
    combined coefficient sum_i lambda_i s_i a_ij of share j, and k for the
    smallest c_j. For *any* admissible w the largest |e_i| is at least the
    weighted mean of s_i e_i, which is sum_j w_j c_j - sum_i lambda_i s_i b_i.
    The shares are nonnegative and sum to z, so that is at least
    k z - sum_i lambda_i s_i b_i. The multipliers are chosen to make this bound
    as large as it can be. Where every share of the best fit is positive, all
    c_j are equal; a share at zero may have a larger one.
    """
    active = [(i, s) for i, e in enumerate(residuals) for s in (1, -1) if s * e == t]
    signed = [[s * v for v in a[i]] for i, s in active]
    columns = list(zip(*signed))
    n = len(active)
    right = [s * b[i] for i, s in active]
    # Unknowns: the n multipliers, then k as the difference of two nonnegative numbers.
    below = [[-v for v in col] + [1, -1] for col in columns]        # k <= c_j for every share
    status, _, x = exact_lp.solve(right + [-z, z], below, [0] * len(columns), [[1] * n + [0, 0]], [1])
    if status != exact_lp.OPTIMAL:
        raise PlotError("no multipliers for the lower bound")
    lam = x[:n]
    if min(lam) < 0 or sum(lam) != 1:
        raise PlotError("bad dual multipliers")
    k = min(_dot(lam, col) for col in columns)
    lower_bound = k * z - _dot(lam, right)
    if lower_bound != t:
        raise PlotError("lower and upper bounds disagree")
    return {"lower_bound": lower_bound, "k": k,
            "terms": [{"row": i + 1, "sign": s, "multiplier": v}
                      for (i, s), v in zip(active, lam, strict=True)]}


def _room_at_excluded_end(a, b, t, z, open_end):
    """How far every row can stay from the excluded end while no row errs by more than t.

    Row errors are e_i = a_i w - b_i. With one-sided rounding an error of t on the side
    `open_end` cannot be reached, so on that side the error has to stay below t by some room
    s, and on the other side it may reach t. This returns the largest s over all nonnegative
    shares summing to z, and with it shares that keep that much room. The room is zero exactly
    when every best set of weights has a row at the excluded end. Where t is half a point or
    more the dots then need more than t - 1/2; below half a point they need no tolerance,
    whatever the room (see `_minimax`).
    """
    n = len(a[0])
    lhs = [[open_end * x for x in row] + [1] for row in a] + [[-open_end * x for x in row] + [0] for row in a]
    rhs = [t + open_end * v for v in b] + [t - open_end * v for v in b]
    status, _, solution = exact_lp.solve([0] * n + [-1], lhs, rhs, [[1] * n + [0]], [z])
    if status != exact_lp.OPTIMAL:
        raise PlotError("no answer about the excluded end of a fit")
    return solution[-1], solution[:-1]


def _best_set(a, b, w, z, t):
    """Whether w are shares that are not negative, sum to z and have t as their worst row error."""
    return (min(w) >= 0 and sum(w) == z
            and max(abs(_dot(row, w) - v) for row, v in zip(a, b, strict=True)) == t)


def _minimax(signals, targets, fixed, open_end=0):
    """Minimise t subject to -t <= A w - b <= t and nonnegative shares.

    `fixed` holds the shares of the first signals that are not chosen; at least one share
    has to be left free. `open_end` is the entry of `OPEN_END` for the way of rounding
    behind the targets.
    """
    if len(fixed) >= len(SIGNALS):
        raise PlotError("every share is fixed and none is left to choose")
    if any(share < 0 for share in fixed):
        raise PlotError("a fixed share is negative")
    n = len(SIGNALS) - len(fixed)
    z = 1 - sum(fixed, F(0))
    a = [row[len(fixed):] for row in signals]
    b = [v - _dot(fixed, row[:len(fixed)]) for row, v in zip(signals, targets, strict=True)]
    lhs, rhs = [], []
    for row, target in zip(a, b):
        for sign in (1, -1):
            lhs.append([sign * x for x in row] + [-1])
            rhs.append(sign * target)
    status, t, solution = exact_lp.solve([0] * n + [1], lhs, rhs, [[1] * n + [0]], [z])
    if status != exact_lp.OPTIMAL:
        raise PlotError("no optimal minimax solution")
    w = solution[:-1]
    residuals = [_dot(row, w) - v for row, v in zip(a, b)]
    if min(w) < 0 or sum(w) != z or solution[-1] != t or max(map(abs, residuals)) != t:
        raise PlotError("bad primal witness")
    dual = _dual(a, b, residuals, t, z)
    # Do the dots need more than t - 1/2, or is t - 1/2 itself enough? Rounded to nearest
    # both ends of the range of a score can be reached, and it is enough. With one-sided
    # rounding it is enough only if some best set of weights keeps every row away from the
    # excluded end, and `_room_at_excluded_end` decides that. The proof of the lower bound
    # can show one of the two answers by itself: a row with a positive multiplier has the
    # worst error in every best set, so if such a row sits at the excluded end no best set
    # avoids it. A multiplier of zero shows nothing, so the proof is used as a check only.
    proved = bool(open_end) and any(x["sign"] == open_end and x["multiplier"] > 0 for x in dual["terms"])
    room, apart = _room_at_excluded_end(a, b, t, z, open_end) if open_end else (None, None)
    if proved and room != 0:
        raise PlotError("the two answers about the excluded end of a fit disagree")
    # With a minimum below half a point the range of the exact mean holds the dot itself,
    # so the dots need no tolerance and nothing has to be exceeded.
    beyond = bool(open_end) and room == 0 and t >= HALF
    # Below the total allowance the weights fit the dots and above it they do not. A minimum
    # exactly on it fits where t - 1/2, the allowance itself, is enough.
    budget = HALF + PLOT_ALLOWANCE
    # On the allowance, with one-sided rounding, only those best sets of weights fit that keep
    # every row away from the excluded end, and the set found first need not be one of them.
    # Where some set keeps room, the weights returned are the ones that keep the most, so that
    # what is counted with the weights of a fit is counted for weights that fit.
    # The proof of the lower bound was made from the set found first. The bound holds for every
    # set of weights; its terms name the rows with the worst error under that first set, and a
    # term with a multiplier of zero may name a row that has a smaller error under the set returned.
    if open_end and t == budget and room > 0:
        if not _best_set(a, b, apart, z, t):
            raise PlotError("the shares that keep room at the excluded end are no best set")
        w = apart
    return {"minimax": t, "excess_over_rounding": t - HALF, "tolerance_must_exceed_it": beyond,
            "room_at_excluded_end": room,
            "fits": t < budget or (t == budget and not beyond),
            "weights": dict(zip(SIGNALS, [*fixed, *w], strict=True)), "dual": dual}


def _meet(low, high, mean, middle):
    """Whether ranges with the common part from `low` to `high` share a possible exact value.

    One of the ranges is that of the exact weighted mean, half a point on either side of
    `mean + middle`. The common part may be a single point. That point counts unless it is
    the end of that range which one-sided rounding excludes: the upper end when the signals
    were rounded down, the lower end when they were rounded up.
    """
    excluded = mean + middle + HALF if middle > 0 else mean + middle - HALF if middle < 0 else None
    return low < high or (low == high and low != excluded)


def _rows_with_index_label(signals, weights, dots, printed, middle):
    """Rows in which one exact index is possible for these weights, the dot and the printed index together.

    It has to lie in the range that the rounding of the signals leaves around the
    weighted labels, within the allowance of the dot and within half a point of the
    printed index, whose ends both count (a half point is taken to round either way).
    """
    count = 0
    for row, dot, label in zip(signals, dots, printed, strict=True):
        mean = _dot(row, weights)
        low = max(mean + middle - HALF, dot - PLOT_ALLOWANCE, label - HALF)
        high = min(mean + middle + HALF, dot + PLOT_ALLOWANCE, label + HALF)
        count += _meet(low, high, mean, middle)
    return count


def _over_best_sets(signals, targets, fixed, t, number):
    """The lowest and the highest weighted mean of the labels of one row over all best sets of weights.

    A best set is one whose worst error is the minimum t: nonnegative shares with the
    right sum and no row further than t from its target. Rows are numbered from 1.
    """
    n = len(SIGNALS) - len(fixed)
    z = 1 - sum(fixed, F(0))
    a = [row[len(fixed):] for row in signals]
    b = [v - _dot(fixed, row[:len(fixed)]) for row, v in zip(signals, targets, strict=True)]
    lhs = [[sign * x for x in row] for row in a for sign in (1, -1)]
    rhs = [t + sign * v for v in b for sign in (1, -1)]
    base = _dot(fixed, signals[number - 1][:len(fixed)])
    ends = []
    for sign in (1, -1):
        status, value, _ = exact_lp.solve([sign * x for x in a[number - 1]], lhs, rhs, [[1] * n], [z])
        if status != exact_lp.OPTIMAL:
            raise PlotError("no range of a row over the best sets of weights")
        ends.append(base + sign * value)
    return ends[0], ends[1]


def _out_of_reach(mean, label, middle):
    """No exact weighted mean that the rounding of the signals permits lies within half a point of the printed index."""
    return not _meet(max(mean + middle - HALF, label - HALF), min(mean + middle + HALF, label + HALF), mean, middle)


def _labels_out_of_reach(signals, weights, printed, middle, over_best_sets):
    """The rows whose printed index these weights cannot give, whatever is allowed for the dots.

    `weights` is the best set returned. There may be others, so `over_best_sets` gives
    for a row the lowest and the highest weighted mean of its labels over all of them.
    The row is out of reach in every best set when both ends are out of reach on the
    same side of the printed index; the values between two such ends then are as well.
    """
    out = []
    for number, (row, label) in enumerate(zip(signals, printed, strict=True), start=1):
        mean = _dot(row, weights)
        if _out_of_reach(mean, label, middle):
            lowest, highest = over_best_sets(number)
            every = (_out_of_reach(lowest, label, middle) and _out_of_reach(highest, label, middle)
                     and (lowest + middle > label) == (highest + middle > label))
            out.append({"row": number, "weighted_labels": mean, "lowest": lowest, "highest": highest,
                        "printed": label, "in_every_best_set": every})
    return out


def _ranges(dots, means, middle):
    """The additions and the multipliers that fit every row, with the stated weights and the dots taken as exact.

    The mean of the exact scores lies between the mean of the labels plus `low`
    and that mean plus `high`. Rounded to nearest both ends belong to the range;
    rounded down the upper end of the scores does not, so the lower end of each
    pair below does not; rounded up it is the other way round.
    """
    low, high = middle - HALF, middle + HALF
    # The ends of the ratios are quotients of a dot and an end of the range of a mean. This
    # calculation is written for dots above zero and for means whose range begins above zero,
    # also where the range does not hold its lower end: there the quotients stand in the order
    # used below. A range that begins at zero or below can have ratios too, as can other signs;
    # they are not worked out here, and the build stops.
    if min(dots) <= 0 or min(means) + low <= 0:
        raise PlotError("the ratios are worked out only for dots above zero and means whose range begins above zero")
    gaps = [d - m for d, m in zip(dots, means, strict=True)]
    return {"shift": (max(gaps) - high, min(gaps) - low),
            "ratio": (max(d / (m + high) for d, m in zip(dots, means)),
                      min(d / (m + low) for d, m in zip(dots, means)))}


def run(data):
    """The post hoc drawing test, separate from the tests of integer labels."""
    source.check_pdf(source.PDF)
    axis8 = (1200, 1300, 1400)
    axis11 = tuple(range(1200, 1451, 50))
    axis1a, axis6a = (800, 1000, 1200, 1400), (1000, 1200, 1400, 1600)
    with pymupdf.open(source.PDF) as pdf:
        dots, spans, checks = _plot(_form(pdf, 28, 1232, axis8), axis8, data["figure8"])
        top, scatter_error, grid_error, positions, points = _scatter(
            _form(pdf, 15, 1210, (800, 1000, 1200, 1400), 3), dots)
        _signal_axes(pdf)
        alignment, _, checks11 = _plot(_form(pdf, 30, 1248, axis11), axis11, data["figure11"])
        # Figure 1a, and the two panels of Figure 6a that draw all models: 71 and 67 bars.
        form1a, form6a = _form(pdf, 3, 990, axis1a), _form(pdf, 13, 1276, axis6a, 2)
    panels = {}
    for name, page, stream, edge, labels, bars in (
            ("Figure 1a", 3, form1a, "31.572", axis1a, 71),
            ("Figure 6a, by cost", 13, form6a, "33.81975", axis6a, 67),
            ("Figure 6a, by time", 13, form6a, "150.18753", axis6a, 67)):
        middles, tick_error, (left, right) = _bars(stream, edge, labels)
        # The two edges say where in the form the bars were looked for: the two panels of
        # Figure 6a are in one form and have the same number of bars.
        panels[name] = {"page": page, "bars": bars, "left_edge": left, "right_edge": right,
                        "max_tick_error": tick_error,
                        "max_difference": _same_index(middles, dots, bars)}
    signal_rows, signal_gaps = _drawn_signals(
        points, alignment, data["figure12"], dict(zip((r["model"] for r in data["figure8"]), dots, strict=True)))
    signal_errors = [v for row in signal_rows for v in row["height_minus_label"]]

    # Gate K3 already checks names and displayed indexes against the narrow tables.
    raw = keyed.capability_weights()
    shares = [raw[s] / sum(raw.values()) for s in SIGNALS]
    signals = [[r["cells"][s][0] for s in SIGNALS] for r in data["figure10"]]
    means = [_dot(row, shares) for row in signals]
    delta = [v - m for v, m in zip(dots, means, strict=True)]
    control = [sum(w * row["cells"][s][0] for s, w in keyed.ALIGNMENT_WEIGHTS.items())
               for row in data["figure12"]]
    rows, mismatches = [], []
    for i, (row, (lo, hi)) in enumerate(zip(data["figure8"], spans)):
        best = 1 + sum(a > hi for a, _ in spans)
        worst = sum(b >= lo for _, b in spans)
        if row["rank_range"] != (str(best) if best == worst else f"{best}–{worst}"):
            mismatches.append(i + 1)
        rows.append({"row": i + 1, "model": row["model"], "centre": dots[i],
                     "low": lo, "high": hi, "mean": means[i], "gap": delta[i],
                     "figure7a_by_position": top[i], "best": best, "worst": worst})
    # The same two fits for each way of rounding the signals. The target of the
    # weighted labels is the dot moved to the middle of the range of the exact scores.
    fits = {name: {"six": _minimax(signals, [d - middle for d in dots], [F(2, 7)] * 3, OPEN_END[name]),
                   "nine": _minimax(signals, [d - middle for d in dots], [], OPEN_END[name]),
                   **_ranges(dots, means, middle)}
            for name, middle in ROUNDING.items()}
    printed = [r["cells"]["Index"][0] for r in data["figure8"]]
    for name, middle in ROUNDING.items():
        for fit in (fits[name]["six"], fits[name]["nine"]):
            fit["rows_with_index_label"] = _rows_with_index_label(
                signals, list(fit["weights"].values()), dots, printed, middle)
    # For the two fits of the first table: the printed indexes that no best set of their weights gives.
    for fit, fixed in ((fits["nearest"]["six"], [F(2, 7)] * 3), (fits["nearest"]["nine"], [])):
        fit["label_out_of_reach"] = _labels_out_of_reach(
            signals, list(fit["weights"].values()), printed, ROUNDING["nearest"],
            lambda number, fixed=fixed, t=fit["minimax"]: _over_best_sets(signals, dots, fixed, t, number))
    control_error = [d - m for d, m in zip(alignment, control, strict=True)]
    return {
        "n": len(dots), **checks, "max_figure7a_error": scatter_error,
        "figure7a_positions": positions, "figure7a_grid_error": grid_error,
        "figure7a_rounded_matches": sum(abs(x - _grid(d)) < GRID_ERROR for x, d in zip(top, dots)),
        "max_alignment_error": max(map(abs, control_error)),
        "figure11": {"dot_minus_label": checks11["dot_minus_label"],
                     "half_width_minus_label": checks11["half_width_minus_label"],
                     "dot_minus_weighted_labels": _spread(control_error)},
        "panels_with_bars": panels,
        "figure7a_heights": {
            "rows": signal_rows, "matched": [row["row"] for row in signal_rows],
            "unmatched": signal_gaps,
            # How far the search was from another answer: the nearest second model of a row
            # found, and the nearest model of a row without one.
            "next_nearest": min(row["next_nearest"] for row in signal_rows),
            "nearest_unmatched": min((row["nearest"] for row in signal_gaps), default=None),
            "in_figure8": sum(row["in_figure8"] for row in signal_rows),
            "max_weighted_error": max(abs(row["weighted_heights_minus_dot"]) for row in signal_rows),
            "height_minus_label": _spread(signal_errors), "values": len(signal_errors),
            # Rows in which all three heights could be the exact scores under each way of rounding.
            "rows_allowed": {
                "nearest": sum(all(abs(v) <= HALF for v in row["height_minus_label"]) for row in signal_rows),
                "down": sum(all(0 <= v < 1 for v in row["height_minus_label"]) for row in signal_rows),
                "up": sum(all(-1 < v <= 0 for v in row["height_minus_label"]) for row in signal_rows)},
        },
        "rows": rows, "rank_mismatches": mismatches,
        "shift": fits["nearest"]["shift"], "ratio": fits["nearest"]["ratio"],
        "plot_allowance": PLOT_ALLOWANCE, "total_allowance": HALF + PLOT_ALLOWANCE,
        "six": fits["nearest"]["six"],
        "nine": fits["nearest"]["nine"],
        "other_rounding": {name: fits[name] for name in ROUNDING if name != "nearest"},
    }
