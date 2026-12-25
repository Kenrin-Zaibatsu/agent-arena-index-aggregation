"""Stage A: the tests of the pre-registration (§5) on the keyed figures.

The later rank checks and Figure 8 plot analysis are separate from the
frozen tests. The plot analysis also reads drawing commands in the PDF.

Every rounding test is exact (`Fraction`). The functions take the weights as
arguments, so the tests can feed them wrong weights and see the result change.
"""
from __future__ import annotations

from fractions import Fraction as F
from math import sqrt

import exact_lp
import figure8
import keyed

HALF = F(1, 2)

# §3.2 of the pre-registration: where P − M can lie, for each way of writing
# the signals and the index as whole numbers. (low, low closed, high, high closed)
CONVENTIONS = (
    ("nearest", "nearest", F(-1), True, F(1), True),
    ("down", "nearest", F(-1, 2), True, F(3, 2), False),
    ("up", "nearest", F(-3, 2), False, F(1, 2), True),
    ("nearest", "down", F(-3, 2), False, F(1, 2), True),
    ("nearest", "up", F(-1, 2), True, F(3, 2), False),
    ("down", "down", F(-1), False, F(1), False),
    ("up", "up", F(-1), False, F(1), False),
    ("down", "up", F(0), True, F(2), False),
    ("up", "down", F(-2), False, F(0), True),
)


def normalised(weights: dict[str, F]) -> dict[str, F]:
    total = sum(weights.values())
    return {name: w / total for name, w in weights.items()}


def weighted_mean(cells: dict, weights: dict[str, F], part: int = 0) -> F:
    """Weighted mean of the printed values (part 0) or of the printed ± (part 1)."""
    w = normalised(weights)
    return sum(w[name] * cells[name][part] for name in w)


def gaps(rows: list[dict], index: str, weights: dict[str, F]) -> list[dict]:
    """Per row: printed index P, weighted mean M of the printed signals, g = P − M."""
    out = []
    for row in rows:
        p = F(row["cells"][index][0])
        m = weighted_mean(row["cells"], weights)
        out.append({"row": row["row"], "model": row["model"], "P": p, "M": m, "g": p - m})
    return out


def a1_stated_average(g: list[dict]) -> dict:
    fits = [r["row"] for r in g if abs(r["g"]) <= 1]
    values = [r["g"] for r in g]
    return {"fits": fits, "min": min(values), "max": max(values),
            "mean": sum(values) / len(values), "n": len(values)}


def rows_fitting_constant(g: list[dict], constant) -> list[int]:
    """Rows whose printed index is within rounding of weighted mean + constant."""
    c = F(constant)
    return [r["row"] for r in g if abs(r["g"] - c) <= 1]


def _inside(value: F, low: F, low_closed: bool, high: F, high_closed: bool) -> bool:
    above = value >= low if low_closed else value > low
    below = value <= high if high_closed else value < high
    return above and below


def a2_conventions(g: list[dict]) -> dict:
    pairs = []
    for signals, index, low, low_closed, high, high_closed in CONVENTIONS:
        fits = [r["row"] for r in g if _inside(r["g"], low, low_closed, high, high_closed)]
        pairs.append({"signals": signals, "index": index, "low": low, "low_closed": low_closed,
                      "high": high, "high_closed": high_closed, "fits": fits})
    return {"pairs": pairs, "below_two": [r["row"] for r in g if abs(r["g"]) < 2]}


def a3_constant(g: list[dict]) -> dict:
    low_row = max(g, key=lambda r: r["g"])
    high_row = min(g, key=lambda r: r["g"])
    low, high = low_row["g"] - 1, high_row["g"] + 1
    return {"low": low, "high": high, "empty": low > high,
            "low_set_by": low_row["row"], "high_set_by": high_row["row"]}


def a4_ratio(g: list[dict]) -> dict:
    lows = [((r["P"] - HALF) / (r["M"] + HALF), r["row"]) for r in g]
    highs = [((r["P"] + HALF) / (r["M"] - HALF), r["row"]) for r in g]
    low, low_row = max(lows)
    high, high_row = min(highs)
    return {"low": low, "high": high, "empty": low > high,
            "low_set_by": low_row, "high_set_by": high_row}


def a5_rounded_tool_weights(rows: list[dict], g: list[dict], delta: F,
                            tool_names=keyed.TOOL_SIGNALS, total: F = F(7, 2)) -> dict:
    """Tool weights within ±delta of the table, same sum, no constant.

    For one row the weighted mean moves most when delta is added to the three
    highest tool scores and taken from the three lowest. A row that misses even
    then rules out every choice of weights in the box.
    """
    per_row = []
    for row, r in zip(rows, g):
        scores = sorted(row["cells"][name][0] for name in tool_names)
        half = len(scores) // 2
        reach = delta * (sum(scores[half:]) - sum(scores[:half])) / total
        per_row.append({"row": r["row"], "reach": reach, "can_fit": abs(r["g"]) <= 1 + reach})
    failing = [p["row"] for p in per_row if not p["can_fit"]]
    return {"delta": delta, "per_row": per_row, "rows_that_cannot_fit": failing,
            "largest_reach": max(p["reach"] for p in per_row),
            "no_solution": bool(failing)}


def _row_constraints(rows, index, names, fixed: dict[str, F], total: F):
    """Inequalities |P − (fixed part + Σ u·p) / total| <= 1 for unknown weights u."""
    a_ub, b_ub = [], []
    for row in rows:
        cells = row["cells"]
        p = F(cells[index][0])
        base = sum(w * cells[name][0] for name, w in fixed.items())
        coeffs = [F(cells[name][0]) for name in names]
        a_ub.append(coeffs)
        b_ub.append(total * (p + 1) - base)
        a_ub.append([-v for v in coeffs])
        b_ub.append(-(total * (p - 1) - base))
    return a_ub, b_ub


def a6_free_tool_weights(rows: list[dict]) -> dict:
    """Six tool weights >= 0 adding to 0.5, main weights 1, no constant."""
    names = list(keyed.TOOL_SIGNALS)
    fixed = {name: F(1) for name in keyed.MAIN_SIGNALS}
    a_ub, b_ub = _row_constraints(rows, keyed.INDEX_10, names, fixed, F(7, 2))
    a_eq, b_eq = [[1] * len(names)], [HALF]
    return _ranges(names, a_ub, b_ub, a_eq, b_eq)


def a9_all_weights_free(rows: list[dict]) -> dict:
    """Nine weights >= 0 adding to 1, no constant."""
    names = [*keyed.MAIN_SIGNALS, *keyed.TOOL_SIGNALS]
    a_ub, b_ub = _row_constraints(rows, keyed.INDEX_10, names, {}, F(1))
    a_eq, b_eq = [[1] * len(names)], [F(1)]
    return _ranges(names, a_ub, b_ub, a_eq, b_eq)


def _ranges(names, a_ub, b_ub, a_eq, b_eq) -> dict:
    out = {}
    for k, name in enumerate(names):
        ends = exact_lp.value_range(k, len(names), a_ub, b_ub, a_eq, b_eq)
        if ends is None:
            return {"feasible": False, "ranges": {}}
        out[name] = ends
    return {"feasible": True, "ranges": out}


def a7_alignment(rows: list[dict], weights: dict[str, F] | None = None) -> dict:
    g = gaps(rows, keyed.INDEX_12, weights or keyed.ALIGNMENT_WEIGHTS)
    return {"rows": g, **a1_stated_average(g)}


def a8_index_interval(rows: list[dict], index: str, weights: dict[str, F]) -> dict:
    """Printed ± of the index against the values for independent and for fully
    dependent signals, built from the printed ± of the signals."""
    w = normalised(weights)
    per_row, inside, inside_slack = [], [], []
    for row in rows:
        cells = row["cells"]
        h = F(cells[index][1])
        independent_sq = sum((w[n] * cells[n][1]) ** 2 for n in w)
        dependent = sum(w[n] * cells[n][1] for n in w)
        if independent_sq <= h * h and h <= dependent:
            inside.append(row["row"])
        low_sq = sum((w[n] * max(F(cells[n][1]) - HALF, F(0))) ** 2 for n in w)
        high = sum(w[n] * (cells[n][1] + HALF) for n in w)
        if low_sq <= (h + HALF) ** 2 and h - HALF <= high:
            inside_slack.append(row["row"])
        independent = sqrt(independent_sq)
        per_row.append({"row": row["row"], "model": row["model"], "printed": int(h),
                        "independent": independent, "dependent": float(dependent),
                        "ratio": float(h) / independent})
    ratios = [p["ratio"] for p in per_row]
    return {"per_row": per_row, "inside": inside, "inside_slack": inside_slack,
            "ratio_min": min(ratios), "ratio_max": max(ratios)}


def a10_constant_and_ratio(g: list[dict]) -> dict:
    """J = r·M + c with r > 0. Unknowns: r, c+ and c− (c = c+ − c−)."""
    a_ub, b_ub = [], []
    for r in g:
        a_ub.append([r["M"] - HALF, 1, -1])
        b_ub.append(r["P"] + HALF)
        a_ub.append([-(r["M"] + HALF), -1, 1])
        b_ub.append(-(r["P"] - HALF))
    r_range = exact_lp.value_range(0, 3, a_ub, b_ub)
    if r_range is None:
        return {"feasible": False}
    ends = []
    for sign in (1, -1):
        status, value, _ = exact_lp.solve([0, sign, -sign], a_ub, b_ub)
        ends.append(sign * value if status == exact_lp.OPTIMAL else None)
    return {"feasible": True, "r": r_range, "c": tuple(ends)}


def a11_order(rows: list[dict], index: str) -> dict:
    values = [row["cells"][index][0] for row in rows]
    return {"descending": all(a >= b for a, b in zip(values, values[1:])),
            "ties": [i + 1 for i, (a, b) in enumerate(zip(values, values[1:])) if a == b]}


def _span(row: dict) -> tuple[int, int]:
    value, pm = row["cells"]["Index"]
    return value - pm, value + pm


def a12_rank_ranges(rows: list[dict], outside: list[dict] = ()) -> dict:
    """Added after freezing. The rule of p. 28 applied to the 20 printed intervals.

    Best rank: one more than the number of models whose interval lies entirely
    above. Worst rank: one more than the number of other models whose interval
    does not lie entirely below. If the figure holds the 20 highest models of
    its ranking, models outside it cannot change a best rank; they can only
    raise a worst rank. `outside` holds rows of another figure of the same
    board for models that are not in this figure.
    """
    spans = [_span(r) for r in rows]
    names = {r["model"] for r in rows}
    others = [(r["model"], _span(r)) for r in outside if r["model"] not in names]
    out = []
    for i, row in enumerate(rows):
        low, high = spans[i]
        best = 1 + sum(1 for j, (lo, _) in enumerate(spans) if j != i and lo > high)
        worst = 1 + sum(1 for j, (_, hi) in enumerate(spans) if j != i and hi >= low)
        reaching = [name for name, (_, hi) in others if hi >= low]
        reaching_open = [name for name, (_, hi) in others if abs(hi - low) <= 2]
        # Each printed end may be off by up to 1 (index ±0.5, half-width ±0.5),
        # so two ends count as close when they differ by 2 or less.
        best_open = sum(1 for j, (lo, _) in enumerate(spans) if j != i and abs(lo - high) <= 2)
        worst_open = sum(1 for j, (_, hi) in enumerate(spans) if j != i and abs(hi - low) <= 2)
        text = row["rank_range"].replace("–", "-")
        printed_best, _, printed_worst = text.partition("-")
        printed_best = int(printed_best)
        printed_worst = int(printed_worst) if printed_worst else printed_best
        out.append({"row": row["row"], "model": row["model"], "printed": row["rank_range"],
                    "printed_best": printed_best, "printed_worst": printed_worst,
                    "best": best, "worst": worst,
                    "best_open": best_open, "worst_open": worst_open,
                    "outside_reaching": reaching, "outside_open": reaching_open})
    return {"rows": out,
            "outside_considered": [name for name, _ in others],
            "worst_below_outside": [r["row"] for r in out
                                    if r["printed_worst"] < r["worst"] + len(r["outside_reaching"])],
            "best_equal": [r["row"] for r in out if r["best"] == r["printed_best"]],
            "worst_equal": [r["row"] for r in out if r["worst"] == r["printed_worst"]],
            "worst_printed_higher": [r["row"] for r in out if r["printed_worst"] > r["worst"]],
            "worst_printed_lower": [r["row"] for r in out if r["printed_worst"] < r["worst"]]}


def run(data: dict) -> dict:
    """All tests of Stage A on keyed data that passed the gates."""
    rows10, rows12 = data["figure10"], data["figure12"]
    weights = keyed.capability_weights()
    g = gaps(rows10, keyed.INDEX_10, weights)
    return {
        "gaps": g,
        "figure8_plot": figure8.run(data),
        "a1": a1_stated_average(g),
        "a2": a2_conventions(g),
        "a3": a3_constant(g),
        "a4": a4_ratio(g),
        "a5": [a5_rounded_tool_weights(rows10, g, F(5, 10000)),
               a5_rounded_tool_weights(rows10, g, F(5, 1000))],
        "a6": a6_free_tool_weights(rows10),
        "a7": a7_alignment(rows12),
        "a8": a8_index_interval(rows10, keyed.INDEX_10, weights),
        "a8_alignment": a8_index_interval(rows12, keyed.INDEX_12, keyed.ALIGNMENT_WEIGHTS),
        "a9": a9_all_weights_free(rows10),
        "a10": a10_constant_and_ratio(g),
        "a11": {"figure10": a11_order(rows10, keyed.INDEX_10),
                "figure12": a11_order(rows12, keyed.INDEX_12)},
        "a12": {"figure8": a12_rank_ranges(data["figure8"], data.get("figure9", ())),
                "figure9": a12_rank_ranges(data["figure9"]),
                "figure11": a12_rank_ranges(data["figure11"])},
    }
