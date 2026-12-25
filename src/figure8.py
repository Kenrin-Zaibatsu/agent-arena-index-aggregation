"""Post hoc check of the plotted Agent Arena Index in Figure 8.

Only the pinned PDF has these form numbers and drawing commands. The
calibration tests compare parts of that drawing. They do not measure error
against the underlying scores. The extra tenth of a point is an assumption.

How the nine signals were rounded is not stated in the paper, so the fit of
the weights is repeated for rounding to nearest, down and up. The signed
differences between the drawings and the printed labels are kept, because
they show which of the three the index itself follows.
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
# Where an exact score lies around its printed label, given as the middle of that
# range: to nearest [-1/2, 1/2], rounded down [0, 1), rounded up (-1, 0].
ROUNDING = {"nearest": F(0), "down": HALF, "up": -HALF}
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


def _axis(xs, labels):
    """Use the two outer ticks, then check every intermediate tick."""
    if len(xs) != len(labels) or xs != sorted(set(xs)):
        raise PlotError("missing or disordered ticks")

    def index(x):
        return labels[0] + (x - xs[0]) * (labels[-1] - labels[0]) / (xs[-1] - xs[0])

    error = max(abs(index(x) - v) for x, v in zip(xs, labels))
    if error >= F(1, 100000):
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
    """Three Figure 7a panels. Compare sorted positions, without inferring names."""
    ticks = [F(x) for x in re.findall(r"([\d.]+) 25 m\n\1 22.5 l\n\nB", stream)]
    if len(ticks) != 12:
        raise PlotError("expected four ticks per panel of Figure 7a")
    panels = []
    for panel in range(3):
        index, _ = _axis(ticks[4 * panel:4 * panel + 4], (800, 1000, 1200, 1400))
        shifts = re.findall(r"1 0 0 1 ([-\d.]+) [-\d.]+ cm /M" + str(panel) + r" Do", stream)
        centres = sorted(map(index, accumulate(map(F, shifts))), reverse=True)
        if len(centres) != 73 or len(set(centres)) != 73:
            raise PlotError("expected 73 distinct positions in Figure 7a")
        panels.append(centres)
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
    return top, err, grid_error, len(panels[0])


def _dot(x, y):
    return sum(a * b for a, b in zip(x, y, strict=True))


def _dual(a, b, residuals, t, z):
    """Prove that no nonnegative shares summing to z give a worst absolute error below t.

    Row errors are e_i = a_i w - b_i. Take the binding rows with their signs
    s_i and nonnegative multipliers lambda_i summing to one. Write c_j for the
    combined coefficient sum_i lambda_i s_i a_ij of share j, and k for the
    smallest c_j. For *any* admissible w the largest |e_i| is at least the
    weighted mean of s_i e_i, which is sum_j w_j c_j - sum_i lambda_i s_i b_i.
    The shares are nonnegative and sum to z, so that is at least
    k z - sum_i lambda_i s_i b_i. The multipliers are chosen to make this bound
    as large as it can be. Where every share of the best fit is positive, all
    c_j are equal; a share at zero may have a larger one.
    """
    active = [(i, 1 if e >= 0 else -1) for i, e in enumerate(residuals) if abs(e) == t]
    signed = [[s * v for v in a[i]] for i, s in active]
    columns = list(zip(*signed))
    n = len(active)
    right = [s * b[i] for i, s in active]
    # Unknowns: the n multipliers, then k as the difference of two nonnegative numbers.
    below = [[-v for v in col] + [1, -1] for col in columns]        # k <= c_j for every share
    status, _, x = exact_lp.solve(right + [-z, z], below, [0] * len(columns), [[1] * n + [0, 0]], [1])
    lam = x[:n] if status == exact_lp.OPTIMAL else []
    if status != exact_lp.OPTIMAL or min(lam) < 0 or sum(lam) != 1:
        raise PlotError("bad dual multipliers")
    k = min(_dot(lam, col) for col in columns)
    lower_bound = k * z - _dot(lam, right)
    if lower_bound != t:
        raise PlotError("lower and upper bounds disagree")
    return {"lower_bound": lower_bound, "k": k,
            "terms": [{"row": i + 1, "sign": s, "multiplier": v}
                      for (i, s), v in zip(active, lam, strict=True)]}


def _minimax(signals, targets, fixed):
    """Minimise t subject to -t <= A w - b <= t and nonnegative shares."""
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
    return {"minimax": t, "excess_over_rounding": t - HALF, "fits": t <= HALF + PLOT_ALLOWANCE,
            "weights": dict(zip(SIGNALS, [*fixed, *w], strict=True)), "dual": dual}


def run(data):
    """The post hoc drawing test, separate from the tests of integer labels."""
    source.check_pdf(source.PDF)
    axis8 = (1200, 1300, 1400)
    axis11 = tuple(range(1200, 1451, 50))
    with pymupdf.open(source.PDF) as pdf:
        dots, spans, checks = _plot(_form(pdf, 28, 1232, axis8), axis8, data["figure8"])
        top, scatter_error, grid_error, positions = _scatter(
            _form(pdf, 15, 1210, (800, 1000, 1200, 1400), 3), dots)
        alignment, _, checks11 = _plot(_form(pdf, 30, 1248, axis11), axis11, data["figure11"])

    # Gate K3 already checks names and displayed indexes against the narrow tables.
    raw = keyed.capability_weights()
    shares = [raw[s] / sum(raw.values()) for s in SIGNALS]
    signals = [[r["cells"][s][0] for s in SIGNALS] for r in data["figure10"]]
    means = [_dot(row, shares) for row in signals]
    delta = [v - m for v, m in zip(dots, means, strict=True)]
    shift = (max(delta) - HALF, min(delta) + HALF)
    ratio = (max(v / (m + HALF) for v, m in zip(dots, means)),
             min(v / (m - HALF) for v, m in zip(dots, means)))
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
    fits = {name: {"six": _minimax(signals, [d - middle for d in dots], [F(2, 7)] * 3),
                   "nine": _minimax(signals, [d - middle for d in dots], [])}
            for name, middle in ROUNDING.items()}
    control_error = [d - m for d, m in zip(alignment, control, strict=True)]
    return {
        "n": len(dots), **checks, "max_figure7a_error": scatter_error,
        "figure7a_positions": positions, "figure7a_grid_error": grid_error,
        "figure7a_rounded_matches": sum(abs(x - _grid(d)) < GRID_ERROR for x, d in zip(top, dots)),
        "max_alignment_error": max(map(abs, control_error)),
        "figure11": {"dot_minus_label": checks11["dot_minus_label"],
                     "half_width_minus_label": checks11["half_width_minus_label"],
                     "dot_minus_weighted_labels": _spread(control_error)},
        "rows": rows, "rank_mismatches": mismatches, "shift": shift, "ratio": ratio,
        "plot_allowance": PLOT_ALLOWANCE, "total_allowance": HALF + PLOT_ALLOWANCE,
        "six": fits["nearest"]["six"],
        "nine": fits["nearest"]["nine"],
        "other_rounding": {name: fits[name] for name in ROUNDING if name != "nearest"},
    }
