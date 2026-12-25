"""Independent checks for the post hoc Figure 8 analysis.

The cases that make each safeguard of `src/figure8.py` stop are in
`test_figure8_guards.py`.
"""
from __future__ import annotations

from fractions import Fraction as F

import pymupdf
import pytest

import figure8
import keyed
import source

HALF = F(1, 2)
# The two fits under each way of rounding the signals: (rounding, weights, lower and upper bound of the minimum).
FITS = [("nearest", "six", "0.7954156", "0.7954157"), ("nearest", "nine", "0.6252814", "0.6252815"),
        ("down", "six", "0.6434574", "0.6434575"), ("down", "nine", "0.5113069", "0.5113070"),
        ("up", "six", "1.0649576", "1.0649577"), ("up", "nine", "0.7396360", "0.7396361")]
FIT_IDS = [f"{way}-{key}" for way, key, _, _ in FITS]


def _fit(p, way, key):
    return p[key] if way == "nearest" else p["other_rounding"][way][key]


def test_figure8_drawing(results):
    p = results["figure8_plot"]
    assert p["tick_labels"] == (1200, 1300, 1400)
    assert p["tick_positions"] == [F("239.354043"), F("272.460487"), F("305.566930")]
    assert p["n"] == len(p["rows"]) == 20
    assert 0 < p["max_tick_error"] < F("0.000002")
    assert 0 < p["max_midpoint_error"] < F("0.000002")
    assert F("0.496") < p["max_label_error"] < F("0.497")
    assert F("0.469") < p["max_half_width_error"] < F("0.470")
    assert F("0.00479") < p["max_figure7a_error"] < F("0.00480")
    assert F("0.31520") < p["max_alignment_error"] < F("0.31522")
    assert p["max_label_error"] == max(-p["dot_minus_label"]["min"], p["dot_minus_label"]["max"])
    assert p["max_alignment_error"] == max(-p["figure11"]["dot_minus_weighted_labels"]["min"],
                                           p["figure11"]["dot_minus_weighted_labels"]["max"])
    assert p["rank_mismatches"] == []
    # The integer intervals overlap. Their plotted ends appear in the reverse order.
    assert F("1220.619") < p["rows"][13]["low"] < F("1220.620")
    assert F("1220.205") < p["rows"][17]["high"] < F("1220.206")
    assert p["rows"][13]["worst"] == 18 and p["rows"][17]["best"] == 15


def test_figure8_rendered_coordinates(data, results):
    """Check page coordinates after transforms, independently of form parsing."""
    with pymupdf.open(source.PDF) as pdf:
        paths = pdf[27].get_drawings()
    ticks = sorted(p["rect"].x0 for p in paths if p["type"] == "fs" and p["rect"].width == 0)
    bars = sorted((p["rect"] for p in paths if p["type"] == "s" and p["rect"].height == 0
                   and p["rect"].width > 1), key=lambda r: r.y0)[:20]
    markers = sorted((p["rect"] for p in paths if p["type"] == "f" and len(p["items"]) == 8),
                     key=lambda r: r.y0)[:20]
    assert len(ticks) == 3 and len(markers) == len(bars) == 20

    def scale(x):
        return 1300 + (x - ticks[1]) * 100 / (ticks[2] - ticks[1])

    for i, row in enumerate(results["figure8_plot"]["rows"]):
        assert row["model"] == data["figure10"][i]["model"]
        assert row["mean"] == results["gaps"][i]["M"]
        assert row["gap"] == row["centre"] - row["mean"]
        assert abs(scale((markers[i].x0 + markers[i].x1) / 2) - float(row["centre"])) < .001
        assert abs(scale(bars[i].x0) - float(row["low"])) < .001
        assert abs(scale(bars[i].x1) - float(row["high"])) < .001


def test_figure8_ranges(results):
    p = results["figure8_plot"]
    lo, hi = p["shift"]
    assert lo == F(10583526253, 4634902090) and hi == F(18145487053, 6621288700)
    assert (lo, hi) == (p["rows"][16]["gap"] - F("0.5"), p["rows"][13]["gap"] + F("0.5"))
    assert p["ratio"] == (F(28014023895382, 27961106264117), F(16801340498075, 16766559671914))
    for c in p["shift"]:
        assert max(abs(row["centre"] - row["mean"] - c) for row in p["rows"]) == F("0.5")
    for r in p["ratio"]:
        assert max(abs(row["centre"] / r - row["mean"]) for row in p["rows"]) == F("0.5")
    assert results["a3"]["low"] == F("2.15") and results["a3"]["high"] == 3
    assert results["a6"]["feasible"] and results["a9"]["feasible"]


def test_figure8_signed_differences(results):
    """Which way the labels were rounded: a drawn value on both sides of its label means to nearest."""
    p = results["figure8_plot"]
    f11 = p["figure11"]
    for spread, low, high, above, below in (
            (p["dot_minus_label"], "-0.49625", "0.38294", 10, 10),
            (p["half_width_minus_label"], "-0.46951", "0.34734", 7, 13),
            (f11["dot_minus_label"], "-0.49272", "0.47571", 6, 14),
            (f11["half_width_minus_label"], "-0.49568", "0.48408", 16, 4),
            (f11["dot_minus_weighted_labels"], "-0.31521", "0.25728", 14, 6)):
        assert F(low) - F("0.00001") < spread["min"] < F(low) + F("0.00001")
        assert F(high) - F("0.00001") < spread["max"] < F(high) + F("0.00001")
        assert (spread["above"], spread["below"]) == (above, below)
        assert -HALF < spread["min"] < 0 < spread["max"] < HALF
    # The same differences from the rows, without the helper that counts them.
    labels = [row["centre"] - round(row["centre"]) for row in p["rows"]]
    assert (min(labels), max(labels)) == (p["dot_minus_label"]["min"], p["dot_minus_label"]["max"])
    assert sum(v > 0 for v in labels) == 10


def test_figure7a_is_figure8_to_two_decimals(results):
    p = results["figure8_plot"]
    assert p["figure7a_positions"] == 73 and p["figure7a_rounded_matches"] == p["n"] == 20
    assert 0 < p["figure7a_grid_error"] < F("0.000002")
    for row in p["rows"]:
        # Python rounds the fraction itself to two decimals; no dot lies on a half hundredth.
        assert abs(row["figure7a_by_position"] - round(row["centre"], 2)) < F("0.000002")
        assert abs(row["figure7a_by_position"] - row["centre"]) < F("0.005002")
    # The dots carry more than two decimals: most lie well away from a two-decimal number.
    assert sum(abs(row["centre"] - round(row["centre"], 2)) > F("0.001") for row in p["rows"]) >= 15


def test_figure8_allowance(results):
    p = results["figure8_plot"]
    assert p["plot_allowance"] == F("0.1") and p["total_allowance"] == F("0.6")
    assert set(p["other_rounding"]) == {"down", "up"}
    fitting = []
    for way, key, low, high in FITS:
        fit = _fit(p, way, key)
        assert F(low) < fit["minimax"] < F(high), (way, key)
        assert fit["fits"] == (fit["minimax"] <= p["total_allowance"])
        assert fit["excess_over_rounding"] == fit["minimax"] - HALF
        if fit["fits"]:
            fitting.append((way, key))
    # With a tenth of a point per dot only nine free weights with signals rounded down fit.
    assert fitting == [("down", "nine")]


@pytest.mark.parametrize("way, key, low, high", FITS, ids=FIT_IDS)
def test_figure8_certificates(way, key, low, high, results, data):
    """Recover the bound of each of the six fits from the rows named in its certificate."""
    p = results["figure8_plot"]
    fit = _fit(p, way, key)
    shares, dual = fit["weights"], fit["dual"]
    assert set(shares) == set(keyed.capability_weights())
    assert sum(shares.values()) == 1 and min(shares.values()) >= 0
    if key == "six":
        assert all(shares[s] == F(2, 7) for s in keyed.MAIN_SIGNALS)
    # The target is the dot moved to the middle of where the exact scores can lie.
    middle = figure8.ROUNDING[way]
    assert middle == {"nearest": 0, "down": HALF, "up": -HALF}[way]
    targets = [dot["centre"] - middle for dot in p["rows"]]
    errors = []
    for row, target in zip(data["figure10"], targets, strict=True):
        errors.append(sum(row["cells"][s][0] * w for s, w in shares.items()) - target)
    assert max(map(abs, errors)) == fit["minimax"]
    terms = dual["terms"]
    assert all(term["sign"] in (-1, 1) and term["multiplier"] >= 0 for term in terms)
    assert sum(term["multiplier"] for term in terms) == 1
    assert all(1 <= term["row"] <= 20 for term in terms)
    assert all(term["sign"] * errors[term["row"] - 1] == fit["minimax"] for term in terms)

    def combine(values):
        return sum(t["sign"] * t["multiplier"] * values[t["row"] - 1] for t in terms)

    # For any admissible weights the worst error is at least the combined error, and that is
    # at least k times the free share minus the combined target, because no free column
    # combines to less than k. A share above zero in the best fit combines to exactly k.
    free = keyed.TOOL_SIGNALS if key == "six" else tuple(shares)
    fixed = [s for s in shares if s not in free]
    column = {s: combine([row["cells"][s][0] for row in data["figure10"]]) for s in shares}
    assert min(column[s] for s in free) == dual["k"]
    assert all(column[s] == dual["k"] for s in free if shares[s] > 0)
    z = 1 - sum(shares[s] for s in fixed)
    bound = dual["k"] * z + sum(shares[s] * column[s] for s in fixed) - combine(targets)
    assert bound == dual["lower_bound"] == fit["minimax"] == combine(errors)
    if (way, key) == ("up", "six"):
        # The one fit with a share at zero, where the columns need not all combine to k.
        assert [s for s in free if shares[s] == 0] == ["Web retrieval"]


@pytest.mark.parametrize("way, key, low, high", FITS, ids=FIT_IDS)
def test_figure8_scipy(way, key, low, high, data, results):
    """Solve each of the six problems with a second LP solver and explicit nine-share bounds."""
    scipy = pytest.importorskip("scipy.optimize")
    p = results["figure8_plot"]
    names = (*keyed.MAIN_SIGNALS, *keyed.TOOL_SIGNALS)
    middle = {"nearest": 0.0, "down": 0.5, "up": -0.5}[way]
    a, b = [], []
    for row, dot in zip(data["figure10"], p["rows"], strict=True):
        x = [row["cells"][s][0] for s in names]
        a.extend((x + [-1], [-v for v in x] + [-1]))
        b.extend((float(dot["centre"]) - middle, -(float(dot["centre"]) - middle)))
    bounds = [(0, None)] * 10
    if key == "six":
        bounds[:3] = [(2 / 7, 2 / 7)] * 3
    alt = scipy.linprog([0] * 9 + [1], A_ub=a, b_ub=b, A_eq=[[1] * 9 + [0]], b_eq=[1],
                        bounds=bounds, method="highs")
    assert alt.success
    assert abs(alt.fun - float(_fit(p, way, key)["minimax"])) < 1e-8


def test_figure8_solver_fault():
    """For the identity matrix and target zero, the largest share is at least 1/9."""
    signals = [[int(i == j) for i in range(9)] for j in range(9)]
    fit = figure8._minimax(signals, [F(0)] * 9, [])
    assert fit["minimax"] == F(1, 9)
    assert fit["fits"]


def test_figure8_bound_with_a_share_at_zero():
    """One row (1, 5, ..., 5) with target zero: the best fit puts everything on the first share.

    The other eight shares are zero and their columns combine to 5, more than
    the 1 of the first. The lower bound uses the smallest of them and equals
    the error of 1.
    """
    fit = figure8._minimax([[1] + [5] * 8], [F(0)], [])
    assert fit["minimax"] == 1 and not fit["fits"]
    assert list(fit["weights"].values()) == [1] + [0] * 8
    assert fit["dual"]["k"] == 1 and fit["dual"]["lower_bound"] == 1
    assert fit["dual"]["terms"] == [{"row": 1, "sign": 1, "multiplier": 1}]
