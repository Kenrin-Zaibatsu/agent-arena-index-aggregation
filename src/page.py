"""Writes `index.html`, the reader page.

Edit this file and `page_template.html`, never `index.html`. The template
holds the style and the script; this file writes the text and the tables and
hands the script its numbers. Every number in the text is filled in from the
results, and `_require` stops the build when a sentence would no longer be
true of them.

The page works in whole numbers. A gap is held as 3500 x (printed index -
weighted average), which is a whole number because the nine weights are whole
thousandths that add to 3500, and the constant of the slider is held in
hundredths. The script therefore decides "fits" without a rounding error at
the two ends of the range.

An end of a range is rounded so that the sentence stays true: inward where a
range is said to fit, outward where a bound is called "at least" or "at most".
"""
from __future__ import annotations

import html
import json
from fractions import Fraction
from itertools import combinations
from pathlib import Path

import figure8
import keyed
import stage_c
from wording import (ReportError, _above, _below, _both_sides, _d, _down, _inward, _listed, _printable,
                     _require, _signed, _up)

TEMPLATE = Path(__file__).with_name("page_template.html")

# Links to the project's own files. Empty: beside the page. On a site that
# serves `.md` and `.json` as downloads, put the address of a file viewer here.
# It is the file view of the repository the page is published from.
LINK_BASE = "https://github.com/Kenrin-Zaibatsu/agent-arena-index-aggregation/blob/main/"

TITLE = "Is the printed Agent Arena Index the weighted average of the scores printed beside it?"
PAPER = "https://arxiv.org/abs/2612.27331v1"
CODE = "https://github.com/Arena-OSS/arena-rank"
DATASET = "https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset"
RELEASE = "https://huggingface.co/datasets/lmarena-ai/agent-arena-10k"

BOUND = 1                    # nearest whole numbers: a gap may differ from the constant by 1
SLIDER = (0, 500)            # the constant of the slider, in hundredths
MIDDLE = 250                 # a constant inside the range, in hundredths: the example that needs no ties
AXIS = (-1.5, 6.5)           # the chart's vertical axis; holds the band at both ends of the slider
THOUSAND = 1000
TINY = "0.000001"            # stage_c.EXACT, as the page writes it
COLUMNS = (*keyed.MAIN_SIGNALS, *keyed.TOOL_SIGNALS)
OFFSETS = (("offset_index", "the index"), ("offset_task_outcome", "Task Outcome"),
           ("offset_tool_use", "Tool Use"))

# Who read the page before release. Filled in after the review, never before.
READER_NOTE = (" On 2026-12-24 earlier versions of this page, the README and the report were read against the PDF and the "
               "stored files by GPT-6.3 Astra in Codex, a model of another family and the one that first raised "
               "the question. Its findings were used to correct the text. GPT-6.3 Astra is the model in row 2 "
               "of Figure 10. On 2026-12-25 the same model reviewed the corrected files and added the check "
               "of the plotted positions and further checks of three unusual board dates. Claude Fable 5.2 then "
               "reviewed those additions, recomputed them with separate code and corrected eight points; two of "
               "those corrections add to the analysis of the dots. GPT-6.3 Astra in Codex read those "
               "corrections, recomputed the numbers then given for the dots with code of its own that reads the drawings "
               "from the PDF, and returned 17 points, among them two further readings of the PDF (Figures 1a and 6a, and the "
               "heights of Figure 7a). Claude Fable 5.2 checked the 17 points, repeated the two readings with "
               "its own code and corrected all 17. GPT-6.3 Astra in Codex then read those corrections as "
               "well, in the session in which it had made its revision, and returned 16 further points, "
               "which Claude Fable 5.2 checked and corrected. GPT-6.3 Astra in Codex read those corrections "
               "too, in a new session, and returned 20 more points, which Claude Fable 5.2 checked and "
               "corrected as well. In another new session GPT-6.3 Astra in Codex read those corrections in "
               "turn: it found twelve of its 20 points resolved, five resolved in part and three resolved "
               "with a new fault at the same place, and returned 21 more points, which Claude Fable 5.2 "
               "checked and corrected. On 2026-12-26 GPT-6.3 Astra in Codex read a part of those "
               "corrections with a narrow brief (one paragraph of the report, the two points it had graded "
               "necessary, and the account of who did what): it found both points resolved and returned "
               "three points on the wording of the credits, which Claude Fable 5.2 checked and corrected. "
               "The corrections of the other 19 points and of those three have been checked only "
               "within the writer's model family. So every "
               "part of this audit was written by one of the two models in rows 1 and 2 of Figure 10, and "
               "every check of it came from their two model families.")
LICENCE = "https://creativecommons.org/licenses/by/4.0/"   # the paper's licence


def _e(text) -> str:
    return html.escape(str(text), quote=True)


def _file(path: str, text: str | None = None) -> str:
    return f'<a href="{LINK_BASE}{path}">{text or f"<code>{path}</code>"}</a>'


def _hundredths(x: Fraction) -> int:
    return int(x * 100)


def _thousandths() -> list[int]:
    weights = keyed.capability_weights()
    return [int(weights[name] * THOUSAND) for name in COLUMNS]


def _gap_times_total(row: dict, weights: list[int]) -> int:
    cells = row["cells"]
    return sum(weights) * cells[keyed.INDEX_10][0] - sum(
        w * cells[name][0] for name, w in zip(COLUMNS, weights))


def _table(ident: str, caption: str, head: list[str], rows: list[str], label: str) -> list[str]:
    """A table that scrolls sideways on a narrow screen. Its caption stays outside the part that scrolls."""
    return [f'<p class="cap" id="cap-{ident}">{caption}</p>',
            f'<div class="scroll" tabindex="0" role="region" aria-label="{_e(label)}">',
            f'<table id="{ident}" aria-describedby="cap-{ident}">',
            "<thead>", *head, "</thead>", "<tbody>", *rows, "</tbody></table></div>"]


def _spread(c: dict) -> dict[str, float]:
    """Highest minus lowest of the three offsets, on the dates where all three are worked out."""
    series = {s["date"]: s for s in c["c3"]["series"]}
    return {d: max(float(series[d][k]) for k, _ in OFFSETS) - min(float(series[d][k]) for k, _ in OFFSETS)
            for d in c["raw_headline_exact_dates"]}


def _closest(c: dict) -> tuple[str, str, str, float]:
    """The date and the two offsets that are nearest to each other."""
    series = {s["date"]: s for s in c["c3"]["series"]}
    return min(((d, first[1], second[1], abs(float(series[d][first[0]]) - float(series[d][second[0]])))
                for d in c["raw_headline_exact_dates"] for first, second in combinations(OFFSETS, 2)),
               key=lambda item: item[3])


def _apart(c: dict) -> dict:
    """The two consecutive matching dates between which the three offsets change most differently."""
    exact = c["exact_dates"]
    steps = [s for s in c["c3"]["steps"] if all(s[k] is not None for k, _ in OFFSETS)
             and s["from"] in exact and s["to"] in exact]
    return max(steps, key=lambda s: max(float(s[k]) for k, _ in OFFSETS) - min(float(s[k]) for k, _ in OFFSETS))


def script_data(data: dict, a: dict) -> dict:
    """What the page's script is given."""
    weights = _thousandths()
    a3 = a["a3"]
    low, high = _hundredths(a3["low"]), _hundredths(a3["high"])
    rows = []
    for row, gap in zip(data["figure10"], a["gaps"]):
        rows.append({"row": row["row"], "model": row["model"],
                     "index": row["cells"][keyed.INDEX_10][0],
                     "scores": [row["cells"][name][0] for name in COLUMNS],
                     "gapTimesTotal": _gap_times_total(row, weights),
                     "gapLong": _signed(gap["g"], 6)})
    return {"columns": list(COLUMNS), "weights": weights, "rows": rows, "bound": BOUND,
            "min": SLIDER[0], "max": SLIDER[1], "start": 0, "allFit": [low, high],
            "axis": list(AXIS),
            "presets": [{"id": "set-none", "c": 0}, {"id": "set-low", "c": low},
                        {"id": "set-mid", "c": MIDDLE}, {"id": "set-high", "c": high}]}


def _plot_section(a: dict, n: int) -> list[str]:
    """What the dots of Figure 8 add: a separate check using the vector drawing, never the slider's input.

    Each safeguard joins its conditions with `and` and nothing else, so that the
    tests can give every condition a failing input of its own and take it out alone.
    """
    out: list[str] = []
    w = out.append
    p = a["figure8_plot"]
    cap = p["total_allowance"]
    six, nine = p["six"]["minimax"], p["nine"]["minimax"]
    _require(six < 1 and six > nine and nine > cap and cap == Fraction(1, 2) + p["plot_allowance"],
             "changing weights alone exceeds the assumed allowance of the plot check")
    # The two ranges of the last paragraph, with the decimals they are printed with. A range
    # that holds no number with those decimals would be printed with its ends crossed.
    _require(_printable(*p["shift"], 4) and _printable(*p["ratio"], 6),
             "the range of the addition and that of the multiplier each hold a number with the decimals of the page")
    _require(p["figure7a_rounded_matches"] == n and p["figure7a_grid_error"] < figure8.GRID_ERROR,
             "the highest positions of Figure 7a are the dots of the page rounded to two decimals")
    bars = p["panels_with_bars"]
    widest = max(panel["max_difference"] for panel in bars.values())
    _require(len(bars) == 3 and widest < figure8.DRAWN,
             "the highest bars of Figures 1a and 6a stand at the dots of the page")
    down, up = p["other_rounding"]["down"], p["other_rounding"]["up"]
    _require(not down["six"]["fits"] and down["nine"]["fits"] and not up["six"]["fits"] and not up["nine"]["fits"],
             "with signals rounded down or up only nine free weights rounded down fit the dots of the page")
    _require(down["shift"][0] < down["shift"][1] and down["ratio"][0] < down["ratio"][1]
             and up["shift"][0] < up["shift"][1] and up["ratio"][0] < up["ratio"][1],
             "an addition and a multiplier exist on the page under rounding down and under rounding up")
    f11 = p["figure11"]
    _require(_both_sides(p["dot_minus_label"]) and _both_sides(p["half_width_minus_label"])
             and _both_sides(f11["dot_minus_label"]) and _both_sides(f11["half_width_minus_label"]),
             "the drawn index values of the page lie on both sides of their labels and within half a point")
    seen = p["figure7a_heights"]
    found, heights = len(seen["matched"]), seen["height_minus_label"]
    _require(0 < found and seen["values"] == 3 * found and _both_sides(heights),
             "the heights of Figure 7a on the page lie on both sides of the labels of Figure 12 and within half a point")
    _require(seen["max_weighted_error"] < figure8.DRAWN / 10,
             "the weighted heights of Figure 7a on the page lie close to the dots of Figure 11")
    # Rows whose printed index no best set of weights gives, with six tool weights and with nine.
    far = [{row["row"] for row in p[key]["label_out_of_reach"] if row["in_every_best_set"]} for key in ("six", "nine")]
    common = _listed([f"row {number}" for number in sorted(far[0] & far[1])])
    _require(common != "",
             "one printed index of the page is out of reach of every best set of weights")

    def enough(fit):
        """A tolerance per dot that is enough: the threshold rounded up, and the next number
        with six decimals where the threshold itself is not enough. Below zero none is needed."""
        return (_above if fit["tolerance_must_exceed_it"] else _up)(max(fit["excess_over_rounding"], 0), 6)

    w('<h2 id="h-plot">How much do the dots in Figure 8 tell us?</h2>')
    w(f"<p><strong>Added after the original checks.</strong> The slider uses whole numbers. Figure 8 "
      f"draws the same index with finer spacing. Its dots and interval half-widths round to the printed values. "
      f"Figure 7a draws the index to two decimals. Its highest {n} positions are the {n} dots of Figure 8 "
      f"rounded to two decimals, to within {_d(figure8.GRID_ERROR, 5)} point. Figure 1a and the two panels of "
      f"Figure 6a headed “All models” draw each model as a dot on a vertical interval bar. In each of these "
      f"three panels the {n} highest middles of the bars, in descending order, lie within {_up(widest, 5)} point "
      f"of the {n} dots of Figure 8 in the order of its rows. So four drawings of the PDF agree on these {n} values. "
      f"This checks consistency within the "
      f"PDF. It cannot tell us how close the drawings are to the underlying data.</p>")
    w("<p>For this check the dots replace the whole-number index labels as targets. We keep the nine "
      "signal labels from Figure 10.</p>")
    w(f"<p>Suppose each dot is accurate to <strong>{_d(p['plot_allowance'])} point</strong>. If the nine "
      f"signals were rounded to the nearest integer, their weighted average can move by up to 0.50 point. "
      f"That allows a difference of {_d(cap)} point between the weighted labels and a dot.</p>")
    w('<figure class="errors"><figcaption>Smallest possible worst error across all rows, in index points'
      '</figcaption>')
    w(f'<p class="soft">The dashed line marks the assumed limit of {_d(cap)}. The scale runs from 0 to 1. '
      f'The two values are rounded to six decimals.</p>')
    for label, amount in (("Vary the six tool weights, keeping their total", six), ("Vary all nine weights", nine)):
        w(f'<div class="error-row"><span>{label}</span><strong>{_d(amount, 6)}</strong>'
          f'<span class="track" aria-hidden="true" style="--limit:{_d(100 * cap, 4)}%">'
          f'<span style="width:{_d(100 * amount, 4)}%"></span></span></div>')
    w('</figure>')
    w(f"<p>For each bar we chose one set of nonnegative weights adding to one for all {n} rows, without a "
      f"shift or multiplier. Even the best nine weights miss the limit by about {_d(nine - cap, 6)} point. "
      f"For the nine weights, {enough(p['nine'])} point of uncertainty per dot would be "
      f"enough to fit the dots alone. Neither kind of weights, the six tool weights or all nine, gives every "
      f"printed index when chosen to fit the dots best: the weighted labels of {common} then lie more than one "
      f"point from the printed index. Weights that also had to give the printed indexes could not do with a "
      f"smaller tolerance.</p>")
    # The largest number with two decimals below each exact threshold: “more than” then holds of it.
    more = {way: {key: _below(fits[key]["excess_over_rounding"], 2) for key in ("six", "nine")}
            for way, fits in (("nearest", p), ("down", down), ("up", up))}
    w(f"<p>The paper does not say how the signal scores were rounded, and the chart takes them as rounded to "
      f"the nearest whole number. If all nine were rounded down, "
      f"{enough(down['nine'])} point per dot would be enough for the best nine weights, "
      f"so this check would not exclude them. If all nine were rounded up, the best nine weights would need "
      f"more than {more['up']['nine']} point per dot. The six tool weights fail in all three cases: they would "
      f"need more than {more['nearest']['six']} point per dot if the signals were rounded to nearest, more than "
      f"{more['down']['six']} if all nine were rounded down and more than {more['up']['six']} if all nine were "
      f"rounded up.</p>")
    w(f"<p><strong>What the drawings show about rounding.</strong> Each index label of Figure 8 is the whole "
      f"number nearest to its dot: the dots lie on both sides of "
      f"the labels and within half a point of them. The same holds in Figure 11, which draws the Alignment "
      f"Index in the same way. Figure 7a also draws the three signals of the Alignment Index more finely than "
      f"Figure 12 prints them, without naming the models. For {found} of the {n} rows, exactly one of the "
      f"{p['figure7a_positions']} drawn models has three heights whose weighted average, taken with the paper's "
      f"weights, lies within {_d(figure8.DRAWN, 4)} point of the row's dot in Figure 11; each of these {found} "
      f"lies within {_up(seen['max_weighted_error'], 6)} point of it. The search assumes those weights and so "
      f"does not test them. In "
      f"these rows each of the {seen['values']} labels is the whole number nearest to the drawn value. For the "
      f"nine signal scores of Figure 10 this audit found no finer drawing in the PDF.</p>")
    w(f"<p>With the paper's weights and the nine signals taken as rounded to the nearest whole number, even "
      f"taking the dots as exact leaves room for either a common addition "
      f"(about {' to '.join(_inward(*p['shift'], 4))} points) or a common multiplier "
      f"(about {' to '.join(_inward(*p['ratio'], 6))}). The ends are rounded inward. If all nine "
      f"signals were rounded down or up, the two ranges would lie elsewhere, and an addition and a multiplier "
      f"would each still fit. See §4.1 of the {_file('results/RESULTS.md', 'full report')} for the calculation.</p>")

    return out


def body(data: dict, a: dict, b: dict, c: dict) -> list[str]:
    g, a1, a3, a4, a6, a7 = a["gaps"], a["a1"], a["a3"], a["a4"], a["a6"], a["a7"]
    n = len(g)
    weights = _thousandths()
    total = sum(weights)
    rel = b["release"]
    dates, exact, inexact = c["dates"], c["exact_dates"], c["inexact_dates"]
    raw_exact = c["raw_headline_exact_dates"]
    series = {s["date"]: s for s in c["c3"]["series"]}
    pm = [row["cells"][keyed.INDEX_10][1] for row in data["figure10"]]
    out: list[str] = []
    w = out.append

    # ---- what the sentences below rest on ----
    _require(not a1["fits"] and a1["min"] > BOUND, "with no constant no row of the page fits")
    _require(not a3["empty"] and (a3["low"] * 100).denominator == 1 and (a3["high"] * 100).denominator == 1
             and SLIDER[0] < a3["low"] * 100 and a3["high"] * 100 < SLIDER[1],
             "the ends of the constant's range are whole hundredths inside the slider")
    _require(all(Fraction(w_) == keyed.capability_weights()[name] * THOUSAND for name, w_ in zip(COLUMNS, weights))
             and total == 3500
             and all(Fraction(_gap_times_total(row, weights), total) == gap["g"]
                     for row, gap in zip(data["figure10"], g)),
             "the page's whole-number gaps equal the gaps of the results")
    _require(AXIS[0] <= SLIDER[0] / 100 - BOUND and SLIDER[1] / 100 + BOUND <= AXIS[1]
             and AXIS[0] < float(a1["min"]) and float(a1["max"]) < AXIS[1],
             "the chart's axis holds every gap and the band at both ends of the slider")

    low, high = _d(a3["low"]), _d(a3["high"])
    middle = Fraction(MIDDLE, 100)
    w(f'<p class="eyebrow">An audit of Arena Team, “Agent Arena: Large-Scale Randomized Controlled '
      f'Trials for AI Evaluation”, <a href="{PAPER}">arXiv:2612.27331v1</a></p>')
    w(f"<h1>{_e(TITLE)}</h1>")
    w(f'<p class="lead" id="lead"><strong>In short.</strong> The paper describes its headline score, the Agent '
      f"Arena Index, as a weighted average of nine signal scores, each a score for one part of how an agent "
      f"performs, and it gives the weights. Its Figure 10 prints the index and the nine scores for {n} models. "
      f"In each of the {n} rows the printed index is higher than the weighted average of the nine scores "
      f"printed beside it, by {_d(a1['min'])} to {_d(a1['max'])} points. If every printed number is the nearest "
      f"whole number to an exact value, the difference can be at most 1. Rounding down or up keeps it "
      f"below 2. Adding one number between {low} and {high} to every weighted average lets all {n} rows "
      f"pass the test on whole-number labels. A multiplier or different tool weights can pass it too. "
      f'<a href="#h-plot">The dots in Figure 8</a> put a tighter limit on changing weights alone if their '
      f"positions are accurate enough; how tight depends on how the signal scores were rounded. A shift "
      f"common to all rows changes no model's rank, and "
      f"the estimates behind the scores were not tested here.</p>")
    w("<p>Claude Fable 5.2, an AI model, wrote the original audit at the direction of Kenrin. Claude Fable 5.2 "
      "is also the model in row 1 of Figure 10, the table examined here. The main checks were written down on "
      "2026-12-24. The 2026-12-18 idea note already recorded the printed gap. By 2026-12-22 the study "
      "author had seen the main numbers of the printed figures and of the "
      "leaderboard of 2026-12-17, and had read the released code without running it, so a match with them is "
      f"a second derivation and not a blind prediction.{READER_NOTE}</p>")

    # ---- the 20 rows ----
    w('<h2 id="h-rows">The 20 rows of Figure 10</h2>')
    w("<p>Four terms are used on this page. A <strong>signal score</strong> is the paper's score for one part "
      "of an agent's performance: task completion, user satisfaction, steerability (how well a user can steer "
      "the agent with corrections) and six kinds of tool use. The <strong>weighted average</strong> of a row "
      "is task completion + user satisfaction + steerability + the six tool scores, each tool score times its "
      "weight, all divided by 3.5. The weights are the paper's: 1 for each of the first three (Appendix C, "
      "p. 27) and six tool weights that add to 0.5 (Table 4, p. 27), so the nine add to 3.5. The "
      "<strong>gap</strong> of a row is its printed index minus that average. A row <strong>fits</strong> a "
      f"constant when its gap is within {BOUND} of the constant, the two ends included. Every number in "
      "Figure 10 is whole. If each is the nearest whole number to an exact value, rounding can move the "
      "weighted average by up to 0.5 and the index by up to 0.5, so the gap of the printed numbers can differ "
      "from the exact one by up to 1.</p>")
    first = data["figure10"][0]
    cells = first["cells"]
    main = " + ".join(str(cells[name][0]) for name in keyed.MAIN_SIGNALS)
    tools = " + ".join(f"{_d(Fraction(w_, THOUSAND), 3)} × {cells[name][0]}"
                       for name, w_ in zip(keyed.TOOL_SIGNALS, weights[len(keyed.MAIN_SIGNALS):]))
    _require(first["row"] == 1 and g[0]["row"] == 1
             and g[0]["M"] == Fraction(sum(w_ * cells[name][0] for name, w_ in zip(COLUMNS, weights)), total),
             "the worked example of row 1 gives the weighted average of the results")
    w(f"<p>Row 1 as an example: ({main} + {tools}) ÷ 3.5 = {_d(g[0]['M'])}. The figure prints "
      f"{g[0]['P']}, so the gap is {_signed(g[0]['g'])}.</p>")
    w('<div class="controls">')
    w('<label for="c-range" id="c-label">Constant added to the weighted average of every row</label>')
    w(f'<input type="range" id="c-range" min="{SLIDER[0]}" max="{SLIDER[1]}" step="1" value="0" '
      f'aria-valuetext="0.00" disabled>')
    w(f'<input type="number" id="c-number" min="{_d(Fraction(SLIDER[0], 100))}" '
      f'max="{_d(Fraction(SLIDER[1], 100))}" step="0.01" value="0.00" aria-labelledby="c-label" '
      f'aria-describedby="c-hint" disabled>')
    w('<span class="presets">')
    w('<button type="button" id="set-none" disabled>No constant</button>')
    w(f'<button type="button" id="set-low" disabled>{low}</button>')
    w(f'<button type="button" id="set-mid" disabled>{_d(middle)}</button>')
    w(f'<button type="button" id="set-high" disabled>{high}</button>')
    w("</span>")
    w("</div>")
    margin = BOUND - max(abs(r["g"] - middle) for r in g)
    w(f'<p class="soft" id="c-hint">The constant runs from {_d(Fraction(SLIDER[0], 100))} to '
      f"{_d(Fraction(SLIDER[1], 100))} in steps of 0.01. A typed value counts when you press Enter or leave "
      f"the box, and is rounded to two decimals, a 5 in the third decimal upward. Write it as a plain decimal "
      f"number such as 2.5. Another form, such as 2.5e0, is not taken, and the box goes back to the constant in "
      f"use.</p>")
    w(f'<p class="soft" id="c-ends">{low} and {high} are the two ends of the range in which every row fits. '
      f"There one row lies exactly on the edge of the test and passes only if half points were rounded one way "
      f"for its nine scores and the other way for its index. At {_d(middle)} no row is nearer than "
      f"{_down(margin)} to the edge.</p>")
    w(f'<p id="status" aria-live="polite">With no constant, {len(a1["fits"])} of {n} rows fit.</p>')
    w('<div id="chart"></div>')
    w("<p class=\"soft\">Each dot is the gap of one row. The band is everything within "
      f"{BOUND} of the constant, and the dashed line is the constant itself. A filled dot is a row that "
      "fits.</p>")
    w('<noscript><p class="soft">The slider, the buttons and the chart need scripts and are switched off. Every '
      "table on this page is complete without them, and the last column of the first table shows the case of "
      "no constant.</p></noscript>")
    rows = [f'<tr><td>{r["row"]}</td><td class="name">{_e(r["model"])}</td><td>{r["P"]}</td>'
            f'<td>{_d(r["M"])}</td><td>{_signed(r["g"])}</td>'
            f'<td class="t {"yes" if r["row"] in a1["fits"] else "no"}" id="fit-{r["row"]}">'
            f'{"fits" if r["row"] in a1["fits"] else "does not fit"}</td></tr>' for r in g]
    out.extend(_table(
        "rows",
        "Figure 10 of the paper (p. 30), row by row: the printed index, the weighted average of the nine "
        "printed scores, and the gap between them. Averages and gaps are shown to two decimals; the test uses "
        "their exact values. With scripts on, the last column follows the slider.",
        ["<tr><th>Row</th><th class=\"t\">Model</th><th>Printed index</th><th>Weighted average</th>"
         "<th>Gap</th><th class=\"t\">With this constant</th></tr>"],
        rows, "The 20 rows of Figure 10 with their gaps"))
    w('<p class="soft" id="selfcheck"></p>')
    _require(a3["low_set_by"] != a3["high_set_by"], "two different rows set the ends of the constant's range")
    _require(a3["low"] < middle < a3["high"] and margin > 0,
             "the constant of the middle button lies strictly inside the test for every row of the page")
    w(f"<p>With no constant, which is the weighted average as §3.2 of the paper describes the index, "
      f"{len(a1['fits'])} of the {n} rows fit. All {n} fit when the constant is between {low} and {high}: "
      f"row {a3['low_set_by']}, with the largest gap, sets the lower end, and row {a3['high_set_by']}, with "
      f"the smallest, sets the upper end. At the two ends themselves one row sits exactly on the edge of the "
      f"test. At {low}, row {a3['low_set_by']} fits only if all nine of its exact scores were a half point "
      f"above the printed ones and its exact index a half point below, with half points rounded down for the "
      f"scores and up for the index. At {high}, row {a3['high_set_by']} fits only the other way round. A "
      f"constant strictly inside the range needs no such coincidence: at {_d(middle)} every row is at least "
      f"{_down(margin)} inside the test. This shows that one added number is enough to pass the test on the "
      f"whole-number labels. It does not show that the published scores were made by adding one.</p>")
    w("<p>A search of the text of all 32 pages of the paper for words such as “round”, “nearest” and “decimal” "
      "found no statement of how the printed numbers were rounded. If a number was rounded down or up to a "
      "neighbouring whole number instead of to the nearest, other gaps are allowed, and under every mix of the "
      f"three a gap stays smaller than 2 in size. The smallest of the {n} gaps is {_d(a1['min'])}. So with the "
      f"printed weights and no multiplier, no row fits without an added number under any of them "
      f"({_file('results/RESULTS.md', 'full report')}, §3).</p>")
    head = ("<tr class=\"top\"><th>Row</th><th class=\"t\">Model</th><th>Agent Arena Index</th>"
            + "".join(f"<th>{_e(name)}</th>" for name in COLUMNS) + "</tr>")
    sub = ("<tr class=\"sub\"><th class=\"t\" colspan=\"2\">Weight</th><th>—</th>"
           + "".join(f"<th>{_d(Fraction(w_, THOUSAND), 3) if w_ != THOUSAND else '1'}</th>" for w_ in weights)
           + "</tr>")
    rows = [f'<tr><td>{row["row"]}</td><td class="name">{_e(row["model"])}</td>'
            f'<td>{row["cells"][keyed.INDEX_10][0]}</td>'
            + "".join(f'<td>{row["cells"][name][0]}</td>' for name in COLUMNS) + "</tr>"
            for row in data["figure10"]]
    out.extend(_table(
        "printed",
        f"The scores of Figure 10 as printed, in the figure's order of columns, with the weight of each signal. "
        f"The ± that the figure prints beside each score is left out here; it is in "
        f"{_file('ledger/cells.tsv', 'the table of all numbers read from the figures')}.",
        [head, sub], rows, "The printed scores of Figure 10"))

    # ---- what else fits ----
    w('<h2 id="h-else">What else would fit the whole-number labels?</h2>')
    # Printed with five decimals, each end rounded inward: the two printed ends must lie in the range.
    # The results also say by a flag of their own whether any ratio fits; it has to agree.
    _require(not a4["empty"] and _printable(a4["low"], a4["high"], 5),
             "one ratio with five decimals fits every row of the page")
    tight = a["a5"][0]
    _require(all(item["no_solution"] for item in a["a5"]) and tight["delta"] == Fraction(5, 10000),
             "rounding of the printed tool weights closes no row of the page")
    table4 = keyed.tool_weights()
    execute, web = a6["ranges"]["Execute"], a6["ranges"]["Web retrieval"]
    _require(a6["feasible"] and execute[0] > table4["Execute"] and web[1] < table4["Web retrieval"],
             "free tool weights that fit lie away from Table 4 for Execute and Web retrieval")
    w("<ul>")
    w(f"<li><strong>One multiplier.</strong> If the index were the weighted average times one number, the same "
      f"for all rows, all {n} rows would fit for any multiplier from "
      f"{' to '.join(_inward(a4['low'], a4['high'], 5))} (ends rounded inward). The {n} indexes run from {min(r['P'] for r in g)} to "
      f"{max(r['P'] for r in g)}; over that range a multiplier near 1.002 moves the gap by about half a "
      f"point, which is less than rounding allows.</li>")
    w(f"<li><strong>Other tool weights.</strong> Table 4 prints its weights to three decimals. If each printed "
      f"weight is off by up to half a unit of the third decimal, with their sum kept at 0.5, a row's weighted "
      f"average moves by at most {_up(tight['largest_reach'], 3)} points, and no row fits. Six tool weights "
      f"chosen freely, not negative and adding to 0.5, can make all rows fit, but only away from Table 4: "
      f"Execute at least {_down(execute[0], 3)} where Table 4 has {_d(table4['Execute'], 3)}, and Web "
      f"retrieval at most {_up(web[1], 3)} where it has {_d(table4['Web retrieval'], 3)}.</li>")
    w("</ul>")
    w("<p>The whole-number labels alone permit all three explanations.</p>")
    _require(len(a7["fits"]) == len(a7["rows"]) == n, "the Alignment Index fits in every row of the page")
    equal = sum(1 for r in a7["rows"] if r["g"] == 0)
    w(f"<p><strong>A control.</strong> The paper has a second index, the Alignment Index, with three signals "
      f"and the weights 0.5 (unauthorized action), 0.25 (false attribution) and 0.25 (deceptive completion) "
      f"(Appendix C). Read from the PDF and worked out in the same way, {len(a7['fits'])} of the "
      f"{len(a7['rows'])} rows of Figure 12 fit with no constant: the printed index minus the weighted "
      f"average lies between {_signed(a7['min'])} and {_signed(a7['max'])}, and it is zero in {equal} rows. A "
      f"constant between {_signed(a7['max'] - BOUND)} and {_signed(a7['min'] + BOUND)} would fit them as "
      f"well. So the control shows that the same reading and arithmetic pass on a second table. It does not "
      f"show that the Alignment Index has no added number.</p>")

    out.extend(_plot_section(a, n))
    p = a["figure8_plot"]

    # ---- the released code ----
    w('<h2 id="h-code">The program the authors released</h2>')
    _require(rel["equal_within_1e-6"] and rel["largest_difference"] < 1e-12
             and rel["entries_in_index"] == rel["entries_with_every_signal"] == rel["models"],
             "the released code returns the weighted mean for every model of the page")
    commit = b["sources"]["commit"]
    coverage = Fraction(repr(rel["min_coverage"])) * 100
    _require(coverage.denominator == 1 and rel["entries_in_index"] == rel["entries_with_every_signal"] == rel["models"],
             "the run of the page scores every model on all nine signals with a whole percentage as its floor")
    w(f'<p>The authors published the program that computes the scores as the package '
      f'<a href="{CODE}"><code>arena-rank</code></a>. It was read and run at commit <code>{commit[:7]}</code> '
      f"of 2026-12-18. Its nine weights equal the paper's, name by name. In it each signal score gets a level "
      f"of its own (a number added for all models alike), and for a model that has all nine signal scores the "
      f"index is their weighted mean with nothing added. Run on the authors' "
      f'<a href="{RELEASE}">public sample of {rel["sessions"]:,} sessions</a> with the settings of the '
      f"authors' own example (at least 20 observations of a model on a signal, 200 for steerability, and "
      f"scores for at least {coverage}% of the total weight), it scores all {rel['models']} models on all nine "
      f"signals and returns for each an index that equals the weighted mean of that model's nine signal scores "
      f"to within a trillionth of a point, before any rounding for display. This is a statement about the "
      f"released program on that sample. The sample cannot reproduce "
      f"Figure 10, and how the published leaderboards were computed was not observed "
      f"({_file('results/RESULTS.md', 'full report')}, §8).</p>")

    # ---- the boards ----
    w('<h2 id="h-boards">The published leaderboards, by date</h2>')
    _require(not c["print_date_on_file"] and stage_c.PRINT_DATE not in dates,
             "the stored dataset lists no board of the paper's date")
    files = len(c["files"])
    w(f'<p>The team publishes its leaderboards as a <a href="{DATASET}">dataset</a>. {files} of its files are '
      f"read here, as stored on {c['commit_history']['read_on']} at revision <code>{c['revision'][:7]}</code>: the full "
      f"history of each of the {files} boards whose name begins with “agent”. This section is about those "
      f"{files} files, and for the index and its two groups about the category “overall”. A board, below, is "
      f"the leaderboard published on one date. The files list {len(dates)} publish dates for the index, from "
      f"{dates[0]} to {dates[-1]}. The paper gives its findings as of 16 December 2026 (p. 10), and none of "
      f"the {len(dates)} dates is {stage_c.PRINT_DATE}. So no board of that day was examined, and what "
      f"follows is about the boards of other days.</p>")
    w("<p>Besides the index, these files hold two group indexes, Task Outcome (task completion and user "
      "satisfaction together) and Tool Use (the tool signals together), and raw scores (the column "
      "<code>score</code> of a signal's file), on a scale where one unit corresponds to 1000 index points. In "
      "these files the six tool signals do not appear one by one.</p>")
    stated = stage_c.STATED
    w("<p>If the index is the stated weighted average, it equals (2 × Task Outcome + 0.5 × Tool Use + "
      "steerability) ÷ 3.5, plus one number where the levels of the scores differ. For each date a formula of "
      "that shape was fitted to the files: the published index as a multiple of the Task Outcome index, plus a "
      "multiple of the Tool Use index, plus a multiple of raw steerability, plus one added number. The three "
      "multipliers and the added number are the ones that make the sum of the squared errors smallest, over "
      "the models that are in every file of that formula on that date.</p>")
    before_change = [d for d in dates if d < stage_c.NEW_SIGNALS_FROM]
    unused = {name: c["files"][name]["dates"][-1]
              for name in sorted(set(c["files"]) - {config for config, _, _ in stage_c.BOARDS.values()})}
    _require(sorted(unused) == ["agent_bash_recovery_steps"]
             and unused["agent_bash_recovery_steps"] < stage_c.NEW_SIGNALS_FROM
             and c["files"]["agent_tool_hallucination"]["dates"][-1] < stage_c.NEW_SIGNALS_FROM,
             "only the bash recovery history is unused and both old tool histories end before the change")
    head = ["<tr class=\"top\"><th class=\"t\">Date</th><th class=\"t\">Signals</th><th>Models</th>"
            "<th>Task Outcome index</th><th>Tool Use index</th><th>Raw steerability</th><th>Added number</th>"
            "<th>Largest error</th></tr>",
            f"<tr class=\"sub\"><th class=\"t\" colspan=\"3\">Implied by the paper's weights</th>"
            f"<th>{_d(stated['task_outcome'], 6)}</th><th>{_d(stated['tool_use'], 6)}</th>"
            f"<th>{_d(stated['raw_st'], 3)}</th><th>—</th><th>0</th></tr>"]
    rows = []
    for date in dates:
        f = c["c1"][date]
        co = f["coefficients"]
        residual = f"below {TINY}" if float(f["largest_residual"]) < 1e-6 else _d(f["largest_residual"], 3)
        rows.append(f'<tr><td class="t">{date}</td><td class="t">{f["signals"]}</td><td>{f["models"]}</td>'
                    f'<td>{_d(co["task_outcome"], 6)}</td><td>{_d(co["tool_use"], 6)}</td>'
                    f'<td>{_d(co["raw_st"], 3)}</td><td>{_d(f["constant"], 3)}</td><td>{residual}</td></tr>')
    out.extend(_table(
        "blocks", "The published index fitted on its published groups, one row per board date. The three "
        "middle columns are the fitted multipliers; the second header row gives the multipliers that the "
        "paper's weights imply. The last column is the largest absolute error of the fitted formula over the "
        "models of that date, in index points. The added number of a fit is not the constant of the slider: it "
        "also holds the levels of the three scores it is fitted on. “Signals” is four up to "
        f"{before_change[-1]}: that count takes bash reliability as the one tool signal, and on those dates the "
        "Tool Use index does follow that one raw score (below). Only the bash recovery history "
        f"(to {unused['agent_bash_recovery_steps']}) enters no formula. The tool hallucination history "
        "helps explain the raw score on the first two dates. “Signals” is nine from "
        f"{stage_c.NEW_SIGNALS_FROM}, the first board after the team announced on 2026-12-16 that the Tool Use "
        "index is now built from six new signals; the count of nine is taken from that announcement and the "
        "paper, not measured from the files.", head, rows, "Fitted multipliers by board date"))
    _require(len(exact) == len(dates) - 1 and len(inexact) == 1
             and all(c["c1"][d]["exact"] and c["c2"][d]["exact"] for d in exact),
             "all boards of the page but one fit exactly")
    odd = inexact[0]
    odd_fit = c["c1"][odd]["coefficients"]
    w(f"<p>On {len(exact)} of the {len(dates)} dates the three fitted multipliers equal the implied ones to "
      f"within {TINY} and the largest error is below {TINY} points. These are called the <strong>matching "
      f"dates</strong> below. On them one added number is left over, the same for every model of the date. "
      f"The other date is {odd}, the first after the change of the tool signals. There the fitted formula is "
      f"off by up to about {_d(c['c1'][odd]['largest_residual'], 3)} points, and its multipliers are "
      f"{_d(odd_fit['task_outcome'], 6)}, {_d(odd_fit['tool_use'], 6)} and {_d(odd_fit['raw_st'], 3)}. Why the "
      f"files of that date agree less closely with each other is not known.</p>")
    old = [d for d in dates if series[d]["offset_index"] is None]
    _require(all(series[d]["offset_index"] is not None for d in raw_exact) and old == dates[:2],
             "the page gives an offset of the index on every date but the first two")
    spread = _spread(c)
    _require(len(raw_exact) >= 10 and all(d in exact for d in raw_exact) and min(spread.values()) > 0.5,
             "the three offsets of the page differ on every date where all three are exact")
    direct = [d for d in dates if "tool_use_on_raw_bash" in c["offsets"][d]]
    _require(direct == [d for d in dates if d < stage_c.NEW_SIGNALS_FROM] and odd not in direct,
             "the files hold a raw tool score exactly on the dates before the change of the tool signals")
    both = [d for d in raw_exact if d in direct]
    w(f"<p>The raw scores allow a closer look at that added number. On the {len(raw_exact)} matching dates "
      f"from {raw_exact[0]} on, the published index equals 1000 × the raw headline score that the files also "
      f"hold, plus one number, to within {TINY}. On the {len(both)} of those dates for which the files hold a "
      f"raw tool score, that raw headline score equals (raw task completion + raw user satisfaction + raw "
      f"steerability + 0.5 × raw tool score) ÷ 3.5. The Task Outcome index is likewise 1000 × the average of "
      f"its two raw scores plus a number of its own, and the Tool Use index 1000 × its one raw score plus a "
      f"number of its own, up to {direct[-1]}. That number is called the <strong>offset</strong> of an index "
      f"here: what is left when 1000 × the raw scores is taken away, the same for every model of a board on "
      f"the dates where its formula matches. It is a fitted number. The files do not say how it comes about.</p>")
    rows = []
    for date in dates:
        s = series[date]
        index = "—" if s["offset_index"] is None else _d(s["offset_index"])
        basis = "raw tool score" if date in direct else "raw headline score (implied)"
        if date == odd:
            basis += "; this row is approximate"
        rows.append(f'<tr><td class="t">{date}</td><td>{index}</td><td>{_d(s["offset_task_outcome"])}</td>'
                    f'<td>{_d(s["offset_tool_use"])}</td><td class="t">{basis}</td></tr>')
    out.extend(_table(
        "offsets", "The offset of each published index by board date, in index points. The last column says "
        "where the offset of the Tool Use index comes from.",
        ["<tr><th class=\"t\">Date</th><th>Agent Arena Index</th><th>Task Outcome index</th>"
         "<th>Tool Use index</th><th class=\"t\">Tool Use offset taken from</th></tr>"],
        rows, "Offsets by board date"))
    residuals = " and ".join(_d(c["offsets"][d]["index_on_raw_headline"]["largest_residual"], 0) for d in old)
    near = _closest(c)
    step = _apart(c)
    odd_error = max(float(c["c2"][odd]["largest_residual"]),
                    float(c["offsets"][odd]["index_on_raw_headline"]["largest_residual"]))
    w(f"<p>On the {len(raw_exact)} matching dates from {raw_exact[0]} on, the highest of the three offsets is "
      f"{_d(min(spread.values()), 1)} to {_d(max(spread.values()), 1)} points above the lowest of the same "
      f"date. Two of the three can be close: on {near[0]} the offsets of {near[1]} and {near[2]} differ by "
      f"{_d(near[3])}. From one date to the next the three change by different amounts: from {step['from']} "
      f"to {step['to']}, for example, by {_signed(step['offset_index'])}, "
      f"{_signed(step['offset_task_outcome'])} and {_signed(step['offset_tool_use'])}.</p>")
    w(f"<p>Three notes on the table. From {stage_c.NEW_SIGNALS_FROM} on the files hold no raw tool score. For "
      f"those dates the offset of the Tool Use index is the one that the raw headline score implies, on the "
      f"assumption that this score is still the weighted average of raw scores given above; on the "
      f"{len(both)} earlier dates where both ways are open they give the same number. The row of {odd} is "
      f"the date that does not match: its three numbers come from fitted formulas that are off by up to "
      f"{_up(odd_error, 1)} points, and they are estimates. For {' and '.join(old)} the raw headline score "
      f"of the files does not line up with the index (a straight line through it is off by about {residuals} "
      f"points), so no offset of the index is given in this table.</p>")
    check = c["post_hoc"]["december_17"]["index_on_blocks"]
    _require(sorted(c["post_hoc"]["november"]) == old and c["post_hoc"]["december_17"]["date"] == odd
             and check["models"] == c["c1"][odd]["models"] and len(check["exceptions"]) == 1,
             "the extra board checks cover the first two dates and one exception on the unmatched date")
    exception = next(iter(check["exceptions"]))
    w(f"<p><strong>Two follow-up checks.</strong> On both November dates the raw headline score fits "
      f"a five-signal average including Tool Hallucination. The index fits four signals without it, plus "
      f"an offset. On {odd}, holding the three multipliers at the paper's values leaves the same added "
      f"number within {TINY} point for {check['models'] - 1} of {check['models']} models. The exception "
      f"is {_e(exception)}. The table keeps every model. This cannot tell us which input differs from "
      f"what was intended or explain the gap in the paper.</p>")

    # ---- what the checks show ----
    w('<h2 id="h-leaves">What the checks show, and what they leave open</h2>')
    w(f"<p>The labels allow a common addition, a multiplier or different tool weights. With the dots taken as "
      f"accurate to {_d(p['plot_allowance'])} point, changing weights alone fails if the nine signals were "
      f"all rounded to the nearest whole number or all rounded up. If all nine were rounded down, a free "
      f"choice of all nine weights can fit. The published boards cover other days.</p>")
    w("<ul>")
    w(f"<li><strong>Weights.</strong> On the {len(exact)} matching dates the published index follows its two "
      f"group indexes and raw steerability with the multipliers that the stated weights imply, 1, 1, 1 and "
      f"0.5 out of 3.5, to within {TINY}. The six weights inside Tool Use could not be checked on those boards, "
      f"because the six tool signals do not appear one by one in the {files} files.</li>")
    w(f"<li><strong>A multiplier.</strong> The same fits show no multiplier between the index and its "
      f"published groups on those dates, to the same precision. For the day the paper names no file was "
      f"available. From print, a multiplier is neither needed nor excluded.</li>")
    w(f"<li><strong>An added number.</strong> One number between {low} and {high} passes the test on print. "
      f"On the {len(raw_exact)} matching dates from {raw_exact[0]} on ({len(both)} with a raw tool score, "
      f"{len(raw_exact) - len(both)} with an implied one), the three published indexes carry "
      f"offsets whose highest is {_d(min(spread.values()), 1)} to {_d(max(spread.values()), 1)} points above "
      f"the lowest. So published indexes of one day can sit at different levels. This does not show what the "
      f"levels were on the day of the paper's figures, and the offsets of three combined indexes do not "
      f"measure the levels of the nine signal scores that Figure 10 prints.</li>")
    w("</ul>")
    w("<p>What was not seen is the nine signal scores behind a published index before rounding, for any day. "
      "The index of Figure 10 was read more finely than its whole-number label from four drawings in the "
      'PDF, <a href="#h-plot">Figures 1a, 6a, 7a and 8</a>. '
      "Without the signal scores, this audit describes the gap of Figure 10 and does not explain it.</p>")

    # ---- limits ----
    w('<h2 id="h-limits">Limits</h2>')
    _require(a1["max"] < min(pm), "the gap is smaller than every printed half-width of the index")
    att = c["c5"]
    _require(not att["captured"], "the page says that no same-day capture was made")
    w("<ul>")
    w(f"<li>The gap is smaller than the half-width of every interval that Figure 10 prints beside the index "
      f"(±{min(pm)} to ±{max(pm)}). A shift common to all rows changes no model's rank.</li>")
    w("<li>This audit checked how printed and published numbers relate to each other. It did not assess "
      "whether the estimates, their intervals, the randomized design, the session labels or any causal claim "
      "of the paper are sound.</li>")
    w("<li>The boards do not show the six individual tool scores.</li>")
    w(f"<li>The gap was not measured on a board of the same day as its signal scores. In the {files} files "
      f"read here only the index and the two group indexes come as index scores; the signals come as raw "
      f"scores. A saved copy of a leaderboard page that shows the index and "
      f"the nine signal scores for the same board, category and models as a board in the dataset would allow "
      f"this check, as far as the digits of that page go. No such copy was made for this audit "
      f"({_file('results/RESULTS.md', 'full report')}, §9).</li>")
    w("<li>The main numbers were seen two days before the checks were written down, as said at the top.</li>")
    w("<li>The model that wrote the original audit is ranked first in the table under test.</li>")
    w("</ul>")

    # ---- files ----
    w('<h2 id="h-files">Files</h2>')
    w("<ul>")
    w(f"<li>{_file('results/RESULTS.md', 'Full report')}: the analysis and its methods, the reading of the "
      f"program with line numbers, the boards, and what was added after the checks were written down.</li>")
    w(f"<li>{_file('README.md', 'README')}: the question, the findings in short, and the build and test "
      f"commands.</li>")
    w(f"<li>{_file('PREREGISTRATION.md', 'The checks as written down on 2026-12-24')}, and "
      f"{_file('CLAIM_INVENTORY.md', 'the claims of the paper that this audit touches')}.</li>")
    w(f"<li>{_file('ledger/cells.tsv', 'The labels read from Figures 8 to 12')}, with page and row.</li>")
    w(f"<li>The results as data: {_file('results/stage_a.json', 'the printed figures')}, "
      f"{_file('results/stage_b.json', 'the run of the released program')} and "
      f"{_file('results/stage_c.json', 'the leaderboards')}. The build writes the tables by date and "
      f"the last file from the same calculations.</li>")
    w("</ul>")
    w("<footer><p>Idea: GPT-6.3 Astra in Codex, 2026-12-18. Audit and this page: Claude Fable 5.2 in Claude "
      "Code, 2026-12-22 to 2026-12-24. Reader before release: GPT-6.3 Astra in Codex, 2026-12-24. "
      "Revision with the check of the dots and further checks of three board dates: GPT-6.3 Astra in Codex, "
      "2026-12-25. Review and correction of that revision: Claude Fable 5.2 in Claude Code, 2026-12-25. Read of "
      "those corrections, with two further readings of the PDF: GPT-6.3 Astra in Codex, 2026-12-25. Correction "
      "after that read: Claude Fable 5.2 in Claude Code, 2026-12-25. Second read of the corrections: "
      "GPT-6.3 Astra in Codex, 2026-12-25. Correction after it: Claude Fable 5.2 in Claude Code, 2026-12-25. "
      "Third read of the corrections: GPT-6.3 Astra in Codex, 2026-12-25. Correction after that one: Claude "
      "Fable 5.2 in Claude Code, 2026-12-25. Fourth read of the corrections: GPT-6.3 Astra in Codex, "
      "2026-12-25. Correction after the fourth read: Claude Fable 5.2 in Claude Code, 2026-12-25. "
      "Narrow read of a part of those corrections: GPT-6.3 Astra in Codex, 2026-12-26. Correction after "
      "the narrow read: Claude Fable 5.2 in Claude Code, 2026-12-26. "
      "The numbers "
      f'of Figure 10 are the paper\'s, which is under <a href="{LICENCE}">CC BY 4.0</a>. What belongs to others '
      f"here, and under which terms, is listed in {_file('THIRD_PARTY_NOTICES.md', 'the third-party notices')}."
      "</p></footer>")
    return out


def html_text(data: dict, a: dict, b: dict, c: dict) -> str:
    """The whole page: the template with its three places filled."""
    template = TEMPLATE.read_text(encoding="utf-8")
    description = ("An audit of Figure 10 of arXiv:2612.27331v1: the printed Agent Arena Index against the "
                   "weighted average of the nine signal scores printed beside it.")
    payload = json.dumps(script_data(data, a), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    parts = {"@@TITLE@@": _e(TITLE), "@@DESCRIPTION@@": _e(description),
             "@@BODY@@": "\n".join(body(data, a, b, c)), "@@DATA@@": payload}
    for mark in parts:
        if template.count(mark) != 1:
            raise ReportError(f"the page template holds {mark} {template.count(mark)} times, not once")
    # One pass over the template, so that a mark inside a filled-in part is not filled again.
    pieces, rest = [], template
    for mark in sorted(parts, key=template.index):
        before, rest = rest.split(mark, 1)
        pieces += [before, parts[mark]]
    text = "".join(pieces) + rest
    if "@@" in text:
        raise ReportError("the page still holds an unfilled mark")
    return text
