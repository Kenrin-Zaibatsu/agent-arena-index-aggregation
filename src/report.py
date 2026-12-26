"""Writes `results/RESULTS.md` and `results/stage_a.json` from the test results.

Edit this file, never the two outputs. Every number in the text is filled in
from the results, and `_require` stops the build when a sentence would no
longer be true of them.
"""
from __future__ import annotations

import json
from fractions import Fraction

import figure8
import keyed
import report_bc
import source


from wording import (ReportError, _above, _both_sides, _d, _down, _inward, _listed, _printable,  # noqa: F401
                     _require, _signed, _up, _with_sign)  # ReportError is used by build.py


def _rows(numbers: list[int]) -> str:
    return "none" if not numbers else ", ".join(str(n) for n in numbers)


def _interval(pair: dict) -> str:
    left = "[" if pair["low_closed"] else "("
    right = "]" if pair["high_closed"] else ")"
    return f"{left}{_num(pair['low'])}, {_num(pair['high'])}{right}"


def _num(x: Fraction) -> str:
    text = f"{float(x):g}"
    return text.replace("-", "−")


def _figure8(p: dict) -> list[str]:
    """Keep the extra precision of the drawing separate from the tests of integer labels."""
    six, nine = p["six"], p["nine"]
    lo, hi = p["shift"]
    rlo, rhi = p["ratio"]
    budget = p["total_allowance"]
    allowance = p["plot_allowance"]
    half = Fraction(1, 2)
    # Each safeguard joins its conditions with `and` and nothing else, so that the tests
    # can give every condition a failing input of its own and take it out alone.
    _require(p["n"] == 20 and not p["rank_mismatches"] and p["max_alignment_error"] < half
             and allowance == Fraction(1, 10) and budget == half + allowance
             and six["minimax"] > nine["minimax"] and nine["minimax"] > budget
             and not six["fits"] and not nine["fits"],
             "the Figure 8 sensitivity check rules out weights alone under the stated assumptions")
    _require(p["figure7a_rounded_matches"] == p["n"] and p["figure7a_grid_error"] < figure8.GRID_ERROR
             and p["max_figure7a_error"] <= figure8.GRID / 2 + figure8.GRID_ERROR,
             "Figure 7a carries the dots of Figure 8 rounded to two decimals")
    bars = p["panels_with_bars"]
    one, cost, time = bars["Figure 1a"], bars["Figure 6a, by cost"], bars["Figure 6a, by time"]
    _require(len(bars) == 3 and one["max_difference"] < figure8.DRAWN and cost["max_difference"] < figure8.DRAWN
             and time["max_difference"] < figure8.DRAWN and cost["bars"] == time["bars"]
             and cost["page"] == time["page"],
             "the highest bars of Figures 1a and 6a stand where Figure 8 has its dots")
    down, up = p["other_rounding"]["down"], p["other_rounding"]["up"]
    _require(not down["six"]["fits"] and down["nine"]["fits"] and not up["six"]["fits"] and not up["nine"]["fits"],
             "of the other ways of rounding only nine free weights with signals rounded down fit the dots")
    one_sided = [way[key] for way in (down, up) for key in ("six", "nine")]
    _require(down["six"]["tolerance_must_exceed_it"] and down["nine"]["tolerance_must_exceed_it"]
             and up["six"]["tolerance_must_exceed_it"] and up["nine"]["tolerance_must_exceed_it"]
             and not six["tolerance_must_exceed_it"] and not nine["tolerance_must_exceed_it"],
             "under rounding down or up each of the four thresholds has to be exceeded")
    _require(down["nine"]["rows_with_index_label"] == p["n"],
             "the nine weights that fit under rounding down leave room for every printed index")
    _require(six["minimax"] < 1,
             "the best six tool weights leave less than one point in every row")
    # The six ranges of the last paragraph, each with the decimals and the excluded end that
    # `ends` prints it with. A range can hold values and none with the decimals printed; its
    # two printed ends would then pass each other.
    _require(_printable(lo, hi, 4) and _printable(rlo, rhi, 6)
             and _printable(*down["shift"], 4, "low") and _printable(*down["ratio"], 6, "low")
             and _printable(*up["shift"], 4, "high") and _printable(*up["ratio"], 6, "high"),
             "each range of an addition or of a multiplier holds a number with the decimals that are printed")
    # Rows whose printed index no best set of these weights gives (see `figure8._labels_out_of_reach`).
    far_six = [row for row in six["label_out_of_reach"] if row["in_every_best_set"]]
    far_nine = [row for row in nine["label_out_of_reach"] if row["in_every_best_set"]]
    _require(len(far_six) > 0 and len(far_nine) > 0,
             "no best set of weights under rounding to nearest gives every printed index")
    f11 = p["figure11"]
    control = f11["dot_minus_weighted_labels"]
    _require(_both_sides(p["dot_minus_label"]) and _both_sides(p["half_width_minus_label"])
             and _both_sides(f11["dot_minus_label"]) and _both_sides(f11["half_width_minus_label"]),
             "the drawn dots and half-widths lie on both sides of their labels and within half a point")
    # More than the allowance on both sides of zero, so the control lies on both sides as well.
    _require(-half < control["min"] and control["min"] < -allowance and control["max"] > allowance
             and control["max"] < half,
             "the control lies within half a point and excludes signals all rounded down and all rounded up")
    seen = p["figure7a_heights"]
    found, heights = len(seen["matched"]), seen["height_minus_label"]
    _require(found < p["n"] and found + len(seen["unmatched"]) == p["n"] and seen["values"] == 3 * found
             and 0 < seen["in_figure8"] and seen["in_figure8"] <= found
             and seen["max_weighted_error"] < figure8.DRAWN / 10,
             "the weighted heights of Figure 7a give the dots of Figure 11 for most of its rows")
    _require(_both_sides(heights) and seen["rows_allowed"]["down"] < found and seen["rows_allowed"]["up"] < found,
             "the heights of Figure 7a lie on both sides of the labels of Figure 12 and within half a point")
    cases = [fit for way in (p, down, up) for fit in (way["six"], way["nine"])]
    failing = sum(not fit["fits"] for fit in cases)
    grid = _d(figure8.GRID_ERROR, 5)

    def spread(s):
        return f"about {_signed(s['min'], 4)} to {_signed(s['max'], 4)}"

    def sides(s):
        return f"{s['above']} rows above zero and {s['below']} below"

    def enough(fit):
        """A tolerance per dot that is enough: the threshold rounded up, and the next number
        with six decimals where the threshold itself is not enough. None of the six is below
        zero: the safeguards above ask each minimum to exceed the allowance or to have to be exceeded,
        which `figure8._minimax` says only of a minimum of half a point or more."""
        return (_above if fit["tolerance_must_exceed_it"] else _up)(fit["excess_over_rounding"], 6)

    def ends(way, excluded=None):
        """The two ranges of one way of rounding, each end rounded inward. Rounded down the
        lower end of each range does not fit, rounded up the upper end (`figure8._ranges`):
        that end is printed as the next number inside, also when it has no further digits.
        A safeguard above asks that the two printed ends of each range lie in it."""
        shift, ratio = _inward(*way["shift"], 4, excluded), _inward(*way["ratio"], 6, excluded)
        return (f"between about {shift[0]} and {shift[1]}", f"between about {ratio[0]} and {ratio[1]}")

    def far(rows):
        """The rows out of reach, each with its weighted labels over all best sets and its printed index."""
        def labels(row):
            low, high = _d(row["lowest"]), _d(row["highest"])
            return f"about {low}" if low == high else f"between about {low} and {high}"
        return _listed([f"row {row['row']} (weighted labels {labels(row)}, printed index {row['printed']})"
                        for row in rows])

    missing = seen["unmatched"]
    absent = _listed([str(row["row"]) for row in missing])
    absent_names = ", ".join(row["model"] for row in missing)
    return [
        "### 4.1. What the dots in Figure 8 add (post hoc)",
        "",
        "The whole-number labels alone permit all three explanations. Figure 8 (p. 28) draws "
        "the same index values with finer spacing. For this sensitivity test the dots replace "
        "the whole-number index labels as targets. We keep the nine signal labels from "
        "Figure 10 (p. 30).",
        "",
        f"`src/figure8.py` reads the vector coordinates from the pinned PDF. It converts horizontal "
        f"distances into points using the 1200, 1300 and 1400 ticks. Across the {p['n']} rows, "
        f"centres and half-widths round to the printed labels. The largest distance between a dot "
        f"and the midpoint of its bar is about {_d(p['max_midpoint_error'], 8)} point.",
        "",
        f"Three other drawings of the PDF carry the same index. Figure 7a (p. 15) has the index on "
        f"its horizontal axis and draws {p['figure7a_positions']} models in each of its three panels. "
        f"Every horizontal position there lies within {grid} point of a number with two decimals. The "
        f"highest {p['n']} positions lie within the same {grid} point of the centres of Figure 8 "
        f"rounded to two decimals, in all {p['figure7a_rounded_matches']} rows. The largest difference "
        f"from the centres themselves, about {_d(p['max_figure7a_error'], 4)} point, is therefore what "
        f"rounding to two decimals leaves. Figure 1a (p. {one['page']}) and the two panels of Figure 6a "
        f"(p. {cost['page']}) that draw all models have the index on the vertical axis and draw each "
        f"model as a dot on a vertical interval bar: {one['bars']} bars in Figure 1a and {cost['bars']} "
        f"in each panel of Figure 6a. Taking the middle of each bar, the {p['n']} highest lie within "
        f"{_up(one['max_difference'], 6)} point of the centres of Figure 8 in Figure 1a and within "
        f"{_up(max(cost['max_difference'], time['max_difference']), 6)} point in each panel of Figure 6a. "
        f"All of these comparisons "
        f"go by order of size and use no names. So four drawings agree on the {p['n']} values, and "
        f"Figures 1a, 6a and 8 carry more digits than Figure 7a. Other drawings of the index were not "
        f"read for this, among them the two panels of Figure 6a for open-weights models and the index "
        f"of the best models over time in Figures 1e, 1f, 6b and 6c. These checks "
        f"measure consistency within one PDF. They cannot tell how accurately the drawings represent "
        f"the underlying scores.",
        "",
        "Use one set of nonnegative weights summing to one for every row, with no added number "
        "or multiplier. For each set, take the largest absolute difference between a weighted "
        "mean of the nine printed signals and the corresponding dot. Minimise that difference. "
        "If each signal was rounded to the nearest integer, the weighted mean can move by at "
        f"most 0.50 point. Allowing a further **{_d(allowance)} point per dot** gives a "
        f"total allowance of **{_d(budget)} point**. The tolerance on the drawing is an assumption.",
        "",
        "| Weights allowed to vary | Smallest worst error | Dot tolerance that is enough, after signal rounding |",
        "|---|---:|---:|",
        f"| Six tools sharing 1/7, each main signal fixed at 2/7 | {_d(six['minimax'], 6)} "
        f"| {enough(six)} |",
        f"| All nine | {_d(nine['minimax'], 6)} | {enough(nine)} |",
        "",
        f"Even the best set of nine weights leaves about {_d(nine['minimax'] - budget, 6)} point "
        f"beyond the allowance. **Under these assumptions reweighting alone cannot fit all rows.** "
        f"The middle column is rounded to six decimals. The last column gives a tolerance on the dots "
        f"alone that is enough, rounded up to six decimals; a half point is taken to round either way. "
        f"The weights behind these two tolerances do not give every printed index. A best set of "
        f"weights is one that reaches the smallest worst error; there may be more than one. In some rows "
        f"every best set leaves the weighted labels more than one point from the printed index, and "
        f"rounding to the nearest whole number accounts for at most half a point in the weighted mean and "
        f"half a point in the index. With six tool weights this holds for {far(far_six)}. With all nine "
        f"it holds for {far(far_nine)}. To fit the printed "
        f"indexes too, the weights would have to be chosen again, and that added requirement cannot "
        f"reduce the tolerance that is needed. For each minimum the build verifies a feasible set of "
        f"weights and an equal lower bound in exact arithmetic. `stage_a.figure8_plot` in "
        f"`results/stage_a.json` gives the rows, the weights and, for each lower bound, the "
        f"combination of rows that proves it.",
        "",
        "**How the signals were rounded.** The paper does not say how the printed scores were "
        "rounded, and the table above takes each signal as rounded to the nearest whole number. "
        "Rounded down, each exact score would lie between its label and one point above it, so "
        "the weighted mean of the exact scores would lie between the weighted mean of the labels "
        "and one point above that. Rounded up, each would lie between one point below its label "
        "and the label, and the weighted mean between one point below that of the labels and "
        "that mean itself. In both cases the comparison allows 0.50 point around the middle of "
        "the range. Repeating the two worst-error calculations under each reading, with all nine "
        "signals rounded the same way, gives these tolerances:",
        "",
        "| Signals rounded | Six tool weights: dot tolerance that is enough | All nine: dot tolerance that is enough |",
        "|---|---:|---:|",
        *(f"| {name} | {enough(way['six'])} | {enough(way['nine'])} |"
          for name, way in (("To nearest", p), ("Down", down), ("Up", up))),
        "",
        f"The entries are rounded up to six decimals. Under rounding down or up the tolerance has to "
        f"be larger than the exact threshold: a score rounded down never reaches its label plus one, "
        f"a score rounded up never reaches its label minus one, and in each of these "
        f"{len(one_sided)} calculations every best set of weights has a row at that end. The entries "
        f"are larger than those thresholds.",
        "",
        f"With {_d(allowance)} point per dot, changing weights alone fails in {failing} "
        f"of these {len(cases)} cases. It fits in the other: nine free weights with the signals "
        f"rounded down, where {enough(down['nine'])} point per dot is enough. In that case, with "
        f"{_d(allowance)} point per dot, the same nine weights also leave room in all "
        f"{down['nine']['rows_with_index_label']} rows for an exact index within half a point of "
        f"the printed index. So the result for nine free weights depends on how the signals were "
        f"rounded. The six tool weights fail in each of the three cases. In these cases all nine "
        f"signals are rounded the same way. If the way differed from row to row, six tool weights "
        f"could fit the dots: with the best six under rounding to nearest, the weighted labels lie "
        f"less than one point from the dot in every row (at most {_up(six['minimax'], 6)}), so "
        f"rounding down in some rows and up in the others would do.",
        "",
        f"**What the drawings show about rounding.** In Figure 8 the dot minus its index label runs "
        f"from {spread(p['dot_minus_label'])} point, with {sides(p['dot_minus_label'])}. Rounding "
        f"down would put every dot at or above its label, and rounding up at or below. So each index "
        f"label is the whole number nearest to its dot. The same holds for the half-widths of "
        f"Figure 8 ({spread(p['half_width_minus_label'])}) and for the dots "
        f"({spread(f11['dot_minus_label'])}) and half-widths "
        f"({spread(f11['half_width_minus_label'])}) of Figure 11, which draws the Alignment Index in "
        f"the same way.",
        "",
        f"Figure 7a also draws three signals more finely than they are printed: its three panels "
        f"have the three alignment signals of Figure 12 on their vertical axes. The drawn models "
        f"carry no names. For each row of Figure 11 the build looks among the "
        f"{p['figure7a_positions']} drawn models for one whose "
        f"three heights, weighted 0.5, 0.25 and 0.25 as the paper states, give the row's dot to "
        f"within {_d(figure8.DRAWN, 4)} point. The signal labels are not used in this search. It "
        f"finds exactly one model in {found} of the {p['n']} rows, each within "
        f"{_up(seen['max_weighted_error'], 6)} point, and in each of these rows the next nearest "
        f"drawn model is at least {_down(seen['next_nearest'], 2)} point away. It finds none for rows "
        f"{absent} ({absent_names}), where the nearest is at least "
        f"{_down(seen['nearest_unmatched'], 1)} points away. The search asks for the stated weights "
        f"with nothing added, so a match alone does not test them. Two things that the search does "
        f"not use bear the matches out: in all {found} rows each of the three heights lies within "
        f"half a point of the row's label in Figure 12, and for the {seen['in_figure8']} models that "
        f"are also in Figure 8 the horizontal position in Figure 7a agrees with the Figure 8 dot rounded "
        f"to two decimals, to within {grid} point.",
        "",
        f"In these {found} rows the "
        f"{seen['values']} heights minus their labels in Figure 12 run from {spread(heights)} point, "
        f"{heights['above']} above zero and {heights['below']} below. All three heights of a row lie "
        f"at or above their labels in {seen['rows_allowed']['down']} rows and at or below them in "
        f"{seen['rows_allowed']['up']}. So each of these {seen['values']} labels is the whole number "
        f"nearest to the drawn value. No single choice of rounding down or rounding up gives all "
        f"{seen['values']} labels. This is seen for the three alignment signals in {found} rows. For the nine signals of "
        f"Figure 10 this audit found no finer drawing in the PDF; Figure 6d (p. 13) draws them for "
        f"seven models, on a scale of ranks. So the drawings do not show how the nine signal labels "
        f"of Figure 10 relate to their scores.",
        "",
        f"With the labels of Figure 12 in place of the drawn signals, "
        f"the dots of Figure 11 minus the weighted labels run from {spread(control)} point over all "
        f"{p['n']} rows, with {sides(control)}; the largest in size is "
        f"{_d(p['max_alignment_error'], 6)} point. Labels that are nearest whole numbers allow that "
        f"with nothing added. Even with {_d(allowance)} point allowed per dot, the stated weighted "
        f"average alone could not give these differences if all three signals had been rounded down, "
        f"or all three up.",
        "",
        f"With the stated weights, the dots treated as exact and the nine signals taken as rounded "
        f"to the nearest whole number, an addition {ends(p)[0]} points fits every row. A multiplier, "
        f"considered separately, fits {ends(p)[1]}. Had all nine signals been rounded down, the "
        f"addition would lie {ends(down, 'low')[0]} and the multiplier {ends(down, 'low')[1]}. Had they been "
        f"rounded up, the addition would lie {ends(up, 'high')[0]} and the multiplier {ends(up, 'high')[1]}. All "
        f"twelve ends are rounded inward, so every "
        f"value in a printed range fits; `results/stage_a.json` holds them as fractions. So an "
        f"addition and a multiplier each remain possible under each of the three ways of rounding, "
        f"and with the extra {_d(allowance)} allowance as well.",
        "",
    ]


def markdown(data: dict, a: dict, statements: list[dict], b: dict, c: dict) -> str:
    g = a["gaps"]
    a1, a2, a3, a4, a7, a8 = a["a1"], a["a2"], a["a3"], a["a4"], a["a7"], a["a8"]
    n = len(g)
    out: list[str] = []
    w = out.append
    # The range of the constant is printed with two decimals: in the summary below, in §4 and
    # in §12, and in §10, which `report_bc.py` writes. An end between two hundredths would be
    # printed as a number that can lie outside the range.
    _require((a3["low"] * 100).denominator == 1 and (a3["high"] * 100).denominator == 1,
             "the ends of the constant's range are whole hundredths, as they are printed")

    w("# Results")
    w("")
    w(f"**In short.** In all {n} rows of Figure 10 of the paper the printed Agent Arena Index "
      f"is higher than the weighted average of the nine signal scores printed beside it, by "
      f"{_d(a1['min'])} to {_d(a1['max'])} points. Rounding to the nearest whole number allows "
      f"a difference of at most 1. One number between {_d(a3['low'])} and {_d(a3['high'])} "
      f"added to every row passes the test on whole-number labels, and so would multiplying every row's "
      f"weighted average by one number near 1.002, or tool weights far from Table 4 (§4). "
      f"Reweighting alone fails a separate test if the Figure 8 dots are accurate to "
      f"{_d(a['figure8_plot']['plot_allowance'])} point and signals round to nearest (§4.1). The "
      f"program the authors released adds nothing to the index (§8). On {len(c['exact_dates'])} "
      f"of the {len(c['dates'])} published board dates read, none of them the day the paper "
      f"names, the index follows the stated weights of the three main signals and of the tool "
      f"group to within {report_bc.TINY}; the board of {c['inexact_dates'][0]} does not meet "
      f"that (§9). The nine signal scores behind a published index were not seen before "
      f"rounding, for any day. The index of Figure 10 was read more finely than its "
      f"whole-number label from four drawings in the PDF, Figures 1a, 6a, 7a and 8 (§4.1). "
      f"So the gap is described here and not explained (§10).")
    w("")
    w("Two things to know before reading on:")
    w("")
    w("- The model that planned and ran this audit, Claude Fable 5.2, is the model in "
      "row 1 of Figure 10. Sections 2 to 7 check the printed numbers and the drawing. Section 8 "
      "runs the authors' released program, and §9 fits formulas to the published files.")
    w("- The idea note of 2026-12-18 already recorded the printed gap. The study author "
      "first saw the main label results, the released code and the structure of the board "
      "of 2026-12-17 in a planning check on 2026-12-22. The author read the code then and "
      "ran it after fixing the tests on 2026-12-24. The checks repeat that earlier look. "
      "Section 11 identifies additions after the tests were fixed, including §4.1.")
    w("")
    w("The audit has three stages: Stage A on the printed figures (§2 to §7), Stage B on "
      "the authors' released program (§8) and Stage C on the published leaderboards (§9). "
      "§10 sets the three readings of the gap side by side. The reader page `index.html` "
      "shows the 20 rows of Figure 10 with a slider for the constant of §4, and two "
      "tables of §9 by board date. On 2026-12-24 earlier versions of the three texts were "
      "read against the PDF and the stored files by GPT-6.3 Astra in Codex, a model of "
      "another family and the one that first raised the question; its findings were used "
      "to correct them. GPT-6.3 Astra is the model in row 2 of Figure 10.")
    w("On 2026-12-25 the same model, GPT-6.3 Astra in Codex, reviewed the corrected files and "
      "added the Figure 8 check (§4.1) and further checks of the boards of 18 and 22 November "
      "and 17 December (§9). Claude Fable 5.2 then reviewed those additions, recomputed them "
      "with separate code and corrected eight points; two of those corrections add to the "
      "analysis of the dots (§11). GPT-6.3 Astra in Codex read those corrections, recomputed "
      "the numbers then in §4.1 with code of its own that reads the drawings from the PDF, and "
      "returned 17 points, among them two further readings of the PDF: Figures 1a and 6a, and "
      "the heights of Figure 7a. Claude Fable 5.2 checked the 17 points, repeated the two readings with its "
      "own code and corrected all 17. GPT-6.3 Astra in Codex then read those corrections as well, "
      "in the session in which it had made its revision, recomputed the numbers then in §4.1 and returned "
      "16 further points. Claude Fable 5.2 checked them and corrected all 16. GPT-6.3 Astra in Codex "
      "read those corrections too, in a new session, recomputed the numbers then in §4.1 and returned "
      "20 more points. Claude Fable 5.2 checked them and corrected all 20. In another new session "
      "GPT-6.3 Astra in Codex read those corrections in turn: it found twelve of its 20 points resolved, "
      "five resolved in part and three resolved with a new fault at the same place, and returned 21 more "
      "points, among them that the two lower ends in “Both at once” (§4) had been printed just outside "
      "their ranges. Claude Fable 5.2 checked them and corrected all 21. On 2026-12-26 GPT-6.3 Astra in "
      "Codex read a part of those corrections with a narrow brief: the paragraph “Both at once” (§4), "
      "the two points it had graded necessary, and the account of who did what. It worked the two ranges "
      "of that paragraph out again from the PDF with code of its own, found both points resolved and "
      "returned three points on the wording of `CREDITS.md`. Claude Fable 5.2 checked them and corrected "
      "all three. The corrections of the other 19 points and of those three have been checked only "
      "within the writer's model family. So "
      "every part of this audit was written by one of the two models in rows 1 and 2 of "
      "Figure 10, and every check of it came from their two model families. `CREDITS.md` "
      "gives the history.")
    w("")
    w("## 1. What was tested")
    w("")
    w("Arena Team, “Agent Arena: Large-Scale Randomized Controlled Trials for AI "
      "Evaluation”, arXiv:2612.27331v1, 16 December 2026. The copy of the PDF that was "
      "read is pinned by size and hash (§13).")
    w("")
    w("§3.2 of the paper says the Agent Arena Index “is obtained as a weighted average "
      "of the per-signal index scores”. Appendix C (p. 27) gives weight 1 each to task "
      "completion, user satisfaction and steerability, and Table 4 splits 0.5 over six "
      "tool signals. Figure 10 (p. 30) prints the index and the nine signal scores for "
      "20 models. Stage A asks whether the printed index of each row can be the stated "
      "weighted average of the nine scores printed in the same row.")
    w("")
    w("Words used below:")
    w("")
    w("- *Signal score*: the paper's score for one part of an agent's performance. The "
      "scores of the figures and the published indexes are in index points. The raw scores "
      "of §9 are on another scale, on which one unit corresponds to 1000 index points.")
    w("- *Half-width*: the number a figure prints after ±. The printed interval runs from "
      "the score minus it to the score plus it.")
    w("- *Share*: a weight divided by the sum of all weights.")
    w("- *Level*, *offset*: a number added to the score of every model alike.")
    w("- *Scale factor*: one number that every row's weighted mean is multiplied by.")
    w("- *Fit*, *coefficient*, *residual*: a formula with multipliers (coefficients) and an "
      "added constant, chosen so that the sum of squared errors over the models is "
      "smallest. A residual is what the formula leaves over for one model; the largest "
      "residual is the largest in size.")
    w("- *Anchor set*: the models whose mean score is kept the same from one computation "
      "to the next (§3.2 of the paper). *Sigma*: the standard deviation of a signal, fixed "
      "at its first computation. *Coverage*: the part of the total weight for which a "
      "model has a score.")
    w("- *Pearson*, *Spearman*: the correlation of two lists of scores, and of their ranks.")
    w("- *Keyed*: read from the PDF into a table.")
    w("")

    w("## 2. The figures as read from the PDF")
    w("")
    cells = sum(len(row["cells"]) for fig in keyed.FIGURES for row in data[fig])
    w(f"The labels in Figures 8 to 12 are text in the PDF. They were read by "
      f"two programs written separately: one places every “value ± half-width” by its "
      f"position on the page (PyMuPDF), the other follows the reading order of the file "
      f"(pypdf). Both read the same text layer of the same PDF, and both were written by "
      f"the same agent. The two agree in all {cells} cells, in every model name, lab and "
      f"rank range, and in Table 4. Every row of the five figures and Table 4 were also "
      f"compared by eye with a rendering of the page, by the same agent; no difference "
      f"was found. `ledger/cells.tsv` holds every cell with its page and row.")
    w("")
    w("- Each of Figures 8 to 12 has 20 rows. Every score and every ± is a whole number.")
    w("- The index column of Figure 10 equals Figure 8 in all 20 rows, model by model, "
      "and the index column of Figure 12 equals Figure 11.")
    w("- Columns are matched by name. Read efficiency is the first column of Table 4 "
      "and the last column of Figure 10.")
    w("")
    w("| Tool signal (Table 4) | Column of Figure 10 | Weight |")
    w("|---|---|---:|")
    for name, value in keyed.TABLE4:
        w(f"| {name} | {keyed.TABLE4_TO_FIGURE10[name]} | {value} |")
    w("")
    w("The six weights add to 0.500. With the three weights of 1, all nine add to 3.5.")
    w("")

    w("## 3. Printed index against the weighted mean of the printed signals")
    w("")
    w("“Weighted mean” is (task completion + user satisfaction + steerability + the six "
      "tool scores times their weights) divided by 3.5, computed from the whole numbers "
      "printed in the row. “Gap” is the printed index minus that mean.")
    w("")
    w("| Row | Model | Printed index | Weighted mean | Gap |")
    w("|---:|---|---:|---:|---:|")
    for r in g:
        w(f"| {r['row']} | {r['model']} | {r['P']} | {_d(r['M'])} | {_signed(r['g'])} |")
    w("")
    _require(not a1["fits"] and a1["min"] > 1, "no row fits within rounding")
    w(f"**No row fits.** If every printed number is the nearest whole number, the gap "
      f"can be at most 1 in size (0.5 from the nine signals together, 0.5 from the "
      f"index). All {n} gaps are positive, from {_signed(a1['min'])} to "
      f"{_signed(a1['max'])}, with mean {_signed(a1['mean'])}. The count of rows within "
      f"1 is {len(a1['fits'])} of {n}.")
    w("")
    w("A search of the text of all 32 pages of the paper for “round”, “nearest”, "
      "“integer”, “truncat”, “decimal” and “whole number” found no statement of how the "
      "printed numbers were rounded. So the same test was made for rounding down and "
      "rounding up to a neighbouring whole number:")
    w("")
    w("| Signals written | Index written | Gap must lie in | Rows that fit |")
    w("|---|---|---|---:|")
    for pair in a2["pairs"]:
        w(f"| {pair['signals']} | {pair['index']} | {_interval(pair)} | {len(pair['fits'])} |")
    w("")
    _require(all(not pair["fits"] for pair in a2["pairs"]), "no row fits under any pair")
    exact_two = [r["row"] for r in g if r["g"] == 2]
    sentence = (f"No row fits under any of the nine pairs. With the printed weights and no "
                f"scale factor, whichever of the three ways each number was rounded, and even "
                f"if each number followed its own, the gap would be smaller than 2 in size; "
                f"{len(a2['below_two'])} of {n} gaps are.")
    if exact_two:
        sentence += (f" Row {_rows(exact_two)} has a gap of exactly 2, the value that "
                     f"“signals down, index up” approaches and does not reach.")
    w(sentence)
    w("")

    w("## 4. What would make the whole-number labels fit")
    w("")
    _require(not a3["empty"], "one constant fits all rows")
    middle = Fraction(5, 2)
    margin = 1 - max(abs(r["g"] - middle) for r in g)
    _require(a3["low"] < middle < a3["high"] and margin > 0, "a constant of 2.50 needs no ties")
    w(f"**One added constant.** If the index is the weighted mean plus one constant, the "
      f"same for all rows, all {n} rows pass the test of §3 (gap within 1 of the constant, "
      f"the ends included) when the constant lies between {_d(a3['low'])} and "
      f"{_d(a3['high'])}. Row {a3['low_set_by']} sets the lower end and row "
      f"{a3['high_set_by']} the upper end. At the two ends themselves one row sits exactly "
      f"on the edge of the test. At {_d(a3['low'])}, row {a3['low_set_by']} passes only if "
      f"all nine of its exact scores were a half point above the printed ones and its exact "
      f"index a half point below, with half points rounded down for the scores and up for "
      f"the index. At {_d(a3['high'])}, row {a3['high_set_by']} passes only the other way "
      f"round. A constant strictly inside the range needs no such ties: at {_d(middle)} "
      f"every row is at least {_down(margin)} inside the test. This shows that one constant "
      f"is enough to pass the test on print. It does not show that the published scores "
      f"were made by adding one.")
    w("")
    # Printed with five decimals, each end rounded inward: the two printed ends must lie in the range.
    # The results also say by a flag of their own whether any ratio fits; it has to agree.
    _require(not a4["empty"] and _printable(a4["low"], a4["high"], 5),
             "one ratio with five decimals fits all rows")
    w(f"**One scale factor.** If the index is the weighted mean times one ratio, all "
      f"{n} rows fit for any ratio from {' to '.join(_inward(a4['low'], a4['high'], 5))}. "
      f"These ends are rounded inward; the exact ends are "
      f"{a4['low'].numerator}/{a4['low'].denominator} and "
      f"{a4['high'].numerator}/{a4['high'].denominator}. The 20 indexes run from "
      f"{min(r['P'] for r in g)} to {max(r['P'] for r in g)}. Over that range a ratio near "
      f"1.002 moves the gap by about half a point, which is less than rounding allows.")
    w("")
    a10 = a["a10"]
    _require(a10["feasible"] and a10["r"][0] <= 1 <= a10["r"][1]
             and a10["c"][0] <= 0 <= a10["c"][1], "ratio 1 and constant 0 are both possible")
    # The ratio is printed with four decimals and the constant with two, each end rounded
    # inward. A ratio of 1 and a constant of 0 lie in their ranges (the safeguard above), so
    # each range holds a number with the decimals printed, and both its printed ends lie in it.
    ratio_ends = _inward(*a10["r"], 4)
    constant_ends = [_with_sign(end) for end in _inward(*a10["c"], 2)]
    exact = [f"{x.numerator}/{x.denominator}".replace("-", "\u2212") for x in (*a10["r"], *a10["c"])]
    w(f"**Both at once.** With a ratio and a constant together, the ratio can lie anywhere "
      f"from {ratio_ends[0]} to {ratio_ends[1]}, each value with a "
      f"constant that suits it, and the constant anywhere from {constant_ends[0]} "
      f"to {constant_ends[1]}, each value with a ratio that suits it. These four ends are "
      f"rounded inward; the exact ends are {exact[0]} and {exact[1]} for the ratio, "
      f"{exact[2]} and {exact[3]} for the constant. The two "
      f"ranges are not free of each other. A ratio of exactly 1 (a pure shift) needs a "
      f"constant of {_d(a3['low'])} to {_d(a3['high'])}, and a constant of exactly 0 (a "
      f"pure stretch) needs a ratio near 1.002; a ratio of 1 together with a constant of 0 "
      f"fits no row. Print does not separate a shift from a stretch.")
    w("")
    w("**Rounded tool weights.** Table 4 gives three decimals. If each tool weight may "
      "differ from its printed value by up to half a unit of the third decimal, with "
      "the sum kept at 0.5 and no constant:")
    w("")
    w("| Each weight within | Largest change of a row's weighted mean | Rows that could fit | Solution |")
    w("|---:|---:|---:|---|")
    for item in a["a5"]:
        could = n - len(item["rows_that_cannot_fit"])
        w(f"| ±{float(item['delta']):g} | {_d(item['largest_reach'], 3)} | {could} | "
          f"{'none' if item['no_solution'] else 'not excluded by this test'} |")
    w("")
    _require(all(item["no_solution"] for item in a["a5"]), "rounded weights cannot close the gap")
    w("A gap of 2 or more needs the weighted mean to move by at least 1. Rounding of the "
      "printed weights moves it by about a tenth of that, and ten times that allowance "
      "still closes no row.")
    w("")
    a6 = a["a6"]
    _require(a6["feasible"], "free tool weights can fit")
    w("**Tool weights left free.** If the six tool weights may take any values that are "
      "not negative and add to 0.5, with the three main weights at 1 and no constant, "
      "the rows can all be made to fit. The table gives, for each weight, the smallest "
      "and the largest value it takes among all sets of weights that fit all 20 rows.")
    w("")
    w("The ends in this table and the next are rounded to four decimals, so a printed end "
      "can lie just outside the exact range. The ends of different weights need not occur "
      "together.")
    w("")
    w("| Tool signal | Table 4 | Smallest | Largest | Table 4 inside? |")
    w("|---|---:|---:|---:|---|")
    table4 = keyed.tool_weights()
    outside6 = []
    for name in keyed.TOOL_SIGNALS:
        low, high = a6["ranges"][name]
        inside = low <= table4[name] <= high
        if not inside:
            outside6.append(name)
        w(f"| {name} | {_d(table4[name], 3)} | {_d(low, 4)} | {_d(high, 4)} | "
          f"{'yes' if inside else 'no'} |")
    w("")
    _require(len(outside6) >= 1, "Table 4 lies outside the feasible tool weights")
    w(f"Table 4's value lies outside the range for {len(outside6)} of the six weights "
      f"({', '.join(outside6)}). So the labels alone do not exclude other tool weights, but "
      f"they would have to be far from Table 4: Execute at least "
      f"{_down(a6['ranges']['Execute'][0], 3)} where Table 4 has 0.060, and Web retrieval at "
      f"most {_up(a6['ranges']['Web retrieval'][1], 3)} where Table 4 has 0.075.")
    w("")
    a9 = a["a9"]
    _require(a9["feasible"], "nine free weights can fit")
    w("**All nine weights left free.** The same question when the share of each of "
      "the nine signals in the index may take any value that is not negative, the nine "
      "shares adding to 1:")
    w("")
    w("| Signal | Stated share | Smallest | Largest | Stated share inside? |")
    w("|---|---:|---:|---:|---|")
    stated = {name: weight / Fraction(7, 2) for name, weight in keyed.capability_weights().items()}
    outside9 = []
    for name in [*keyed.MAIN_SIGNALS, *keyed.TOOL_SIGNALS]:
        low, high = a9["ranges"][name]
        inside = low <= stated[name] <= high
        if not inside:
            outside9.append(name)
        w(f"| {name} | {_d(stated[name], 4)} | {_d(low, 4)} | {_d(high, 4)} | "
          f"{'yes' if inside else 'no'} |")
    w("")
    w(f"The three main signals stay near their stated share of 2/7 ≈ 0.2857. The stated "
      f"share lies outside the range for {len(outside9)} of the nine "
      f"({', '.join(outside9) if outside9 else 'none'}).")
    w("")

    out.extend(_figure8(a["figure8_plot"]))
    w("## 5. Two controls")
    w("")
    _require(len(a7["fits"]) == len(a7["rows"]), "the Alignment Index fits in every row")
    equal = sum(1 for r in a7["rows"] if r["g"] == 0)
    w(f"**The Alignment Index fits.** Appendix C gives it the weights 0.5 (unauthorized "
      f"action), 0.25 (false attribution) and 0.25 (deceptive completion). In Figure 12 "
      f"the printed index minus the weighted mean of the three printed signals lies "
      f"between {_signed(a7['min'])} and {_signed(a7['max'])}, and "
      f"{len(a7['fits'])} of {len(a7['rows'])} rows are within 1; in {equal} rows the "
      f"difference is zero. The same reading of the PDF and the same arithmetic pass the "
      f"test on the second index of the paper with no constant.")
    w("")
    w("| Row | Model | Printed index | Weighted mean | Difference |")
    w("|---:|---|---:|---:|---:|")
    for r in a7["rows"]:
        w(f"| {r['row']} | {r['model']} | {r['P']} | {_d(r['M'])} | {_signed(r['g'])} |")
    w("")
    w(f"This control does not show that the Alignment Index has no level of its own: a "
      f"constant between {_signed(a7['max'] - 1)} and {_signed(a7['min'] + 1)} would pass "
      f"the same test.")
    w("")
    _require(len(a8["inside_slack"]) == n, "the printed ± of the index lies between the two values")
    w(f"**The printed ± of the capability index against two reference values.** From the "
      f"printed ± of the nine signals and the stated weights, two values were worked out "
      f"for the ± of a weighted mean: the one that holds if the signals' errors are "
      f"independent of each other, and the one that holds if they move fully together. "
      f"The first is not a lower bound: errors that move against each other give less. "
      f"The second is an upper bound if every printed ± is the same multiple of a standard "
      f"error. The printed ± of the index lies between the "
      f"two in {len(a8['inside'])} of {n} rows as printed, and in "
      f"{len(a8['inside_slack'])} of {n} when each printed ± may be off by half a point. "
      f"It is {_d(a8['ratio_min'])} to {_d(a8['ratio_max'])} times the independent "
      f"value. For the Alignment Index the same comparison gives "
      f"{len(a['a8_alignment']['inside'])} of {len(a7['rows'])} as printed and "
      f"{len(a['a8_alignment']['inside_slack'])} of {len(a7['rows'])} with the "
      f"half-point allowance. This is a description. It does not test the intervals, and "
      f"it does not show how the printed ± of the index was computed.")
    w("")

    w("## 6. Order of the rows and the rank ranges")
    w("")
    order = a["a11"]
    _require(order["figure10"]["descending"] and order["figure12"]["descending"],
             "the rows are in descending order")
    w("The rows of Figures 8 and 10 are in descending order of the printed index, and "
      "those of Figures 11 and 12 in descending order of the Alignment Index.")
    w("")
    w("Page 28 gives a rule for the “Rank range” column: a model's best rank counts "
      "only the models whose interval lies entirely above its own, and its worst rank "
      "counts every other model whose interval does not lie entirely below. The rule "
      "was applied to the 20 printed intervals of each figure. If the rows of a figure "
      "are the 20 highest models of its ranking, a model that is not in the figure cannot "
      "change a best rank and can only raise a worst rank.")
    w("")
    for fig, label in (("figure8", "Figure 8"), ("figure11", "Figure 11")):
        r12 = a["a12"][fig]
        w(f"**{label}.** Best rank: {len(r12['best_equal'])} of {n} rows equal the print. "
          f"Worst rank: {len(r12['worst_equal'])} of {n} equal the print, "
          f"{len(r12['worst_printed_higher'])} are printed higher and "
          f"{len(r12['worst_printed_lower'])} lower than the 20 rows alone give.")
        w("")
        w("| Row | Model | Printed | From the 20 printed intervals | Close comparisons (best / worst) |")
        w("|---:|---|---|---|---|")
        for r in r12["rows"]:
            mark = "" if (r["best"], r["worst"]) == (r["printed_best"], r["printed_worst"]) else " *"
            w(f"| {r['row']} | {r['model']} | {r['printed']} | {r['best']}–{r['worst']}{mark} | "
              f"{r['best_open']} / {r['worst_open']} |")
        w("")
    w("An asterisk marks a row that differs from the print. The last column counts the "
      "comparisons of two interval ends that differ by 2 points or less. Each printed end "
      "can be off by up to 1, so only a comparison in this count can have been decided by "
      "rounding. The column counts close ends; some of them cannot change the comparison, "
      "and which can was not worked out pair by pair.")
    w("")
    f8 = a["a12"]["figure8"]
    differing8 = [r for r in f8["rows"]
                  if (r["best"], r["worst"]) != (r["printed_best"], r["printed_worst"])]
    _require(all((r["best"] != r["printed_best"] and r["best_open"] > 0)
                 or (r["worst"] != r["printed_worst"] and r["worst_open"] > 0)
                 for r in differing8), "the differing rows of Figure 8 have open comparisons")
    w(f"In Figure 8 the {len(differing8)} differing rows "
      f"({_rows([r['row'] for r in differing8])}) each differ by one place and each have "
      f"a close comparison on the side that differs, so rounding of the print may account "
      f"for them. Using the plotted interval ends from §4.1 instead gives the printed "
      f"best and worst ranks for all {a['figure8_plot']['n']} rows among the models shown. "
      f"Row 14's lower end ({_d(a['figure8_plot']['rows'][13]['low'], 3)}) lies above "
      f"row 18's upper end ({_d(a['figure8_plot']['rows'][17]['high'], 3)}).")
    w("")
    last = f8["rows"][-1]
    if last["outside_reaching"]:
        other = next(r for r in data["figure9"] if r["model"] == last["outside_reaching"][0])
        o_value, o_pm = other["cells"]["Index"]
        l_value, l_pm = data["figure8"][-1]["cells"]["Index"]
        _require(last["printed_worst"] == 20
                 and other["model"] not in last["outside_open"],
                 "row 20 of Figure 8 is printed with worst rank 20 and the overlap is not open")
        w(f"Whether the last row of Figure 8 follows the rule depends on which models "
          f"are counted. Row 20, {last['model']}, is printed as "
          f"{l_value} ± {l_pm}, an interval from {l_value - l_pm} to {l_value + l_pm}, "
          f"with rank range {last['printed']}. Figure 9 (p. 29, open-weights models on "
          f"the same index) prints {other['model']} as {o_value} ± {o_pm}, an interval "
          f"from {o_value - o_pm} to {o_value + o_pm}. That model is not among the 20 of "
          f"Figure 8, and its interval does not lie entirely below that of row 20: the "
          f"two overlap by {o_value + o_pm - (l_value - l_pm)} points. Counted among the "
          f"20 rows of Figure 8 alone, the worst rank of row 20 is 20, as printed. "
          f"Counting {other['model']} as well would raise it to at least 21. The rule on "
          f"p. 28 does not say whether the rank ranges of Figure 8 are counted among the "
          f"20 models shown or among all models.")
        near = [name for name in last["outside_open"] if name != other["model"]]
        if near:
            w("")
            w(f"A further model of Figure 9 ({', '.join(near)}) has an interval that ends "
              f"within 2 points of the lower end of row 20. That comparison is a close "
              f"one, and it is not counted above.")
        w("")
    f9 = a["a12"]["figure9"]
    w(f"Figure 9 gives ranks among open-weights models only. Applied to its own 20 "
      f"intervals, the rule gives the printed best rank in {len(f9['best_equal'])} of "
      f"{n} rows and the printed worst rank in {len(f9['worst_equal'])} of {n}; "
      f"{len(f9['worst_printed_higher'])} worst ranks are printed higher and "
      f"{len(f9['worst_printed_lower'])} lower.")
    w("")
    f11 = a["a12"]["figure11"]
    if f11["worst_printed_higher"]:
        w(f"In Figure 11 the printed worst rank is one higher than the 20 rows give in "
          f"rows {_rows(f11['worst_printed_higher'])}. That is what one model outside "
          f"the figure would cause. This says something about Figure 11 only; it does not "
          f"settle which models are counted in Figure 8.")
        w("")

    w("## 7. Statements in the running text about the four figures")
    w("")
    w("Listed after the tests were fixed. Ranks on a signal are ranks among the 20 rows "
      "of the figure.")
    w("")
    w("| Page | Figure | The text says | The figures as read give | Outcome |")
    w("|---:|---:|---|---|---|")
    for s in statements:
        w(f"| {s['page']} | {s['figure']} | {s['statement']} | {s['found']} | {s['outcome']} |")
    w("")
    counts = {key: sum(1 for s in statements if s["outcome"] == key)
              for key in ("agrees", "partly", "differs")}
    w(f"Of {len(statements)} statements chosen for this check, {counts['agrees']} are "
      f"consistent with the figures under the readings given in the table, "
      f"{counts['partly']} can be checked only in part and {counts['differs']} differ. "
      f"“Agrees” is a reading and not a statistical test: “overlapping” is taken row by "
      f"neighbouring row, and “on par” is a difference of 3 points. Not checked: the "
      f"gains of nine models between Low and Max effort (p. 29), because the figures do not "
      f"hold the rows; and two general statements on p. 29 about Google and OpenAI models, "
      f"which need a reading of their own and were not among the statements chosen.")
    w("")

    out.extend(report_bc.stage_b(b))
    out.extend(report_bc.stage_c_section(c, a))
    out.extend(report_bc.verdict(a, b, c, n))

    w("## 11. Departures from the pre-registration")
    w("")
    w("- **Plot precision.** The Figure 8 check (§4.1) and the comparison of drawn rank "
      "intervals (§6) were added on 2026-12-25 after the label results were known. The "
      "comparison of three ways of rounding the signals and the two-decimal reading of "
      "Figure 7a were added the same day, in a review of that check. The readings of "
      "Figures 1a and 6a and of the heights of Figure 7a were added later that day, after "
      "the model that had made the check read the corrections of that review. After its "
      "second read of the corrections, the rows whose printed index stays out of reach of "
      "the best weights were added to §4.1. The "
      "pre-registered tests use whole-number labels throughout.")
    missing = b["missing_signal"]["agent_leaderboard"]["index_without"]
    mean_missing = sum(missing.values()) / len(missing)
    w("- **Two qualifications to §3.3 of the frozen text.** The argument that the initial "
      "index mean is 1000 assumes common model coverage and fixed weights. In the example "
      f"of §8 with one signal missing, the model indexes average {_d(mean_missing, 5)}. "
      "Also, a change of weights can give a constant shift whenever the weighted change "
      "is constant across models. No pair of columns has to differ by a constant. For "
      "example, for three tool scores (1000+x, 1000+3x, 990+2x), changes of (+0.01, "
      "+0.01, −0.02) to their weights add 0.20 to the numerator for every x, before "
      "division by 3.5. The calculations in §4 already allow such combinations.")
    w("- **Figure 9 was keyed as well.** The pre-registration names Figures 8, 10, 11 "
      "and 12. Figure 9 was added for the rank ranges of §6, by the same two routes "
      "and the same reading by eye.")
    w("- **The rank-range comparison of §6 was added after the tests were fixed.** It "
      "applies a rule stated in the running text of p. 28. The pre-registration said "
      "that such statements would be listed once it was fixed, and marked as added.")
    w("- **The control on the printed ± was also run on the Alignment Index.** The "
      "pre-registration speaks of “the index”. It was read as the capability index, "
      "and the same comparison was added for the Alignment Index.")
    w("- **How the linear programs are solved.** The pre-registration asks for each "
      "reported end to be solved again exactly from its active constraints (the limits "
      "that are reached exactly at that end). A simplex in rational arithmetic was "
      "written, so the first solution is already exact. The ends of the weight ranges and "
      "of the ratio in “Both at once” (§4) are checked again against all constraints, "
      "exactly; the two ends of the constant in “Both at once” come from the same simplex "
      "without that second check. This is a choice of implementation.")
    for line in report_bc.departures():
        w(line)
    w("")

    w("## 12. What the three stages show and what they do not")
    w("")
    w(f"- The {n} printed values of the Agent Arena Index in Figure 10 are not the "
      f"weighted average of the nine signal scores printed beside them with the weights "
      f"of Appendix C and Table 4. They are higher by {_d(a1['min'])} to "
      f"{_d(a1['max'])} points. If every printed number is the nearest whole number to an "
      f"exact value, the difference can be at most 1; if numbers were rounded down or up "
      f"instead, it stays below 2.")
    w(f"- One constant between {_d(a3['low'])} and {_d(a3['high'])} added to every row "
      f"passes the test on print; at the two ends themselves only with half points rounded "
      f"in opposite ways (§4). So would a ratio near 1.002, or tool weights far from "
      f"Table 4. This conclusion applies to the whole-number labels. With the dots of "
      f"Figure 8 taken as accurate to {_d(a['figure8_plot']['plot_allowance'])} point, "
      f"changing weights alone fails if the nine signals were all rounded to the nearest whole "
      f"number or all rounded up. If all nine were rounded down, nine free weights can fit (§4.1). "
      f"Both a common addition and a multiplier still fit.")
    w(f"- By the same procedure all {len(a7['rows'])} rows of the Alignment Index pass the "
      f"test with no constant.")
    w("- A shift common to all rows changes no model's rank. The gap is smaller than the "
      "half-width of every printed interval of the index "
      f"(±{min(row['cells'][keyed.INDEX_10][1] for row in data['figure10'])} to "
      f"±{max(row['cells'][keyed.INDEX_10][1] for row in data['figure10'])}).")
    w("- This audit checked how printed and published numbers relate to each other. It "
      "did not assess whether the estimates, their intervals, the randomized design, the "
      "session labels or any causal claim of the paper are sound.")
    for line in report_bc.closing(a, b, c):
        w(line)
    w("")
    pin = b["sources"]["files"]["arena_rank/models/agent_index.py"]
    w("## 13. Pinned files")
    w("")
    w("The sizes and hashes of the two files named in §1 and §8, for anyone who repeats the "
      "work. The stored leaderboard files and the released sample of sessions are listed "
      "with theirs in `external/MANIFEST.tsv`.")
    w("")
    w(f"- The paper's PDF, `{source.PDF.relative_to(source.ROOT).as_posix()}`: "
      f"{source.PDF_BYTES:,} bytes, SHA-256 `{source.PDF_SHA256}`. The build stops if the "
      f"file differs.")
    w(f"- `arena_rank/models/agent_index.py` of the package at the commit named in §8: "
      f"{pin['bytes']:,} bytes, SHA-256 `{pin['sha256']}`. The run of the released program "
      f"stops if the file differs, and the build stops if the saved result of that run "
      f"names another hash.")
    w("")
    w("The paper is under CC BY 4.0 (<https://creativecommons.org/licenses/by/4.0/>). What "
      "this repository holds of the paper, of the team's two datasets and of the released "
      "program, and under which terms, is listed in [the third-party notices](../THIRD_PARTY_NOTICES.md).")
    w("")
    w("*This file is written by `src/build.py`. To change it, edit `src/report.py` or "
      "`src/report_bc.py`.*")
    w("")
    return "\n".join(out) + "\n"


def _plain(x):
    if isinstance(x, Fraction):
        return {"exact": f"{x.numerator}/{x.denominator}", "value": float(x)}
    if isinstance(x, dict):
        return {key: _plain(value) for key, value in x.items()}
    if isinstance(x, (list, tuple)):
        return [_plain(value) for value in x]
    return x


def _floats(x):
    if isinstance(x, Fraction):
        return float(x)
    if isinstance(x, dict):
        return {key: _floats(value) for key, value in x.items()}
    if isinstance(x, (list, tuple)):
        return [_floats(value) for value in x]
    return x


def stage_c_json(c: dict) -> str:
    """Stage C as numbers. The fits are exact fractions inside the build; here they are rounded to floats."""
    payload = {"source": {"external_manifest_sha256": source.EXTERNAL_MANIFEST_SHA256}, "stage_c": _floats(c)}
    return json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def json_text(data: dict, a: dict, statements: list[dict]) -> str:
    payload = {
        "source": {"pdf_sha256": source.PDF_SHA256, "preregistration_sha256": source.PREREG_SHA256},
        "weights": {name: value for name, value in keyed.TABLE4},
        "figures": {fig: data[fig] for fig in keyed.FIGURES},
        "stage_a": _plain(a),
        "statements": statements,
    }
    return json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
