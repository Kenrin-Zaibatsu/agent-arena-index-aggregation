"""Independent checks for the post hoc Figure 8 analysis.

The cases that make each safeguard of `src/figure8.py` stop are in
`test_figure8_guards.py`.

The two worst-error calculations for each way of rounding the signals are
called fits in the code and in the names below; the report keeps that word for
its least-squares fits.
"""
from __future__ import annotations

import re
from collections import Counter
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


def _placed(pdf, page, xref):
    """How a page places a form along x: the scale and the shift of the matrix in force where the
    page draws the form, followed through the page's own operators (`q`, `Q`, `cm`, `Do`)."""
    sheet = pdf[page - 1]
    names = {name: number for number, name, _, _ in sheet.get_xobjects()}
    text = b"\n".join(pdf.xref_stream(number) for number in sheet.get_contents()).decode("latin-1")
    text = re.sub(r"\((?:\\.|[^\\()])*\)|<[0-9A-Fa-f\s]*>", " ", text)      # the strings of the page's text are no operators
    matrix, kept, numbers, name, found = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), [], [], None, []
    for token in re.findall(r"/[^\s/\[\]<>()]+|[-+]?(?:\d+\.?\d*|\.\d+)|[A-Za-z*'\"]+", text):
        if token[0] in "+-.0123456789":
            numbers.append(float(token))
            continue
        if token == "q":
            kept.append(matrix)
        elif token == "Q":
            matrix = kept.pop()
        elif token == "cm":
            a, b, c, d, e, f = numbers[-6:]
            A, B, C, D, E, G = matrix
            matrix = (a * A + b * C, a * B + b * D, c * A + d * C, c * B + d * D, e * A + f * C + E, e * B + f * D + G)
        elif token == "Do" and names.get(name) == xref:
            found.append(matrix)
        name = token[1:] if token.startswith("/") else name
        numbers = []
    (scale, turned, sheared, _, shift, _), = found      # the page draws the form once
    assert turned == sheared == 0
    return scale, shift


def _frames(sheet, times=7):
    """The rectangles that a page sets as a frame exactly this many times, in the units of the page."""
    seen = Counter(tuple(item[1]) for path in sheet.get_drawings(extended=True) if path["type"] == "clip"
                   for item in path["items"] if item[0] == "re")
    return [frame for frame, count in seen.items() if count == times]


def test_figure8_rendered_bars(results):
    """Figures 1a and 6a as the page draws them, independently of the reading of their forms.

    The frame of a panel is taken from the page: the one rectangle that the page sets as a frame
    seven times with its left side at the place given below, in the units of the page. The ticks
    are the short strokes just left of that frame, each panel's own. The build read each panel
    between two edges in the units of its form. Page 3 draws its form at a scale of 1.00005 and
    page 13 at 0.89658; carried over by the matrix with which the page draws the form, the two
    edges are the two sides of the frame.
    """
    dots = [float(row["centre"]) for row in results["figure8_plot"]["rows"]]
    stored = results["figure8_plot"]["panels_with_bars"]
    frames, placed = {}, {}
    with pymupdf.open(source.PDF) as pdf:
        for name, page, xref, left_side, tick_x, labels in (
                ("Figure 1a", 3, 990, 103.711, 101.21, (800, 1000, 1200, 1400)),
                ("Figure 6a, by cost", 13, 1276, 102.322, 100.081, (1000, 1200, 1400, 1600)),
                ("Figure 6a, by time", 13, 1276, 206.655, 204.414, (1000, 1200, 1400, 1600))):
            sheet = pdf[page - 1]
            (x0, y0, x1, y1), = [frame for frame in _frames(sheet) if abs(frame[0] - left_side) < .001]
            frames[name] = (x0, x1)
            paths = sheet.get_drawings()
            ticks = sorted((q["rect"].y0 for q in paths if q["type"] == "fs" and q["rect"].height == 0
                            and abs(q["rect"].x0 - tick_x) < 0.01 and y0 < q["rect"].y0 < y1), reverse=True)
            assert len(ticks) == len(labels) and x0 - 3 < tick_x < x0, name
            # A bar lies inside the frame. The frame's left side is drawn as a stroke too, from its
            # lower to its upper side, and so does not lie inside.
            bars = [q["rect"] for q in paths if q["type"] == "s" and q["rect"].width == 0 and q["rect"].height > 0
                    and x0 < q["rect"].x0 < x1 and y0 < q["rect"].y0 and q["rect"].y1 < y1]
            assert len(bars) == stored[name]["bars"] and stored[name]["page"] == page, name
            # The two edges between which the build looked for the bars, carried over to the page.
            placed[name] = scale, shift = _placed(pdf, page, xref)
            assert abs(shift + scale * float(stored[name]["left_edge"]) - x0) < .001, name
            assert abs(shift + scale * float(stored[name]["right_edge"]) - x1) < .001, name
            # Each bar is the interval of one model: a round mark stands at its middle, and there are no other marks.
            marks = [q["rect"] for q in paths if q["type"] in ("f", "fs") and len(q["items"]) >= 4
                     and x0 < q["rect"].x0 < x1 and y0 < q["rect"].y0 < y1
                     and 1 < q["rect"].width < 8 and abs(q["rect"].width - q["rect"].height) < .5]
            assert len(marks) == len(bars), name
            for bar in bars:
                assert any(abs((m.x0 + m.x1) / 2 - bar.x0) < .05 and abs((m.y0 + m.y1) / 2 - (bar.y0 + bar.y1) / 2) < .05
                           for m in marks), name

            def scale_of(y):
                return labels[0] + (ticks[0] - y) * (labels[-1] - labels[0]) / (ticks[0] - ticks[-1])

            middles = sorted((scale_of((r.y0 + r.y1) / 2) for r in bars), reverse=True)
            assert max(abs(m - d) for m, d in zip(middles[:20], dots, strict=True)) < .001, name
            # The twenty-first bar is no dot of Figure 8: it lies well below the lowest of them.
            assert middles[20] < dots[-1] - 1, name
    assert placed == {"Figure 1a": (1.00005, 72.137), "Figure 6a, by cost": (0.89658, 72.0),
                      "Figure 6a, by time": (0.89658, 72.0)}
    # The two panels of Figure 6a are drawn by one form, have the same number of bars and agree with
    # Figure 8 equally well, so the numbers above would be the same had one panel been read twice.
    # The edges tell them apart: each pair is the frame of its own panel, and the two frames stand
    # side by side on the page.
    cost, time = stored["Figure 6a, by cost"], stored["Figure 6a, by time"]
    assert cost["right_edge"] < time["left_edge"]
    assert frames["Figure 6a, by cost"][1] < frames["Figure 6a, by time"][0]
    assert abs((frames["Figure 6a, by cost"][1] - frames["Figure 6a, by cost"][0]) - 93.380) < .001
    assert abs((frames["Figure 6a, by time"][0] - frames["Figure 6a, by cost"][0]) - 104.333) < .001


def test_the_highest_bars_of_figures_1a_and_6a_are_the_dots(results):
    bars = results["figure8_plot"]["panels_with_bars"]
    assert {name: (panel["page"], panel["bars"]) for name, panel in bars.items()} == {
        "Figure 1a": (3, 71), "Figure 6a, by cost": (13, 67), "Figure 6a, by time": (13, 67)}
    # Where each panel was read, as the PDF writes its left edge.
    assert {name: panel["left_edge"] for name, panel in bars.items()} == {
        "Figure 1a": F("31.572"), "Figure 6a, by cost": F("33.81975"), "Figure 6a, by time": F("150.18753")}
    # Each right edge is the left one plus the width of the frame as the PDF writes it.
    assert {name: panel["right_edge"] for name, panel in bars.items()} == {
        "Figure 1a": F("31.572") + F("153.4537700787"), "Figure 6a, by cost": F("33.81975") + F("104.15138"),
        "Figure 6a, by time": F("150.18753") + F("104.15138")}
    assert [float(panel["right_edge"]) for panel in bars.values()] == [185.0257700787, 137.97113, 254.33891]
    assert F("0.000006") < bars["Figure 1a"]["max_difference"] < F("0.000007")
    for name in ("Figure 6a, by cost", "Figure 6a, by time"):
        assert F("0.000036") < bars[name]["max_difference"] < F("0.000037")
    assert all(0 < panel["max_tick_error"] < F("0.00004") for panel in bars.values())
    assert max(panel["max_difference"] for panel in bars.values()) < figure8.DRAWN


def test_the_panels_of_figure_6a_that_were_read_stand_under_all_models(data, results):
    """Figure 6a prints two headings, each over two panels. The names printed in the panels tell which pair
    draws every model: the pair under “All models”, on the left."""
    source.check_pdf()
    with pymupdf.open(source.PDF) as pdf:
        words = pdf[12].get_text("words")                       # page 13: x0, y0, x1, y1, word, ...
    # The headings of Figure 6a are the first of their kind on the page; those of Figure 6b come below.
    tops = sorted(w[1] for w in words if w[4] == "All")
    assert len(tops) == 2
    part = [w for w in words if w[1] < tops[1] - 1]             # everything above the headings of Figure 6b
    heads = sorted((w[0], w[2], w[4]) for w in part if w[4] in ("All", "Open-weights"))
    assert [name for _, _, name in heads] == ["All", "Open-weights"]
    (_, all_right, _), (open_left, _, _) = heads
    row = sorted((w[0], w[4]) for w in part if abs(w[1] - tops[0]) < 1)
    assert [name for _, name in row] == ["All", "models", "Open-weights", "models"]
    # A closed-weights model of Figure 8 is named in two panels, both left of the second heading.
    assert data["figure8"][0]["model"] == "Claude Fable 5.2 (Max)"
    fable = sorted(w[2] for w in part if w[4] == "Fable")
    assert len(fable) == 2 and fable[1] < open_left
    # Open-weights models are named in two panels as well, both right of the first heading.
    for name in ("Hy4", "Qwen4-35B-A3B"):
        found = sorted(w[0] for w in part if w[4] == name)
        assert len(found) == 2 and found[0] > all_right, name
    # The build reads the two panels of one form, 67 bars each, and their 20 highest are the dots of Figure 8.
    bars = results["figure8_plot"]["panels_with_bars"]
    assert (bars["Figure 6a, by cost"]["bars"], bars["Figure 6a, by time"]["bars"]) == (67, 67)
    assert bars["Figure 6a, by cost"]["page"] == bars["Figure 6a, by time"]["page"] == 13


def test_figure7a_heights_are_the_alignment_signals(data, results):
    """The heights of Figure 7a against Figures 11 and 12, worked out again from the rows the build keeps."""
    p = results["figure8_plot"]
    seen = p["figure7a_heights"]
    weights = keyed.ALIGNMENT_WEIGHTS
    assert list(weights.values()) == [HALF, F(1, 4), F(1, 4)]
    assert seen["matched"] == [1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 14, 15, 17, 18, 19, 20]
    assert [(row["row"], row["model"]) for row in seen["unmatched"]] == [
        (8, "GPT-5.6 Sol (Max)"), (13, "GPT-5.6 Terra (Max)"), (16, "GPT-5.6 Luna (Max)")]
    assert [data["figure12"][row["row"] - 1]["model"] for row in seen["unmatched"]] == \
        [row["model"] for row in seen["unmatched"]]
    in_figure8 = {row["model"]: row["centre"] for row in p["rows"]}
    differences = []
    for row in seen["rows"]:
        printed = data["figure12"][row["row"] - 1]
        assert row["model"] == printed["model"]
        assert list(row["heights"]) == list(weights)
        labels = [printed["cells"][name][0] for name in weights]
        signed = [row["heights"][name] - label for name, label in zip(weights, labels, strict=True)]
        assert signed == row["height_minus_label"]
        # Each height rounds to its label, and the three heights weighted as the paper states give the dot of Figure 11.
        assert all(round(row["heights"][name]) == label for name, label in zip(weights, labels, strict=True))
        weighted = sum(w * row["heights"][name] for name, w in weights.items())
        assert data["figure11"][row["row"] - 1]["model"] == row["model"]
        assert round(weighted) == data["figure11"][row["row"] - 1]["cells"]["Index"][0]
        # The weighted heights lie a little above the dot in every one of these rows.
        assert 0 < row["weighted_heights_minus_dot"] < F("0.000005")
        assert row["in_figure8"] == (row["model"] in in_figure8)
        if row["in_figure8"]:
            assert abs(row["index"] - round(in_figure8[row["model"]], 2)) < F("0.000002")
        differences += signed
    assert seen["values"] == len(differences) == 51 and seen["in_figure8"] == 12
    assert F("0.000004") < seen["max_weighted_error"] < F("0.0000041")
    spread = seen["height_minus_label"]
    assert (spread["min"], spread["max"]) == (min(differences), max(differences))
    assert F("-0.49333") < spread["min"] < F("-0.49332") and F("0.45966") < spread["max"] < F("0.45967")
    assert (spread["above"], spread["below"]) == (23, 28) == (sum(v > 0 for v in differences),
                                                               sum(v < 0 for v in differences))
    assert seen["rows_allowed"] == {"nearest": 17, "down": 2, "up": 3}
    assert seen["rows_allowed"]["down"] == sum(all(v >= 0 for v in row["height_minus_label"]) for row in seen["rows"])
    assert seen["rows_allowed"]["up"] == sum(all(v <= 0 for v in row["height_minus_label"]) for row in seen["rows"])


def test_figure7a_heights_find_one_model_or_none(data, results):
    """The tolerance of the search decides nothing: the next model is far away, and so is the nearest to a row without one."""
    source.check_pdf()
    with pymupdf.open(source.PDF) as pdf:
        stream = pdf.xref_stream(1210).decode("latin1")
        dots11 = figure8._plot(pdf.xref_stream(1248).decode("latin1"), tuple(range(1200, 1451, 50)), data["figure11"])[0]
    p = results["figure8_plot"]
    points = figure8._scatter(stream, [row["centre"] for row in p["rows"]])[4]
    assert len(points) == p["figure7a_positions"] == 73
    weights = list(keyed.ALIGNMENT_WEIGHTS.values())
    seen = p["figure7a_heights"]
    next_nearest = {row["row"]: row["next_nearest"] for row in seen["rows"]}
    nearest = {row["row"]: row["nearest"] for row in seen["unmatched"]}
    assert set(next_nearest) == set(seen["matched"]) and not set(next_nearest) & set(nearest)
    assert len(next_nearest) + len(nearest) == 20
    for number, dot in enumerate(dots11, start=1):
        distances = sorted(abs(sum(w * h for w, h in zip(weights, heights, strict=True)) - dot) for _, heights in points)
        if number in next_nearest:
            assert distances[0] < F("0.000005") and distances[1] == next_nearest[number] > F(3, 10), number
        else:
            assert distances[0] == nearest[number] > 2, number
    assert seen["next_nearest"] == min(next_nearest.values()) and seen["nearest_unmatched"] == min(nearest.values())
    assert F("0.3366") < seen["next_nearest"] < F("0.3367") and F("2.6221") < seen["nearest_unmatched"] < F("2.6222")
    # The difference kept for each row found is the weighted heights minus the dot of Figure 11, with its sign.
    by_index = dict(points)
    for row in seen["rows"]:
        heights = by_index[row["index"]]
        assert list(row["heights"].values()) == heights
        weighted = sum(w * h for w, h in zip(weights, heights, strict=True))
        assert row["weighted_heights_minus_dot"] == weighted - dots11[row["row"] - 1], row["row"]


def test_the_difference_of_a_match_is_the_weighted_heights_minus_the_dot():
    """Two made-up rows and two drawn models: one a little above its dot, one a little below."""
    weights = list(keyed.ALIGNMENT_WEIGHTS.values())
    names = list(keyed.ALIGNMENT_WEIGHTS)
    table = [{"model": name, "cells": {signal: (1000, 5) for signal in names}} for name in ("first", "second")]
    points = [(F(1300), [F(1000), F(1002), F(1002)]), (F(1250), [F(900), F(904), F(904)])]
    assert [sum(w * h for w, h in zip(weights, heights)) for _, heights in points] == [1001, 902]
    dots = [1001 - F(1, 50000), 902 + F(1, 50000)]
    rows, without = figure8._drawn_signals(points, dots, table, {})
    assert without == [] and [row["row"] for row in rows] == [1, 2]
    assert [row["weighted_heights_minus_dot"] for row in rows] == [F(1, 50000), F(-1, 50000)]
    assert [row["next_nearest"] for row in rows] == [99 - F(1, 50000), 99 - F(1, 50000)]


def test_figure8_ranges_under_each_rounding(results):
    """Rounded down, the mean of the scores lies up to a point above that of the labels; rounded up, below."""
    p = results["figure8_plot"]
    rows = p["rows"]
    gaps = [row["centre"] - row["mean"] for row in rows]
    lo, hi = p["shift"]
    down, up = p["other_rounding"]["down"], p["other_rounding"]["up"]
    assert down["shift"] == (lo - HALF, hi - HALF) == (max(gaps) - 1, min(gaps))
    assert up["shift"] == (lo + HALF, hi + HALF) == (max(gaps), min(gaps) + 1)
    assert down["ratio"] == (max(r["centre"] / (r["mean"] + 1) for r in rows), min(r["centre"] / r["mean"] for r in rows))
    assert up["ratio"] == (max(r["centre"] / r["mean"] for r in rows), min(r["centre"] / (r["mean"] - 1) for r in rows))
    for way in (down, up):
        assert way["shift"][0] < way["shift"][1] and way["ratio"][0] < way["ratio"][1]
    # The dot less an addition, or divided by a multiplier, has to lie where the mean of the scores can:
    # from the mean of the labels up to one above it, the upper end excluded, when the signals were rounded down.
    low, high = down["shift"]
    assert all(0 <= gap - high < 1 for gap in gaps) and max(gap - low for gap in gaps) == 1
    low, high = down["ratio"]
    assert all(0 <= r["centre"] / high - r["mean"] < 1 for r in rows)
    assert max(r["centre"] / low - r["mean"] for r in rows) == 1
    # Rounded up it is the lower end that is excluded.
    low, high = up["shift"]
    assert all(-1 < gap - low <= 0 for gap in gaps) and min(gap - high for gap in gaps) == -1
    low, high = up["ratio"]
    assert all(-1 < r["centre"] / low - r["mean"] <= 0 for r in rows)
    assert min(r["centre"] / high - r["mean"] for r in rows) == -1
    # The ends as decimals, the excluded ones among them.
    for found, wanted in ((down["shift"], ("1.783441170", "2.240476647")), (down["ratio"], ("1.001477526", "1.001728273")),
                          (up["shift"], ("2.783441170", "3.240476647")), (up["ratio"], ("1.002307907", "1.002420799"))):
        assert [f"{float(value):.9f}" for value in found] == list(wanted)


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
        # On the allowance itself a fit counts unless the tolerance has to be exceeded; no minimum lies there.
        assert fit["fits"] == (fit["minimax"] < p["total_allowance"])
        assert fit["excess_over_rounding"] == fit["minimax"] - HALF
        if fit["fits"]:
            fitting.append((way, key))
    # With a tenth of a point per dot only nine free weights with signals rounded down fit.
    assert fitting == [("down", "nine")]
    # No worst error lies on the allowance itself, where one-sided rounding decides by the excluded end.
    assert all(_fit(p, way, key)["minimax"] != p["total_allowance"] for way, key, _, _ in FITS)


def test_figure8_thresholds_that_must_be_exceeded(results):
    """Rounded down or up, a row that decides the result lies at the end the scores cannot reach."""
    p = results["figure8_plot"]
    for way, key, _, _ in FITS:
        fit = _fit(p, way, key)
        excluded = figure8.OPEN_END[way]
        deciding = [term["row"] for term in fit["dual"]["terms"] if term["multiplier"] > 0 and term["sign"] == excluded]
        assert fit["tolerance_must_exceed_it"] == bool(deciding) == (way != "nearest"), (way, key)
    # The rows at the excluded end, by number.
    at_the_end = {(way, key): sorted(term["row"] for term in _fit(p, way, key)["dual"]["terms"]
                                     if term["multiplier"] > 0 and term["sign"] == figure8.OPEN_END[way])
                  for way, key, _, _ in FITS if way != "nearest"}
    assert 20 in at_the_end["down", "six"] and 20 in at_the_end["down", "nine"]
    assert 5 in at_the_end["up", "six"] and 2 in at_the_end["up", "nine"]


def test_the_count_of_rows_uses_the_printed_index():
    """A row counts when one exact index suits the weighted labels, the dot and the printed index together.

    In the paper's 20 rows the printed index never decides the count and no three ranges meet in a
    single point, so made-up rows are used: one signal with weight one, labelled 10 unless said otherwise.
    """
    def count(dot, printed, middle=F(0), signal="10"):
        return figure8._rows_with_index_label([[F(signal)]], [F(1)], [F(dot)], [printed], middle)

    assert figure8.PLOT_ALLOWANCE == F(1, 10)
    assert count("10.3", 10) == 1               # 10.2 to 10.4 suits all three
    assert count("10.8", 10) == 0               # the dot lies too far from the weighted label
    assert count("11.3", 11, signal="12") == 0  # so does this one, with the printed index in reach
    # The printed index decides. A weighted label of 9.95 allows a score up to 10.45 and the dot allows
    # 10.42 to 10.62. A printed 11 asks for 10.5 or more, a printed 10 for 10.5 or less.
    assert count("10.52", 11, signal="9.95") == 0 and count("10.52", 10, signal="9.95") == 1
    # A single common point counts where it can be reached. Rounded to nearest a half point rounds
    # either way: 10.5 suits the signal, a dot at 10.6 and a printed 10 or 11.
    assert count("10.6", 10) == 1 and count("10.6", 11) == 1 and count("10.45", 11) == 1
    # Rounded down the score lies from 10 up to 11, without 11. A dot at 9.9 and a printed 10 leave
    # the single point 10, which the score can be.
    assert count("9.9", 10, middle=HALF) == 1
    # A dot at 11.1 and a printed 11 leave the single point 11, which that score cannot be.
    assert count("11.1", 11, middle=HALF) == 0
    # Rounded up it is the mirror image: from 9, without 9, up to 10.
    assert count("10.1", 10, middle=-HALF) == 1 and count("8.9", 9, middle=-HALF) == 0
    # Signals rounded down move the range of the exact score up by half a point.
    assert count("10.9", 11, middle=HALF) == 1 and count("10.9", 11) == 0
    # Two rows are counted one by one.
    assert figure8._rows_with_index_label([[F(10)], [F(10)]], [F(1)], [F("10.3"), F("10.8")], [10, 10], F(0)) == 1


def test_a_label_is_out_of_reach_in_every_best_set_only_if_the_whole_range_is():
    """Rows whose printed index the weights returned cannot give, and whether that holds for every best set.

    The ranges over the best sets are made up here and handed in, to try each branch of the rule;
    one signal with weight one could not give them. Each made-up range holds the value of the
    weights returned, as a real one does. `test_the_range_of_a_row_over_the_best_sets` and
    `test_a_row_out_of_reach_at_both_ends_and_within_reach_between` work the ranges out.
    """
    def far(ranges, signals=("10", "20"), printed=(12, 20), middle=F(0)):
        assert all(F(low) <= F(signals[number - 1]) <= F(high) for number, (low, high) in ranges.items())
        return figure8._labels_out_of_reach([[F(s)] for s in signals], [F(1)], list(printed), middle,
                                            lambda number: tuple(map(F, ranges[number])))

    # A printed 12 asks for 11.5 or more, a label of 10 allows 10.5 at most. Over the best sets the
    # weighted labels run from 9.5 to 10.25: out of reach in all of them.
    assert far({1: ("9.5", "10.25")}) == [{"row": 1, "weighted_labels": 10, "lowest": F("9.5"),
                                          "highest": F("10.25"), "printed": 12, "in_every_best_set": True}]
    # They run up to 11: there the two ranges meet, so some best set gives the printed index.
    assert [row["in_every_best_set"] for row in far({1: ("10", "11")})] == [False]
    assert [row["in_every_best_set"] for row in far({1: ("9", "11.5")})] == [False]
    # Too low at one end and too high at the other: some best sets between the two are in reach.
    assert [row["in_every_best_set"] for row in far({1: ("10", "14")})] == [False]
    assert [row["in_every_best_set"] for row in far({1: ("13.5", "14")}, signals=("14", "20"))] == [True]
    # A row within reach of the weights returned is not listed, whatever the other best sets give.
    assert far({1: ("9", "10"), 2: ("0", "20")}, printed=(11, 20)) == []
    # Rounded down, a label of 10.5 allows scores from 10.5 up to 11.5, without 11.5; a printed 12
    # asks for 11.5 or more. The one common point is the excluded end.
    assert [row["row"] for row in far({1: ("10.5", "10.5")}, signals=("10.5",), printed=(12,), middle=HALF)] == [1]
    assert far({}, signals=("11",), printed=(12,)) == []          # to nearest, 11.5 can be reached


def test_a_row_out_of_reach_at_both_ends_and_within_reach_between():
    """Two rows. The first is nine tens with target 8: its error is +2 for all weights, so the minimum
    is 2 and every set of weights that keeps the second row within 2 of its target is a best one.
    The second is (10, 14, …, 14) with target 12: its weighted labels run from 10 to 14 over the best
    sets. A printed 12 is more than one point from 10 and from 14, on opposite sides, and some best
    sets between the two give it: with a share w for the first signal the weighted labels are
    14 - 4w, within one point of 12 for w from 1/4 to 3/4 and not outside that."""
    rows, targets = [[F(10)] * 9, [F(10), *[F(14)] * 8]], [F(8), F(12)]
    assert figure8._minimax(rows, targets, [])["minimax"] == 2
    assert figure8._over_best_sets(rows, targets, [], F(2), 2) == (10, 14)
    for returned, mean in (([F(1), *[F(0)] * 8], 10), ([F(0), F(1), *[F(0)] * 7], 14)):
        found = figure8._labels_out_of_reach(rows, returned, [10, 12], F(0),
                                             lambda number: figure8._over_best_sets(rows, targets, [], F(2), number))
        assert found == [{"row": 2, "weighted_labels": mean, "lowest": 10, "highest": 14, "printed": 12,
                          "in_every_best_set": False}]
    # The best set in the middle gives 12 and the row is not listed.
    assert figure8._labels_out_of_reach(rows, [F(1, 2), F(1, 2), *[F(0)] * 7], [10, 12], F(0), None) == []


def test_the_range_of_a_row_over_the_best_sets():
    """Two rows. The first is nine tens with target 9: its error is +1 for all weights, so the minimum is 1.
    The second is (10, 12, …, 12) with target 12.5. A best set keeps it within 1 of 12.5, and its weighted
    labels cannot exceed 12: over the best sets they run from 11.5 to 12."""
    rows, targets = [[F(10)] * 9, [F(10), *[F(12)] * 8]], [F(9), F(25, 2)]
    assert figure8._minimax(rows, targets, [])["minimax"] == 1
    assert figure8._over_best_sets(rows, targets, [], F(1), 1) == (10, 10)
    assert figure8._over_best_sets(rows, targets, [], F(1), 2) == (F(23, 2), 12)
    # With the first share fixed at one half the second row gives 11 for all weights, which is no
    # best set of the free problem, and with a larger allowed error it is one.
    assert figure8._over_best_sets(rows, targets, [F(1, 2)], F(3, 2), 2) == (11, 11)
    # A printed 13 is in reach of the best sets that give 12, a printed 14 of none.
    returned = [F(1, 4), F(3, 4), *[F(0)] * 7]                     # a best set that gives 11.5
    for printed, every in ((13, False), (14, True)):
        found = figure8._labels_out_of_reach(rows, returned, [10, printed], F(0),
                                             lambda number: figure8._over_best_sets(rows, targets, [], F(1), number))
        assert [(row["row"], row["lowest"], row["highest"], row["in_every_best_set"]) for row in found] == [
            (2, F(23, 2), 12, every)], printed


def test_figure8_best_weights_against_the_printed_index(data, results):
    """Which printed indexes the weights of the first table cannot give, in the set returned and in every best set."""
    p = results["figure8_plot"]
    printed = [row["cells"]["Index"][0] for row in data["figure8"]]
    out = {}
    for key in ("six", "nine"):
        fit = p[key]
        rows = []
        for number, (row, label) in enumerate(zip(data["figure10"], printed, strict=True), start=1):
            mean = sum(row["cells"][s][0] * w for s, w in fit["weights"].items())
            assert abs(mean - label) != 1, (key, number)            # no row where the two ranges meet in a point
            if abs(mean - label) > 1:
                rows.append((number, mean))
        assert [row["row"] for row in fit["label_out_of_reach"]] == [number for number, _ in rows], key
        assert all(row["printed"] == printed[row["row"] - 1] for row in fit["label_out_of_reach"])
        # What is kept as the weighted labels of such a row is that mean itself, as a fraction.
        assert [row["weighted_labels"] for row in fit["label_out_of_reach"]] == [mean for _, mean in rows], key
        # Over all best sets each of these rows keeps the weighted labels of the set returned, so it
        # is out of reach in every one of them.
        assert all(row["lowest"] == row["highest"] == row["weighted_labels"] and row["in_every_best_set"]
                   for row in fit["label_out_of_reach"]), key
        out[key] = [number for number, _ in rows]
    assert out == {"six": [19], "nine": [9, 12, 19]}
    # The other four fits are not asked this question.
    assert all("label_out_of_reach" not in p["other_rounding"][way][key] for way in ("down", "up") for key in ("six", "nine"))
    # A row with a positive multiplier in the proof of the lower bound has the worst error in every best
    # set: its weighted labels are the dot plus or minus the minimum. Row 12 has none and is fixed all the same.
    shown = {("six", 19): "1198.78", ("nine", 9): "1266.01", ("nine", 12): "1234.91", ("nine", 19): "1198.95"}
    for (key, number), text in shown.items():
        row = next(row for row in p[key]["label_out_of_reach"] if row["row"] == number)
        assert f"{float(row['weighted_labels']):.2f}" == text and abs(row["weighted_labels"] - row["printed"]) > 1
        terms = [term for term in p[key]["dual"]["terms"] if term["row"] == number and term["multiplier"] > 0]
        assert bool(terms) == ((key, number) != ("nine", 12))
        for term in terms:
            assert row["weighted_labels"] == p["rows"][number - 1]["centre"] + term["sign"] * p[key]["minimax"]


def test_figure8_weights_that_fit_the_dots_against_the_printed_index(data, results):
    """In how many rows one exact index lies within reach of the weighted labels, of the dot and of the printed index."""
    p = results["figure8_plot"]
    printed = [row["cells"]["Index"][0] for row in data["figure8"]]
    counts = {}
    for way, key, _, _ in FITS:
        fit = _fit(p, way, key)
        middle = {"nearest": 0, "down": HALF, "up": -HALF}[way]
        count = 0
        for row, dot, label in zip(data["figure10"], p["rows"], printed, strict=True):
            mean = sum(row["cells"][s][0] * w for s, w in fit["weights"].items()) + middle
            low = max(mean - HALF, dot["centre"] - p["plot_allowance"], label - HALF)
            high = min(mean + HALF, dot["centre"] + p["plot_allowance"], label + HALF)
            assert low != high, (way, key, label)        # in no row of the paper do the three meet in one point
            count += low < high
        assert fit["rows_with_index_label"] == count, (way, key)
        counts[way, key] = count
    assert counts == {("nearest", "six"): 11, ("nearest", "nine"): 10, ("down", "six"): 13, ("down", "nine"): 20,
                      ("up", "six"): 11, ("up", "nine"): 9}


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
