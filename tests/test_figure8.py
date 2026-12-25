"""Independent checks for the post hoc Figure 8 analysis."""
from __future__ import annotations

import copy
from fractions import Fraction as F

import pymupdf
import pytest

import figure8
import keyed
import source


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


def test_figure8_allowance(results):
    p = results["figure8_plot"]
    assert p["plot_allowance"] == F("0.1") and p["total_allowance"] == F("0.6")
    for key, low, high in (("six", "0.7954156", "0.7954157"), ("nine", "0.6252814", "0.6252815")):
        fit = p[key]
        assert F(low) < fit["minimax"] < F(high)
        assert not fit["fits"] and fit["minimax"] > p["total_allowance"]
        assert fit["excess_over_rounding"] == fit["minimax"] - F("0.5")


@pytest.mark.parametrize("key", ["six", "nine"])
def test_figure8_certificates(key, results, data):
    """Recover both bounds using all nine columns in their keyed form."""
    p = results["figure8_plot"]
    fit = p[key]
    shares, dual = fit["weights"], fit["dual"]
    assert set(shares) == set(keyed.capability_weights())
    assert sum(shares.values()) == 1 and min(shares.values()) >= 0
    if key == "six":
        assert all(shares[s] == F(2, 7) for s in keyed.MAIN_SIGNALS)
    errors = []
    for row, dot in zip(data["figure10"], p["rows"], strict=True):
        errors.append(sum(row["cells"][s][0] * w for s, w in shares.items()) - dot["centre"])
    assert max(map(abs, errors)) == fit["minimax"]
    terms = dual["terms"]
    assert all(term["sign"] in (-1, 1) and term["multiplier"] >= 0 for term in terms)
    assert sum(term["multiplier"] for term in terms) == 1
    assert all(1 <= term["row"] <= 20 for term in terms)
    assert all(term["sign"] * errors[term["row"] - 1] == fit["minimax"] for term in terms)
    # This signed combination is invariant across all admissible weights
    # because the coefficient on every free share has the same value.
    def combine(values):
        return sum(t["sign"] * t["multiplier"] * values[t["row"] - 1] for t in terms)

    free = keyed.TOOL_SIGNALS if key == "six" else shares
    for s in free:
        assert combine([row["cells"][s][0] for row in data["figure10"]]) == dual["k"]
    assert combine(errors) == dual["lower_bound"] == fit["minimax"]


@pytest.mark.parametrize("key", ["six", "nine"])
def test_figure8_scipy(key, data, results):
    """Solve both problems with a second LP solver and explicit nine-share bounds."""
    scipy = pytest.importorskip("scipy.optimize")
    p = results["figure8_plot"]
    names = (*keyed.MAIN_SIGNALS, *keyed.TOOL_SIGNALS)
    a, b = [], []
    for row, dot in zip(data["figure10"], p["rows"], strict=True):
        x = [row["cells"][s][0] for s in names]
        a.extend((x + [-1], [-v for v in x] + [-1]))
        b.extend((float(dot["centre"]), -float(dot["centre"])))
    bounds = [(0, None)] * 10
    if key == "six":
        bounds[:3] = [(2 / 7, 2 / 7)] * 3
    alt = scipy.linprog([0] * 9 + [1], A_ub=a, b_ub=b, A_eq=[[1] * 9 + [0]], b_eq=[1],
                        bounds=bounds, method="highs")
    assert alt.success
    assert abs(alt.fun - float(p[key]["minimax"])) < 1e-8


def test_figure8_solver_fault():
    """For the identity matrix and target zero, the largest share is at least 1/9."""
    signals = [[int(i == j) for i in range(9)] for j in range(9)]
    fit = figure8._minimax(signals, [F(0)] * 9, [])
    assert fit["minimax"] == F(1, 9)
    assert fit["fits"]


def test_figure8_bad_certificate():
    # The residuals supplied here would imply an error of 1, but both
    # observations actually have zero error for the sole admissible weight.
    with pytest.raises(figure8.PlotError, match="lower and upper"):
        figure8._dual([[1], [1]], [1, 1], [1, -1], 1, 1)


def _stream(xref):
    source.check_pdf()
    with pymupdf.open(source.PDF) as pdf:
        return pdf.xref_stream(xref).decode("latin1")


@pytest.mark.parametrize("entry", [0, 1])
def test_figure8_bad_labels(data, entry):
    rows = copy.deepcopy(data["figure8"])
    pair = list(rows[0]["cells"]["Index"])
    pair[entry] += 1
    rows[0]["cells"]["Index"] = pair
    with pytest.raises(figure8.PlotError, match="round to the label"):
        figure8._plot(_stream(1232), (1200, 1300, 1400), rows)


def test_figure8_bad_midpoint(data):
    stream = _stream(1232).replace("314.633635 252.98 m", "314.633735 252.98 m")
    with pytest.raises(figure8.PlotError, match="midpoint"):
        figure8._plot(stream, (1200, 1300, 1400), data["figure8"])


def test_figure8_bad_scatter():
    # Preserve the three-panel match, but compare the wrong set of 20 centres.
    with pytest.raises(figure8.PlotError, match="Figure 7a and Figure 8"):
        figure8._scatter(_stream(1210), list(range(20)))


@pytest.mark.parametrize(("old", "new", "reason"), [
    ("272.460487", "272.460687", "tick spacing"),
    ("252.98 cm /P0 Do", "252.98 cm /Other Do", "20 dots"),
])
def test_figure8_bad_drawing(data, old, new, reason):
    with pytest.raises(figure8.PlotError, match=reason):
        figure8._plot(_stream(1232).replace(old, new), (1200, 1300, 1400), data["figure8"])
