"""Tests of the reader page (`index.html`).

    py -3.13 -I -B -m pytest tests -q -p no:cacheprovider

The page is built here from the modules under test, so a changed copy of
`src/` gives a changed page. Its tables are read back from the HTML and
compared, header and rows in order, with values worked out here. Its script is
run under Node (`tests/page_harness.js`) and what it shows is compared with
exact fractions; those tests are skipped when Node is not installed.

The report is written here in the same way (`rendered`), and its section on
the dots is cut out of that whole report (`section41`), so a section that is
written but left out of the report is seen. No test reads a
sentence of the report or of the page from the stored file: a stored file can
be older than the code that writes it. `test_stage_a.py` compares the stored
files with a fresh build. The README, the credits and the claim inventory are
written by hand and are read from their files.
"""
from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
from fractions import Fraction as F
from html.parser import HTMLParser
from pathlib import Path

import pytest

import build
import keyed
import page
import figure8
import report
import source
import statements

from conftest import ROOT, SRC
from guards import calls, clause, require_clauses, slug, stop_clauses, stops
from page_changes import SCRIPT_CHANGES

HARNESS = Path(__file__).with_name("page_harness.js")
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="Node is not installed; the page's script is not run")

# The nine weights in thousandths, in the order of the columns of Figure 10, typed here.
WEIGHTS = (("Task Completion", 1000), ("User Satisfaction", 1000), ("Steerability", 1000),
           ("Write and manage", 170), ("Execute", 60), ("Build and test", 100),
           ("Process control", 35), ("Web retrieval", 75), ("Read efficiency", 60))
INDEX = "Agent Arena Index"
MINUS = "\u2212"

LEAD = ("In short. The paper describes its headline score, the Agent Arena Index, as a weighted average of nine "
        "signal scores, each a score for one part of how an agent performs, and it gives the weights. Its "
        "Figure 10 prints the index and the nine scores for 20 models. In each of the 20 rows the printed index "
        "is higher than the weighted average of the nine scores printed beside it, by 2.00 to 3.15 points. If "
        "every printed number is the nearest whole number to an exact value, the difference can be at most 1. "
        "Rounding down or up keeps it below 2. Adding one number between 2.15 and 3.00 to every weighted average "
        "lets all 20 rows pass the test on whole-number labels. A multiplier or different tool weights can pass "
        "it too. The dots in Figure 8 put a tighter limit on changing weights alone if their positions are "
        "accurate enough; how tight depends on how the signal scores were rounded. A shift common to all rows "
        "changes no model's rank, and the estimates behind the scores were not tested here.")


# --------------------------------------------------------------------------
# Reading the page back
# --------------------------------------------------------------------------

class Read(HTMLParser):
    """Tables by id (caption, header rows, body rows), ids, links and the text a reader sees."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables: dict[str, dict] = {}
        self.ids: list[str] = []
        self.links: list[str] = []
        self.by_id: dict[str, str] = {}
        self.words: list[str] = []
        self._table = self._part = self._row = self._cell = None
        self._hidden = 0
        self._open: list[tuple[str, str | None]] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style"):
            self._hidden += 1
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "a" and "href" in a:
            self.links.append(a["href"])
        if tag not in ("meta", "input", "br", "link"):
            self._open.append((tag, a.get("id")))
            if a.get("id"):
                self.by_id[a["id"]] = ""
        if tag == "table":
            self._table = self.tables[a["id"]] = {"caption": "", "head": [], "body": []}
        elif tag in ("thead", "tbody"):
            self._part = "head" if tag == "thead" else "body"
        elif tag == "tr" and self._table is not None:
            self._row = []
            self._table[self._part].append(self._row)
        elif tag in ("td", "th") and self._row is not None:
            self._cell = len(self._row)
            self._row.append("")
        elif tag == "caption":
            self._part = "caption"

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._hidden -= 1
        if self._open and self._open[-1][0] == tag:
            self._open.pop()
        if tag == "table":
            self._table = self._part = None
        elif tag == "tr":
            self._row = None
        elif tag in ("td", "th"):
            self._cell = None
        elif tag == "caption":
            self._part = None

    def handle_data(self, data):
        if self._hidden:
            return
        self.words.append(data)
        for _, ident in self._open:
            if ident:
                self.by_id[ident] += data
        if self._table is not None and self._part == "caption":
            self._table["caption"] += data
        elif self._row is not None and self._cell is not None:
            self._row[self._cell] += data

    @property
    def text(self) -> str:
        return " ".join(" ".join(self.words).split())


def tidy(text: str) -> str:
    return " ".join(text.split())


@pytest.fixture(scope="module")
def text(data, results, released, boards) -> str:
    return page.html_text(data, results, released, boards)


@pytest.fixture(scope="module")
def read(text) -> Read:
    reader = Read()
    reader.feed(text)
    return reader


@pytest.fixture(scope="module")
def rendered(data, results, released, boards) -> str:
    """The full report as the modules under test write it, on one line."""
    return tidy(report.markdown(data, results, statements.check(data), released, boards))


HEADING41 = "### 4.1. What the dots in Figure 8 add (post hoc)"


def cut41(rendered: str) -> str:
    """§4.1 as it stands in the whole report: from its heading to the heading of §5."""
    assert rendered.count(HEADING41) == 1
    start = rendered.index(HEADING41)
    return rendered[start:rendered.index(" ## 5. Two controls", start)]


@pytest.fixture(scope="module")
def section41(rendered) -> str:
    return cut41(rendered)


@pytest.fixture(scope="module")
def stage_c_file(boards) -> dict:
    """The same board calculations as the two tables by date, as the build writes them to JSON."""
    return json.loads(report.stage_c_json(boards))["stage_c"]


def hand_written(name: str) -> str:
    return tidy((ROOT / name).read_text(encoding="utf-8"))


def up(x, places: int) -> str:
    """Rounded up, worked out here: the smallest number with this many decimals that is not below x."""
    scale = 10 ** places
    whole = -((-F(x) * scale) // 1)
    return f"{whole // scale}.{whole % scale:0{places}d}"


def gap(row: dict) -> F:
    cells = row["cells"]
    return F(cells[INDEX][0]) - F(sum(w * cells[name][0] for name, w in WEIGHTS), sum(w for _, w in WEIGHTS))


def fits(row: dict, hundredths: int) -> bool:
    return abs(gap(row) - F(hundredths, 100)) <= 1


def two(x) -> str:
    return f"{float(x):.2f}"


def signed(x, places: int = 2) -> str:
    return f"{float(x):+.{places}f}".replace("-", MINUS)


def shown(hundredths: int) -> str:
    return f"{hundredths // 100}.{hundredths % 100:02d}"


def status(rows: list[dict], hundredths: int) -> str:
    count = sum(1 for row in rows if fits(row, hundredths))
    start = "With no constant, " if hundredths == 0 else f"With a constant of {shown(hundredths)}, "
    return f"{start}{count} of {len(rows)} rows fit."


# --------------------------------------------------------------------------
# The page as text
# --------------------------------------------------------------------------

def test_the_build_names_the_page_among_its_outputs(monkeypatch):
    assert "index.html" in build.OUTPUTS
    monkeypatch.setattr(build, "OUTPUTS", tuple(name for name in build.OUTPUTS if name != "index.html"))
    with pytest.raises(report.ReportError, match="not the files it names"):
        build.render()


def test_headline_wording_is_pinned(read):
    assert tidy(read.by_id["lead"]) == LEAD


CHART_ROW = (r'<div class="error-row"><span>([^<]+)</span><strong>([\d.]+)</strong>'
             r'<span class="track" aria-hidden="true" style="--limit:([\d.]+)%">'
             r'<span style="width:([\d.]+)%"></span></span></div>')
TOLERANCES = ("| Weights allowed to vary | Smallest worst error | Dot tolerance that is enough, after signal rounding | "
              "|---|---:|---:| "
              "| Six tools sharing 1/7, each main signal fixed at 2/7 | 0.795416 | 0.295416 | "
              "| All nine | 0.625281 | 0.125282 |")
BY_ROUNDING = ("| Signals rounded | Six tool weights: dot tolerance that is enough | All nine: dot tolerance that is "
               "enough | |---|---:|---:| "
               "| To nearest | 0.295416 | 0.125282 | | Down | 0.143458 | 0.011307 | | Up | 0.564958 | 0.239637 |")


def test_the_report_holds_the_section_on_the_dots_once(rendered, results):
    """What `_figure8` writes stands in the report, once, and says how the models of Figure 7a were found."""
    section41 = cut41(rendered)
    assert section41 == tidy(" ".join(report._figure8(results["figure8_plot"])))
    assert rendered.count("What the dots in Figure 8 add") == 1
    assert ("For each row of Figure 11 the build looks among the 73 drawn models for one whose three heights, "
            "weighted 0.5, 0.25 and 0.25 as the paper states, give the row's dot to within 0.0001 point. The signal "
            "labels are not used in this search.") in section41
    assert "The signal labels are used in this search" not in rendered


def test_figure8_visual_and_report(read, text, results, section41):
    p = results["figure8_plot"]
    # Each row of the chart: its label, the amount printed beside it and the length of its bar belong together.
    rows = re.findall(CHART_ROW, text)
    assert text.count('class="error-row"') == len(rows) == 2
    assert [(label, amount) for label, amount, _, _ in rows] == [
        ("Vary the six tool weights, keeping their total", "0.795416"), ("Vary all nine weights", "0.625281")]
    for (_, amount, limit, width), key in zip(rows, ("six", "nine"), strict=True):
        assert F(limit) == 60                                               # the dashed line, on the scale from 0 to 1
        assert abs(F(amount) - p[key]["minimax"]) <= F(1, 2 * 10 ** 6)      # the amount is this row's minimum
        assert abs(F(width) / 100 - p[key]["minimax"]) < F(1, 1000000)      # and so is the length of its bar
    # The allowance, in the sentence that derives it and in the note under the chart.
    # (The reader of the page puts a space after the bold words.)
    assert ("Suppose each dot is accurate to 0.10 point . If the nine signals were rounded to the nearest integer, "
            "their weighted average can move by up to 0.50 point. That allows a difference of 0.60 point between the "
            "weighted labels and a dot.") in read.text
    assert ("The dashed line marks the assumed limit of 0.60. The scale runs from 0 to 1. The two values are rounded "
            "to six decimals.") in read.text
    assert "Even the best nine weights miss the limit by about 0.025281 point." in read.text
    assert (p["plot_allowance"], p["total_allowance"]) == (F(1, 10), F(3, 5))
    report_text = section41
    assert ("Allowing a further **0.10 point per dot** gives a total allowance of **0.60 point**. The tolerance on "
            "the drawing is an assumption.") in report_text
    assert "Even the best set of nine weights leaves about 0.025281 point beyond the allowance." in report_text
    # The two tables of the report, each with its headings and its rows in order.
    assert TOLERANCES in report_text and BY_ROUNDING in report_text
    # The README gives the two minima with the weights that each belongs to, and the allowance they miss.
    readme = hand_written("README.md")
    assert ("Suppose that each dot is accurate to **0.10 point** and that each signal was rounded to the nearest "
            "integer. The weighted average of the nine labels can then differ from the dot by at most **0.60 "
            "point**. With no addition or multiplier, the smallest possible worst error across the 20 rows is "
            "0.795416 point when varying the six tool weights within their combined share, or 0.625281 when varying "
            "all nine weights as nonnegative shares summing to one") in readme
    assert (f"{float(p['six']['minimax']):.6f}", f"{float(p['nine']['minimax']):.6f}") == ("0.795416", "0.625281")
    assert "The whole-number labels alone permit all three explanations." in read.text
    assert "74 of 75 models. The exception is MiniMax-M4" in read.text
    assert "five-signal average including Tool Hallucination" in read.text
    assert "added after the original checks" in read.text.lower()
    assert "post hoc" in report_text
    for surface in (read.text, report_text, tidy((ROOT / "README.md").read_text(encoding="utf-8"))):
        assert "the dots replace the whole-number index labels as targets" in surface
    inventory = (ROOT / "CLAIM_INVENTORY.md").read_text(encoding="utf-8")
    assert "could not be checked on the published boards" in inventory
    assert "could not be checked beyond print" not in inventory


def _p(*path, value):
    """A change of the Figure 8 results: the entry at this path gets this value."""
    def change(p):
        x = p
        for key in path[:-1]:
            x = x[key]
        x[path[-1]] = value
    return change


def _both(*changes):
    def change(p):
        for one in changes:
            one(p)
    return change


def _closed(*path):
    """A range whose two ends are the same number: nothing lies strictly inside."""
    def change(p):
        x = p
        for key in path[:-1]:
            x = x[key]
        x[path[-1]] = (x[path[-1]][1], x[path[-1]][1])
    return change


def _six_no_worse_than_nine(p):
    p["six"]["minimax"] = p["nine"]["minimax"]


def _nineteen_rows(p):
    """Nineteen rows throughout, so that only the number itself is at stake."""
    p["n"] = p["figure7a_rounded_matches"] = 19
    p["other_rounding"]["down"]["nine"]["rows_with_index_label"] = 19
    p["figure7a_heights"]["unmatched"] = p["figure7a_heights"]["unmatched"][:2]


def _a_fourth_panel(p):
    p["panels_with_bars"]["Figure 6b"] = dict(p["panels_with_bars"]["Figure 1a"])


def _a_model_for_every_row(p):
    seen = p["figure7a_heights"]
    seen["matched"], seen["unmatched"], seen["values"] = list(range(1, 21)), [], 60


def _a_row_unaccounted_for(p):
    p["figure7a_heights"]["unmatched"] = p["figure7a_heights"]["unmatched"][:2]


def _no_model_found(p):
    p["figure7a_heights"]["matched"], p["figure7a_heights"]["values"] = [], 0


def _out_of_reach_in_the_returned_set_only(key):
    """The rows stay out of reach of the weights returned, but no longer of every best set."""
    def change(p):
        assert p[key]["label_out_of_reach"]
        for row in p[key]["label_out_of_reach"]:
            row["in_every_best_set"] = False
    return change


HALF = F(1, 2)
# What `_both_sides` asks of a spread, one failing value for each of its four conditions.
ONE_SIDE = (("min_at_minus_half", "min", -HALF), ("min_at_zero", "min", F(0)),
            ("max_at_zero", "max", F(0)), ("max_at_half", "max", HALF))


def _spreads(key, spreads):
    """Four cases for each spread that a safeguard asks to lie on both sides of zero and within half a point."""
    return [(key, number, f"{label}_{name}", _p(*path, end, value=value))
            for number, label, path in spreads for name, end, value in ONE_SIDE]


R_BOUND = "the Figure 8 sensitivity check rules out weights alone under the stated assumptions"
R_GRID = "Figure 7a carries the dots of Figure 8 rounded to two decimals"
R_BARS = "the highest bars of Figures 1a and 6a stand where Figure 8 has its dots"
R_FITS = "of the other ways of rounding only nine free weights with signals rounded down fit the dots"
R_STRICT = "under rounding down or up each of the four thresholds has to be exceeded"
R_LABELS = "the nine weights that fit under rounding down leave room for every printed index"
R_SIX = "the best six tool weights leave less than one point in every row"
R_RANGES = "an addition and a multiplier exist under rounding down and under rounding up"
R_SIDES = "the drawn dots and half-widths lie on both sides of their labels and within half a point"
R_CONTROL = "the control lies within half a point and excludes signals all rounded down and all rounded up"
R_REACH = "no best set of weights under rounding to nearest gives every printed index"
CONTROL = ("figure11", "dot_minus_weighted_labels")
R_HEIGHTS = "the weighted heights of Figure 7a give the dots of Figure 11 for most of its rows"
R_HEIGHT_SIDES = "the heights of Figure 7a lie on both sides of the labels of Figure 12 and within half a point"
BARS = ("panels_with_bars",)
DOWN, UP = ("other_rounding", "down"), ("other_rounding", "up")
SEEN = ("figure7a_heights",)

# (the message of the safeguard, the number of the condition, a name, the change that makes that one condition fail)
REPORT_PLOT_CASES = [
    (R_BOUND, 1, "nineteen_rows", _nineteen_rows),
    (R_BOUND, 2, "a_rank_range_differs", _p("rank_mismatches", value=[3])),
    (R_BOUND, 3, "control_half_a_point_off", _p("max_alignment_error", value=HALF)),
    (R_BOUND, 4, "another_allowance", _both(_p("plot_allowance", value=F(1, 20)), _p("total_allowance", value=F(11, 20)))),
    (R_BOUND, 5, "total_is_not_half_plus_allowance", _p("total_allowance", value=F(59, 100))),
    (R_BOUND, 6, "six_no_worse_than_nine", _six_no_worse_than_nine),
    (R_BOUND, 7, "nine_on_the_allowance", _p("nine", "minimax", value=F(3, 5))),
    (R_BOUND, 8, "six_said_to_fit", _p("six", "fits", value=True)),
    (R_BOUND, 9, "nine_said_to_fit", _p("nine", "fits", value=True)),
    (R_BOUND, 10, "no_addition", _closed("shift")),
    (R_BOUND, 11, "no_multiplier", _closed("ratio")),
    (R_GRID, 1, "nineteen_matches", _p("figure7a_rounded_matches", value=19)),
    (R_GRID, 2, "off_the_grid", _p("figure7a_grid_error", value=figure8.GRID_ERROR)),
    (R_GRID, 3, "a_hundredth_from_the_dots", _p("max_figure7a_error", value=F(1, 100))),
    (R_BARS, 1, "a_fourth_panel", _a_fourth_panel),
    (R_BARS, 2, "figure_1a_apart", _p(*BARS, "Figure 1a", "max_difference", value=figure8.DRAWN)),
    (R_BARS, 3, "figure_6a_by_cost_apart", _p(*BARS, "Figure 6a, by cost", "max_difference", value=figure8.DRAWN)),
    (R_BARS, 4, "figure_6a_by_time_apart", _p(*BARS, "Figure 6a, by time", "max_difference", value=figure8.DRAWN)),
    (R_BARS, 5, "panels_of_6a_with_different_counts", _p(*BARS, "Figure 6a, by cost", "bars", value=66)),
    (R_BARS, 6, "panels_of_6a_on_different_pages", _p(*BARS, "Figure 6a, by cost", "page", value=12)),
    (R_FITS, 1, "down_six_fits", _p(*DOWN, "six", "fits", value=True)),
    (R_FITS, 2, "down_nine_does_not_fit", _p(*DOWN, "nine", "fits", value=False)),
    (R_FITS, 3, "up_six_fits", _p(*UP, "six", "fits", value=True)),
    (R_FITS, 4, "up_nine_fits", _p(*UP, "nine", "fits", value=True)),
    (R_STRICT, 1, "down_six_reached", _p(*DOWN, "six", "tolerance_must_exceed_it", value=False)),
    (R_STRICT, 2, "down_nine_reached", _p(*DOWN, "nine", "tolerance_must_exceed_it", value=False)),
    (R_STRICT, 3, "up_six_reached", _p(*UP, "six", "tolerance_must_exceed_it", value=False)),
    (R_STRICT, 4, "up_nine_reached", _p(*UP, "nine", "tolerance_must_exceed_it", value=False)),
    (R_STRICT, 5, "nearest_six_not_reached", _p("six", "tolerance_must_exceed_it", value=True)),
    (R_STRICT, 6, "nearest_nine_not_reached", _p("nine", "tolerance_must_exceed_it", value=True)),
    (R_LABELS, 1, "one_row_without_room", _p(*DOWN, "nine", "rows_with_index_label", value=19)),
    (R_SIX, 1, "a_full_point", _p("six", "minimax", value=F(1))),
    (R_RANGES, 1, "no_addition_rounded_down", _closed(*DOWN, "shift")),
    (R_RANGES, 2, "no_multiplier_rounded_down", _closed(*DOWN, "ratio")),
    (R_RANGES, 3, "no_addition_rounded_up", _closed(*UP, "shift")),
    (R_RANGES, 4, "no_multiplier_rounded_up", _closed(*UP, "ratio")),
    *_spreads(R_SIDES, ((1, "dots_of_figure_8", ("dot_minus_label",)),
                        (2, "half_widths_of_figure_8", ("half_width_minus_label",)),
                        (3, "dots_of_figure_11", ("figure11", "dot_minus_label")),
                        (4, "half_widths_of_figure_11", ("figure11", "half_width_minus_label")))),
    (R_CONTROL, 1, "lowest_half_a_point_off", _p(*CONTROL, "min", value=-HALF)),
    (R_CONTROL, 2, "lowest_within_the_allowance", _p(*CONTROL, "min", value=F(-1, 10))),
    (R_CONTROL, 3, "highest_within_the_allowance", _p(*CONTROL, "max", value=F(1, 10))),
    (R_CONTROL, 4, "highest_half_a_point_off", _p(*CONTROL, "max", value=HALF)),
    (R_REACH, 1, "six_only_in_the_set_returned", _out_of_reach_in_the_returned_set_only("six")),
    (R_REACH, 2, "nine_only_in_the_set_returned", _out_of_reach_in_the_returned_set_only("nine")),
    (R_HEIGHTS, 1, "a_model_for_every_row", _a_model_for_every_row),
    (R_HEIGHTS, 2, "a_row_unaccounted_for", _a_row_unaccounted_for),
    (R_HEIGHTS, 3, "another_number_of_heights", _p(*SEEN, "values", value=50)),
    (R_HEIGHTS, 4, "none_in_figure_8", _p(*SEEN, "in_figure8", value=0)),
    (R_HEIGHTS, 5, "more_in_figure_8_than_found", _p(*SEEN, "in_figure8", value=18)),
    (R_HEIGHTS, 6, "weighted_heights_away_from_the_dot", _p(*SEEN, "max_weighted_error", value=figure8.DRAWN / 10)),
    *_spreads(R_HEIGHT_SIDES, ((1, "heights", (*SEEN, "height_minus_label")),)),
    (R_HEIGHT_SIDES, 2, "every_row_allowed_rounded_down", _p(*SEEN, "rows_allowed", "down", value=17)),
    (R_HEIGHT_SIDES, 3, "every_row_allowed_rounded_up", _p(*SEEN, "rows_allowed", "up", value=17)),
]


def _ids(cases):
    return [f"{slug(key)}-{clause(number)}{name}" for key, number, name, _ in cases]


def test_every_condition_of_the_figure8_section_has_a_case():
    """Every condition that a safeguard of the section joins with `and`, in the report and on the page."""
    for name, function, cases in (("report.py", "_figure8", REPORT_PLOT_CASES),
                                  ("page.py", "_plot_section", PAGE_PLOT_CASES)):
        in_source = {(key, number) for key, number, _, _ in require_clauses(SRC / name, function)}
        assert in_source == {(key, number) for key, number, _, _ in cases}, name
        keys = {key for key, _ in in_source}
        assert len({slug(key) for key in keys}) == len(keys), name
        assert len(set(_ids(cases))) == len(cases), name


@pytest.mark.parametrize("key, number, name, change", REPORT_PLOT_CASES, ids=_ids(REPORT_PLOT_CASES))
def test_figure8_report_stops_on_a_changed_conclusion(key, number, name, change, results):
    changed = copy.deepcopy(results["figure8_plot"])
    assert report._figure8(changed)          # unchanged, the section is written
    change(changed)
    with pytest.raises(report.ReportError, match=re.escape(key)):
        report._figure8(changed)


P_BOUND = "changing weights alone exceeds the assumed allowance of the plot check"
P_GRID = "the highest positions of Figure 7a are the dots of the page rounded to two decimals"
P_BARS = "the highest bars of Figures 1a and 6a stand at the dots of the page"
P_FITS = "with signals rounded down or up only nine free weights rounded down fit the dots of the page"
P_RANGES = "an addition and a multiplier exist on the page under rounding down and under rounding up"
P_SIDES = "the drawn index values of the page lie on both sides of their labels and within half a point"
P_HEIGHTS = "the heights of Figure 7a on the page lie on both sides of the labels of Figure 12 and within half a point"
P_CLOSE = "the weighted heights of Figure 7a on the page lie close to the dots of Figure 11"
P_REACH = "one printed index of the page is out of reach of every best set of weights"

PAGE_PLOT_CASES = [
    (P_BOUND, 1, "six_at_the_end_of_the_scale", _p("six", "minimax", value=F(1))),
    (P_BOUND, 2, "six_no_worse_than_nine", _six_no_worse_than_nine),
    (P_BOUND, 3, "nine_on_the_allowance", _p("nine", "minimax", value=F(3, 5))),
    (P_BOUND, 4, "total_is_not_half_plus_allowance", _p("total_allowance", value=F(59, 100))),
    (P_BOUND, 5, "no_addition", _closed("shift")),
    (P_BOUND, 6, "no_multiplier", _closed("ratio")),
    (P_GRID, 1, "nineteen_matches", _p("figure7a_rounded_matches", value=19)),
    (P_GRID, 2, "off_the_grid", _p("figure7a_grid_error", value=figure8.GRID_ERROR)),
    (P_BARS, 1, "a_fourth_panel", _a_fourth_panel),
    (P_BARS, 2, "figure_6a_by_time_apart", _p(*BARS, "Figure 6a, by time", "max_difference", value=figure8.DRAWN)),
    (P_FITS, 1, "down_six_fits", _p(*DOWN, "six", "fits", value=True)),
    (P_FITS, 2, "down_nine_does_not_fit", _p(*DOWN, "nine", "fits", value=False)),
    (P_FITS, 3, "up_six_fits", _p(*UP, "six", "fits", value=True)),
    (P_FITS, 4, "up_nine_fits", _p(*UP, "nine", "fits", value=True)),
    (P_RANGES, 1, "no_addition_rounded_down", _closed(*DOWN, "shift")),
    (P_RANGES, 2, "no_multiplier_rounded_down", _closed(*DOWN, "ratio")),
    (P_RANGES, 3, "no_addition_rounded_up", _closed(*UP, "shift")),
    (P_RANGES, 4, "no_multiplier_rounded_up", _closed(*UP, "ratio")),
    *_spreads(P_SIDES, ((1, "dots_of_figure_8", ("dot_minus_label",)),
                        (2, "half_widths_of_figure_8", ("half_width_minus_label",)),
                        (3, "dots_of_figure_11", ("figure11", "dot_minus_label")),
                        (4, "half_widths_of_figure_11", ("figure11", "half_width_minus_label")))),
    (P_HEIGHTS, 1, "no_model_found", _no_model_found),
    (P_HEIGHTS, 2, "another_number_of_heights", _p(*SEEN, "values", value=50)),
    *_spreads(P_HEIGHTS, ((3, "heights", (*SEEN, "height_minus_label")),)),
    (P_CLOSE, 1, "weighted_heights_away_from_the_dot", _p(*SEEN, "max_weighted_error", value=figure8.DRAWN / 10)),
    # Row 19 stays out of reach with nine weights; with six it is so only in the set returned.
    (P_REACH, 1, "no_row_common_to_both", _out_of_reach_in_the_returned_set_only("six")),
]


@pytest.mark.parametrize("key, number, name, change", PAGE_PLOT_CASES, ids=_ids(PAGE_PLOT_CASES))
def test_page_plot_section_stops_on_a_changed_conclusion(key, number, name, change, results):
    a = {"figure8_plot": copy.deepcopy(results["figure8_plot"])}
    assert page._plot_section(a, 20)         # unchanged, the section is written
    change(a["figure8_plot"])
    with pytest.raises(page.ReportError, match=re.escape(key)):
        page._plot_section(a, 20)


def _passing_case(words: str, number: str) -> bool:
    """A short text gives the one case that fits whole: the direction, nine free shares, the number, the conclusion."""
    return re.search(r"If all nine(?: signals)? were rounded down, " + re.escape(number) + r" point per dot would be "
                     r"enough for nine free shares, (?:so this check would not exclude them|which are then not "
                     r"excluded)", words) is not None


def test_figure8_other_rounding_in_all_three_texts(read, results, section41):
    """Each text gives the tolerances it prints with their own way of rounding and their own set of weights."""
    p = results["figure8_plot"]
    exact = {("nearest", "six"): p["six"], ("nearest", "nine"): p["nine"],
             **{(way, key): p["other_rounding"][way][key] for way in ("down", "up") for key in ("six", "nine")}}
    enough = {case: up(fit["excess_over_rounding"], 6) for case, fit in exact.items()}
    assert enough == {("nearest", "six"): "0.295416", ("nearest", "nine"): "0.125282",
                      ("down", "six"): "0.143458", ("down", "nine"): "0.011307",
                      ("up", "six"): "0.564958", ("up", "nine"): "0.239637"}
    for case, fit in exact.items():
        # Rounded up, so that the printed tolerance is enough; where the threshold itself is not, strictly above it.
        assert fit["excess_over_rounding"] <= F(enough[case]) < fit["excess_over_rounding"] + F(1, 10 ** 6), case
        assert fit["tolerance_must_exceed_it"] == (case[0] != "nearest"), case
        assert case[0] == "nearest" or F(enough[case]) > fit["excess_over_rounding"], case
    report_text = section41
    readme, inventory = hand_written("README.md"), hand_written("CLAIM_INVENTORY.md")
    # The report: a table of the two sets of weights and one by way of rounding, each with its headings,
    # and what is said of their entries.
    assert TOLERANCES in report_text and BY_ROUNDING in report_text
    for sentence in (
            "Under rounding down or up the tolerance has to be larger than the exact threshold: a score rounded down "
            "never reaches its label plus one, a score rounded up never reaches its label minus one, and in each of "
            "these 4 calculations every best set of weights has a row at that end.",
            "The weights behind these two tolerances do not give every printed index. A best set of weights is one "
            "that reaches the smallest worst error; there may be more than one. In some rows every best set leaves "
            "the weighted labels more than one point from the printed index, and rounding to the nearest whole "
            "number accounts for at most half a point in the weighted mean and half a point in the index. With six "
            "tool weights this holds for row 19 (weighted labels about 1198.78, printed index 1200). With all nine "
            "it holds for row 9 (weighted labels about 1266.01, printed index 1265), row 12 (weighted labels about "
            "1234.91, printed index 1236) and row 19 (weighted labels about 1198.95, printed index 1200). To fit "
            "the printed indexes too, the weights would have to be chosen again, and that added requirement cannot "
            "reduce the tolerance that is needed.",
            "With 0.10 point per dot, changing weights alone fails in 5 of these 6 cases. It fits in the other: nine "
            "free weights with the signals rounded down, where 0.011307 point per dot is enough.",
            "the same nine weights also leave room in all 20 rows for an exact index within half a point of the "
            "printed index",
            "The six tool weights fail in each of the three cases. In these cases all nine signals are rounded the "
            "same way. If the way differed from row to row, six tool weights could fit the dots: with the best six "
            "under rounding to nearest, the weighted labels lie less than one point from the dot in every row (at "
            "most 0.795416)",
            "Repeating the two worst-error calculations under each reading, with all nine signals rounded the same way",
            "for each lower bound, the combination of rows that proves it"):
        assert sentence in report_text, sentence
    # The page: each amount with its case.
    for sentence in (
            "For the nine weights, 0.125282 point of uncertainty per dot would be enough to fit the dots alone. "
            "Neither kind of weights, the six tool weights or all nine, gives every printed index when chosen to fit "
            "the dots best: the weighted labels of row 19 then lie more than one point from the printed index. "
            "Weights that also had to give the printed indexes could not do with a smaller tolerance.",
            "If all nine were rounded down, 0.011307 point per dot would be enough for the best nine weights, so this "
            "check would not exclude them. If all nine were rounded up, the best nine weights would need more than "
            "0.23 point per dot. The six tool weights fail in all three cases: they would need more than 0.29 point "
            "per dot if the signals were rounded to nearest, more than 0.14 if all nine were rounded down and more "
            "than 0.56 if all nine were rounded up."):
        assert sentence in read.text, sentence
    # “More than”: each of these four numbers lies below its exact threshold, by less than a hundredth,
    # and each threshold lies above the assumed tenth of a point.
    for case, said in ((("up", "nine"), "0.23"), (("nearest", "six"), "0.29"), (("down", "six"), "0.14"),
                       (("up", "six"), "0.56")):
        threshold = exact[case]["excess_over_rounding"]
        assert F(said) < threshold < F(said) + F(1, 100) and threshold > p["plot_allowance"], case
        assert not exact[case]["fits"], case
    # The README and the inventory give one of the amounts, with its direction, its weights and its conclusion.
    for name, words in (("README", readme), ("inventory", inventory)):
        assert _passing_case(words, enough["down", "nine"]), name
        # The check sees a text that attaches the amount to rounding up, or that gives the amount of that case.
        assert not _passing_case(words.replace("were rounded down", "were rounded up"), enough["down", "nine"]), name
        assert not _passing_case(words.replace(enough["down", "nine"], enough["up", "nine"]), enough["down", "nine"]), name
        assert not _passing_case(words.replace("nine free shares", "six tool weights"), enough["down", "nine"]), name
        assert words.count(enough["down", "nine"]) == 1, name
        for other in ("0.143457", "0.143458", "0.564958", "0.239636", "0.239637", "0.125281", "0.125282", "0.295416"):
            assert other not in words, (name, other)
        assert "whether the nine signals were all rounded to nearest, all down or all up" in words, name
        assert "three ways of rounding" not in words, name
    assert "misses by 0.625281 point in the worst row, more than the 0.60 allowed" in inventory
    assert "The paper does not say how the signal scores were rounded" in read.text
    assert "The paper does not say how the signals were rounded" in readme
    assert "The paper does not say how the printed scores were rounded" in report_text
    # No text calls a threshold that has to be exceeded a minimum, or says what the labels were rounded from.
    for name, words in (("page", read.text), ("report", report_text), ("README", readme), ("inventory", inventory)):
        for gone in ("minimum dot tolerance", "would need only about", "If the dots show the scores",
                     "would need an added number as well", "The result for the six tool weights does not",
                     "the same two fits", "dual certificates", "has no finer drawing", "The PDF shows",
                     "Requiring the same weights", "at the same time could require more",
                     "a row that decides the result lies at that end"):
            assert gone not in words, (name, gone)


def test_a_number_that_must_not_be_reached_is_printed_past_it(results):
    """A threshold that has to be exceeded, a “more than” and an excluded end of a range, when they have no further digits."""
    from wording import _above, _below, _down, _listed, _up
    assert (_up(F(1, 4), 6), _above(F(1, 4), 6)) == ("0.250000", "0.250001")
    assert (_down(F(1, 4), 2), _below(F(1, 4), 2)) == ("0.25", "0.24")
    assert (_up(F(11, 1000), 4), _above(F(11, 1000), 4)) == ("0.0110", "0.0111")
    assert (_down(F(1001, 1000), 6), _below(F(1001, 1000), 6)) == ("1.001000", "1.000999")
    # A number with further digits is printed alike by both.
    assert _above(F("0.0113069"), 6) == _up(F("0.0113069"), 6) == "0.011307"
    assert _below(F("0.2396"), 2) == _down(F("0.2396"), 2) == "0.23"
    assert [_listed(x) for x in ([], ["8"], ["8", "13"], ["8", "13", "16"])] == ["", "8", "8 and 13", "8, 13 and 16"]
    # Made-up results in which four of the printed numbers have no further digits.
    p = copy.deepcopy(results["figure8_plot"])
    down, up_ = p["other_rounding"]["down"], p["other_rounding"]["up"]
    assert down["nine"]["tolerance_must_exceed_it"] and not p["nine"]["tolerance_must_exceed_it"]
    down["nine"]["excess_over_rounding"] = F(11307, 10 ** 6)       # must be exceeded
    p["nine"]["excess_over_rounding"] = F(125282, 10 ** 6)         # is itself enough
    p["six"]["excess_over_rounding"] = F(29, 100)                  # “more than” on the page
    # All twelve ends of the ranges. Rounded down the two lower ends do not fit, rounded up the two upper
    # ends; to nearest all four fit.
    down["shift"], down["ratio"] = (F("1.7835"), F("2.2404")), (F("1.001478"), F("1.001728"))
    up_["shift"], up_["ratio"] = (F("2.7835"), F("3.2404")), (F("1.002308"), F("1.002420"))
    p["shift"], p["ratio"] = (F("2.2835"), F("2.7404")), (F("1.001893"), F("1.002074"))
    report_text = tidy(" ".join(report._figure8(p)))
    assert "| Down | 0.143458 | 0.011308 |" in report_text and "| To nearest | 0.290000 | 0.125282 |" in report_text
    assert "where 0.011308 point per dot is enough" in report_text
    assert ("an addition between about 2.2835 and 2.7404 points fits every row. A multiplier, considered separately, "
            "fits between about 1.001893 and 1.002074. Had all nine signals been rounded down, the addition would lie "
            "between about 1.7836 and 2.2404 and the multiplier between about 1.001479 and 1.001728. Had they been "
            "rounded up, the addition would lie between about 2.7835 and 3.2403 and the multiplier between about "
            "1.002308 and 1.002419. All twelve ends") in report_text
    # A minimum below half a point needs no tolerance: none below zero is printed.
    below = copy.deepcopy(p)
    below["other_rounding"]["down"]["nine"].update(excess_over_rounding=F(-3, 10), tolerance_must_exceed_it=False)
    with pytest.raises(report.ReportError, match="each of the four thresholds has to be exceeded"):
        report._figure8(below)                                     # the report of this paper stops: its sentence says “larger”
    shown = Read()
    shown.feed(" ".join(page._plot_section({"figure8_plot": below}, 20)))
    assert "If all nine were rounded down, 0.000000 point per dot would be enough for the best nine weights" in shown.text
    words = Read()
    words.feed(" ".join(page._plot_section({"figure8_plot": p}, 20)))
    assert "0.125282 point of uncertainty per dot would be enough to fit the dots alone" in words.text
    assert "If all nine were rounded down, 0.011308 point per dot would be enough for the best nine weights" in words.text
    assert "they would need more than 0.28 point per dot if the signals were rounded to nearest" in words.text


def test_what_the_drawings_show_about_rounding_in_all_texts(read, results, section41):
    """The index labels and the three alignment signals are the whole numbers nearest to drawn values; no finer
    numerical drawing of the nine scores was found."""
    p = results["figure8_plot"]
    seen = p["figure7a_heights"]
    found, values = len(seen["matched"]), seen["values"]
    assert (found, values, p["n"]) == (17, 51, 20)
    report_text = section41
    readme, inventory = hand_written("README.md"), hand_written("CLAIM_INVENTORY.md")
    for sentence in (
            "In Figure 8 the dot minus its index label runs from about −0.4962 to +0.3829 point, with 10 rows above "
            "zero and 10 below.",
            "So each index label is the whole number nearest to its dot.",
            "The same holds for the half-widths of Figure 8 (about −0.4695 to +0.3473) and for the dots (about "
            "−0.4927 to +0.4757) and half-widths (about −0.4957 to +0.4841) of Figure 11, which draws the Alignment "
            "Index in the same way.",
            "The drawn models carry no names.",
            "It finds exactly one model in 17 of the 20 rows, each within 0.000005 point, and in each of these rows "
            "the next nearest drawn model is at least 0.33 point away. It finds none for rows 8, 13 and 16 (GPT-5.6 "
            "Sol (Max), GPT-5.6 Terra (Max), GPT-5.6 Luna (Max)), where the nearest is at least 2.6 points away.",
            "The search asks for the stated weights with nothing added, so a match alone does not test them. Two "
            "things that the search does not use bear the matches out: in all 17 rows each of the three heights "
            "lies within half a point of the row's label in Figure 12, and for the 12 models that are also in "
            "Figure 8 the horizontal position in Figure 7a agrees with the Figure 8 dot rounded to two decimals, to "
            "within 0.00001 point.",
            "In these 17 rows the 51 heights minus their labels in Figure 12 run from about −0.4933 to +0.4597 point, "
            "23 above zero and 28 below. All three heights of a row lie at or above their labels in 2 rows and at or "
            "below them in 3.",
            "So each of these 51 labels is the whole number nearest to the drawn value. No single choice of rounding "
            "down or rounding up gives all 51 labels.",
            "For the nine signals of Figure 10 this audit found no finer drawing in the PDF; Figure 6d (p. 13) draws "
            "them for seven models, on a scale of ranks. So the drawings do not show how the nine signal labels of "
            "Figure 10 relate to their scores.",
            "the dots of Figure 11 minus the weighted labels run from about −0.3152 to +0.2573 point over all 20 "
            "rows, with 14 rows above zero and 6 below; the largest in size is 0.315209 point.",
            "Even with 0.10 point allowed per dot, the stated weighted average alone could not give these "
            "differences if all three signals had been rounded down, or all three up."):
        assert sentence in report_text, sentence
    # “At least”: the two distances are rounded down. The matches are not offered as a test of the weights.
    assert F("0.33") <= seen["next_nearest"] < F("0.34") and F("2.6") <= seen["nearest_unmatched"] < F("2.7")
    assert "thus give the dot of Figure 11" not in report_text
    # The signed ends above are rounded to four decimals and introduced by “about”.
    for spread, low, high in ((p["dot_minus_label"], "−0.4962", "+0.3829"),
                              (seen["height_minus_label"], "−0.4933", "+0.4597"),
                              (p["figure11"]["dot_minus_weighted_labels"], "−0.3152", "+0.2573")):
        assert (signed(spread["min"], 4), signed(spread["max"], 4)) == (low, high)
    shared = ("Figure 7a also draws the three signals of the Alignment Index more finely than Figure 12 prints them, "
              "without naming the models. For 17 of the 20 rows, exactly one of the 73 drawn models has three heights "
              "whose weighted average, taken with the paper's weights, lies within 0.0001 point of the row's dot in "
              "Figure 11; each of these 17 lies within 0.000005 point of it. The search assumes those weights and so "
              "does not test them. In these rows each of the 51 labels is the whole number nearest to the drawn value.")
    for name, words in (("page", read.text), ("README", readme)):
        assert "Each index label of Figure 8 is the whole number nearest to its dot" in words, name
        assert shared in words, name
        assert "where the build finds the model" not in words, name
    # A match is within a tolerance; no text calls a weighted average the dot, or a position the dot.
    weighted = [row["weighted_heights_minus_dot"] for row in seen["rows"]]
    assert len(weighted) == 17 and 0 not in weighted and max(map(abs, weighted)) < F(5, 10 ** 6)
    assert p["figure7a_positions"] == 73
    for name, words in (("page", read.text), ("README", readme), ("report", report_text), ("inventory", inventory)):
        for gone in ("is the row's dot in Figure 11", "stand in Figure 7a at their Figure 8 dot",
                     "neither the drawn values rounded down nor rounded up"):
            assert gone not in words, (name, gone)
    assert "What the drawings show about rounding. Each index label of Figure 8 is the whole number nearest" in read.text
    assert "About rounding, the drawings show this much. Each index label of Figure 8 is the whole number" in readme
    assert "The same holds in Figure 11, which draws the Alignment Index in the same way." in read.text
    assert "For the nine signal scores of Figure 10 this audit found no finer drawing in the PDF." in read.text
    assert "For the nine signals of Figure 10 this audit found no finer drawing in the PDF." in readme
    assert ("For 17 of the 20 rows exactly one of the 73 drawn models has three heights whose stated weighted mean "
            "lies within 0.0001 point of the row's dot in Figure 11, each of the 17 within 0.000005 point; the search "
            "used neither the labels of Figure 12 nor Figure 8, and it assumes the stated weights. In these 17 rows "
            "each of the 51 labels is the whole number nearest to the drawn value, and for the 12 models that are "
            "also in Figure 8 the horizontal position in Figure 7a agrees with the Figure 8 dot rounded to two "
            "decimals, to within 0.00001 point.") in inventory
    assert figure8.GRID_ERROR == F(1, 100000)
    assert figure8.DRAWN == F(1, 10000) and seen["in_figure8"] == 12
    assert seen["max_weighted_error"] <= F("0.000005")


def test_the_other_drawings_of_the_index_in_all_three_texts(read, results, section41):
    """Figures 1a, 6a and 7a carry the same twenty values as Figure 8; each text says how closely, and in which panels."""
    p = results["figure8_plot"]
    bars = p["panels_with_bars"]
    one = bars["Figure 1a"]["max_difference"]
    six_a = max(bars["Figure 6a, by cost"]["max_difference"], bars["Figure 6a, by time"]["max_difference"])
    assert (up(one, 6), up(six_a, 6), up(max(one, six_a), 5)) == ("0.000007", "0.000037", "0.00004")
    report_text = section41
    readme = hand_written("README.md")
    for sentence in (
            "Figure 7a (p. 15) has the index on its horizontal axis and draws 73 models in each of its three panels. "
            "Every horizontal position there lies within 0.00001 point of a number with two decimals.",
            "The highest 20 positions lie within the same 0.00001 point of the centres of Figure 8 rounded to two "
            "decimals, in all 20 rows.",
            "The largest difference from the centres themselves, about 0.0048 point, is therefore what rounding to "
            "two decimals leaves.",
            "Figure 1a (p. 3) and the two panels of Figure 6a (p. 13) that draw all models have the index on the "
            "vertical axis and draw each model as a dot on a vertical interval bar: 71 bars in Figure 1a and 67 in "
            "each panel of Figure 6a.",
            "Taking the middle of each bar, the 20 highest lie within 0.000007 point of the centres of Figure 8 in "
            "Figure 1a and within 0.000037 point in each panel of Figure 6a.",
            "Other drawings of the index were not read for this, among them the two panels of Figure 6a for "
            "open-weights models and the index of the best models over time in Figures 1e, 1f, 6b and 6c."):
        assert sentence in report_text, sentence
    for name, words in (("page", read.text), ("README", readme)):
        assert "rounded to two decimals, to within 0.00001 point" in words, name
        assert ("Figure 1a and the two panels of Figure 6a headed “All models” draw each model as a dot on a vertical "
                "interval bar. In each of these three panels the middles of the 20 highest bars, taken from the top, "
                "lie within 0.00004 point of the 20 dots of Figure 8.") in words, name
        assert "agree within" not in words and "agree with these centres within" not in words, name
        assert "Figures 1a and 6a draw each model" not in words and "their 20 highest bars" not in words, name
    assert sorted(bars) == ["Figure 1a", "Figure 6a, by cost", "Figure 6a, by time"]
    assert [bars[name]["bars"] for name in sorted(bars)] == [71, 67, 67]
    assert "rounded to two decimals" in report_text and "agree within" not in report_text


def test_figure8_printed_ranges_lie_inside_the_exact_ones(read, results, section41):
    """An end of a range said to fit is rounded inward, and each text says for which rounding of the signals it holds."""
    p = results["figure8_plot"]
    (lo, hi), (rlo, rhi) = p["shift"], p["ratio"]
    surfaces = {"page": read.text, "report": section41, "README": hand_written("README.md")}
    found = {}
    for name, words in surfaces.items():
        shift = re.search(r"addition \(?(?:between )?about (\d\.\d+) (?:to|and) (\d\.\d+)", words)
        ratio = re.search(r"multiplier(?:, considered separately, fits between| \()? ?about (\d\.\d+) (?:to|and) (\d\.\d+)",
                          words)
        assert shift and ratio, name
        found[name] = (*shift.groups(), *ratio.groups())
        a, b, c, d = map(F, found[name])
        assert lo <= a < lo + F(1, 10 ** 4) and hi - F(1, 10 ** 4) < b <= hi, name
        assert rlo <= c < rlo + F(1, 10 ** 6) and rhi - F(1, 10 ** 6) < d <= rhi, name
        assert "rounded inward" in words, name
    assert found["page"] == found["report"] == found["README"] == ("2.2835", "2.7404", "1.001893", "1.002074")
    # These four ends hold for signals rounded to nearest, and each text says so in the sentence that gives them.
    assert ("With the stated weights, the dots treated as exact and the nine signals taken as rounded to the nearest "
            "whole number, an addition between about 2.2835 and 2.7404 points fits every row.") in surfaces["report"]
    assert ("With the paper's weights and the nine signals taken as rounded to the nearest whole number, even taking "
            "the dots as exact leaves room for either a common addition (about 2.2835 to 2.7404 points)") in surfaces["page"]
    assert ("With the stated weights and the nine signals taken as rounded to the nearest whole number, even the dots "
            "taken as exact allow either an addition (about 2.2835 to 2.7404)") in surfaces["README"]
    for name in ("page", "README"):
        assert ("If all nine signals were rounded down or up, the two ranges would lie elsewhere, and an addition and a "
                "multiplier would each still fit.") in surfaces[name], name
    # The report gives the ranges of the two other ways as well: twelve ends, all inward.
    other = re.search(r"Had all nine signals been rounded down, the addition would lie between about (\d\.\d{4}) and "
                      r"(\d\.\d{4}) and the multiplier between about (\d\.\d{6}) and (\d\.\d{6})\. Had they been "
                      r"rounded up, the addition would lie between about (\d\.\d{4}) and (\d\.\d{4}) and the "
                      r"multiplier between about (\d\.\d{6}) and (\d\.\d{6})\. All twelve ends are rounded inward",
                      surfaces["report"])
    assert other and other.groups() == ("1.7835", "2.2404", "1.001478", "1.001728",
                                        "2.7835", "3.2404", "1.002308", "1.002420")
    printed = list(map(F, other.groups()))
    for way, numbers in (("down", printed[:4]), ("up", printed[4:])):
        exact = p["other_rounding"][way]
        for (low, high), (a, b), step in ((exact["shift"], numbers[:2], F(1, 10 ** 4)),
                                          (exact["ratio"], numbers[2:], F(1, 10 ** 6))):
            # Strictly inside: one end of each of these ranges is excluded.
            assert low < a < low + step and high - step < b < high, way


def test_the_closing_verdict_keeps_the_case_that_fits(read, rendered, results):
    """Where a text sums up the test of the dots, it names the rounding under which weights alone fail, and the case that fits."""
    p = results["figure8_plot"]
    assert p["plot_allowance"] == F(1, 10) and not p["six"]["fits"] and not p["nine"]["fits"]
    assert p["other_rounding"]["down"]["nine"]["fits"] and not p["other_rounding"]["down"]["six"]["fits"]
    assert not p["other_rounding"]["up"]["nine"]["fits"] and not p["other_rounding"]["up"]["six"]["fits"]
    readme = hand_written("README.md")
    assert ("With the dots of Figure 8 taken as accurate to 0.10 point, changing weights alone fails if the nine "
            "signals were all rounded to the nearest whole number or all rounded up. If all nine were rounded down, "
            "nine free weights can fit (§4.1). Both a common addition and a multiplier still fit.") in rendered
    assert ("Reweighting alone fails a separate test if the Figure 8 dots are accurate to 0.10 point and signals "
            "round to nearest (§4.1).") in rendered
    assert ("With the dots taken as accurate to 0.10 point, changing weights alone fails if the nine signals were "
            "all rounded to the nearest whole number or all rounded up. If all nine were rounded down, a free "
            "choice of all nine weights can fit. The published boards cover other days.") in read.text
    assert ("Reweighting alone fits the labels. With the dots taken as accurate to 0.10 point it fails if the nine "
            "signals were all rounded to the nearest whole number or all rounded up; if all nine were rounded down, "
            "nine free shares can fit.") in readme
    for name, words in (("report", rendered), ("page", read.text), ("README", readme)):
        for gone in ("exclude changing weights alone", "rules out changing weights alone under its extra assumptions",
                     "fails the additional test under the assumptions above"):
            assert gone not in words, (name, gone)


def test_readme_says_which_safeguards_the_planted_fault_check_takes_out():
    """The README counts the safeguards of the report's first module that no planted fault takes out."""
    import mutation_check
    section = {key for key, _, _, _ in require_clauses(SRC / "report.py", "_figure8")}
    others = [(key, segment) for key, segment in calls(SRC / "report.py") if key not in section]
    typed = [find for _, name, find, _, _ in mutation_check.MUTATIONS if name == "report.py"]
    taken_out = [key for key, segment in others if any(segment in find for find in typed)]
    assert (len(others), len(taken_out)) == (15, 2)
    assert ("Of the fifteen other safeguards of `src/report.py` it takes out two. The other thirteen have no test "
            "that makes them stop.") in hand_written("README.md")
    # Whole, one at a time: every safeguard of the three files that the README names, and of the report's section.
    whole = mutation_check.guard_mutations()
    assert {name for _, name, _, _, _ in whole} == {"report_bc.py", "page.py"}
    assert len(whole) == sum(len(calls(SRC / name)) for name in ("report_bc.py", "page.py"))
    assert {name for _, name, _, _, _ in mutation_check.plot_guard_mutations()} == {"figure8.py"}
    assert len(mutation_check.plot_guard_mutations()) == (SRC / "figure8.py").read_text(encoding="utf-8").count("raise PlotError(")
    in_section = [(key, segment) for key, segment in calls(SRC / "report.py") if key in section]
    assert [(name, find, replace) for _, name, find, replace, _ in mutation_check.section_guard_mutations()] == [
        ("report.py", segment, "None") for _, segment in in_section]
    assert len(in_section) == len(section) == 13
    readme = hand_written("README.md")
    assert ("every safeguard of `src/report_bc.py`, of the reader page (`src/page.py`), of the Figure 8 check "
            "(`src/figure8.py`) and of the section on the dots in the report") in readme


def test_the_planted_fault_check_takes_out_every_outermost_condition():
    """What the README calls one condition, and that the list of removals holds each of them with its own test case."""
    import mutation_check
    path = SRC / "figure8.py"
    joined = stop_clauses(path, "PlotError")
    several = {key for key, number, _, _ in joined if number > 1}
    expected = [(name, whole, changed, f"{test} and {slug(key)} and {clause(number)}")
                for name, function, test in (
                    ("report.py", "_figure8", "test_figure8_report_stops_on_a_changed_conclusion"),
                    ("page.py", "_plot_section", "test_page_plot_section_stops_on_a_changed_conclusion"))
                for key, number, whole, changed in require_clauses(SRC / name, function)]
    expected += [("figure8.py", whole, changed, f"test_figure8_guard and {slug(key)} and {clause(number)}")
                 for key, number, whole, changed in joined if key in several]
    found = [(name, find, replace, tests) for _, name, find, replace, tests in mutation_check.clause_mutations()]
    assert found == expected
    # Counted here by file, so that a shorter list is seen: the requirements of the two sections, and the
    # alternatives of those stops of the Figure 8 check that join more than one.
    by_file = {name: sum(1 for entry in found if entry[0] == name) for name in ("report.py", "page.py", "figure8.py")}
    assert by_file == {"report.py": 55, "page.py": 27, "figure8.py": 19}
    # Each removal changes the text it is taken from, and no two are alike.
    assert all(find != replace for _, find, replace, _ in found) and len(set(found)) == len(found)
    # Only outermost conditions are separated. A stop whose one condition is built with `and` counts as one.
    stops_of = {key: [number for k, number, _, _ in joined if k == key] for key, _, _, _ in joined}
    for key in ("a model of Figures 8 and 12 stands at another index in Figure 7a",
                "a fit under one-sided rounding lies exactly on the allowance",
                "the two answers about the excluded end of a fit disagree"):
        assert stops_of[key] == [1], key
    # The four conditions of `_both_sides` are a helper's, not a safeguard's: four typed entries take them out.
    spread = [label for label, name, _, _, _ in mutation_check.MUTATIONS if name == "wording.py" and label.startswith("a spread")]
    assert len(spread) == 4
    readme = hand_written("README.md")
    for sentence in (
            "it also takes out one condition at a time: each alternative that a stop of the Figure 8 check joins "
            "with `or`, and each requirement that a safeguard of the two sections joins with `and`.",
            "Only the outermost conditions are separated; one that is itself built from several is taken out as one.",
            "Such a removal counts only if every test case written for that condition then fails because nothing "
            "stopped.",
            "For two conditions of the Figure 8 check that cannot be shown: a count of dots or of bars other than "
            "20 leaves the two lists of rows unequal in length, and the next safeguard stops. For these two the "
            "removal counts when every case fails by that safeguard. A failure by any other safeguard or by an "
            "error is printed as such and does not count.",
            "Where a safeguard is taken out whole, any failure of a case written for it counts, and the check "
            "prints how each case failed.",
            "The four conditions of the helper that asks a spread to lie on both sides of zero and within half a "
            "point are taken out by four entries of their own."):
        assert sentence in readme, sentence
    assert "each condition by itself" not in readme
    # The conditions that a later safeguard backs: all of the Figure 8 check, each one in the list of removals.
    assert sorted(mutation_check.BACKED) == [("expected 20 dots, bars and labels", 1),
                                             ("expected 20 dots, bars and labels", 2)]
    plot = {(key, number) for key, number, _, _ in joined if key in several}
    assert set(mutation_check.BACKED) <= plot
    messages = {key for key, _, _ in stops(path, "PlotError")}
    assert all(guard in messages for guards in mutation_check.BACKED.values() for guard in guards)
    assert all(key not in guards for (key, _), guards in mutation_check.BACKED.items())
    assert ("a case for each outermost condition of each safeguard of the Figure 8 check"
            in hand_written("CREDITS.md"))


def test_the_planted_fault_check_tells_how_a_test_failed():
    """A removal of one condition counts when the case written for it fails because nothing stopped, and only
    then; for a condition that a later safeguard always backs, when that safeguard stopped, and only then."""
    import mutation_check
    kinds = mutation_check.kinds
    nothing = "FAILED tests/test_page.py::test_x[a-clause01_b] - Failed: DID NOT RAISE <class 'wording.ReportError'>"
    other = "FAILED tests/test_page.py::test_x[a-clause01_c] - AssertionError: Regex pattern did not match."
    crash = "FAILED tests/test_page.py::test_x[a-clause01_d] - IndexError: list index out of range"
    assert kinds(f"{nothing}\n1 failed in 1.00s") == ["nothing stopped"]
    assert kinds(f"{nothing}\n{other}\n{crash}\n3 failed") == ["nothing stopped", "another safeguard stopped", "an error"]
    assert kinds("2 passed in 1.00s") == []
    independent = mutation_check.independent
    assert independent(1, "1 failed, 3 deselected in 1.00s", ["nothing stopped"])
    assert independent(1, "4 failed, 300 deselected in 1.00s", ["nothing stopped"] * 4)
    assert not independent(1, "1 failed, 1 passed in 1.00s", ["nothing stopped"])           # a case that still passes
    assert not independent(1, "2 failed in 1.00s", ["nothing stopped", "another safeguard stopped"])
    assert not independent(1, "1 failed in 1.00s", ["an error"])
    assert not independent(1, "1 failed, 1 error in 1.00s", ["nothing stopped"])            # an error in the set-up
    assert not independent(0, "2 passed in 1.00s", []) and not independent(1, "1 failed in 1.00s", [])
    # Which safeguard stopped instead, as pytest prints it now and as it printed it before.
    told = ("E       AssertionError: Regex pattern did not match.\n"
            "E         Expected regex: 'missing\\\\ or\\\\ disordered\\\\ ticks'\n"
            "E         Actual message: 'inconsistent tick spacing'\n" + other)
    assert mutation_check.stopped_by(told) == ["inconsistent tick spacing"]
    assert mutation_check.stopped_by("E        Regex: 'a'\nE        Input: 'dot outside bar'") == ["dot outside bar"]
    backed = mutation_check.backed
    later = ["another safeguard stopped"]
    assert backed(1, "1 failed in 1.00s", later, ["inconsistent tick spacing"], ("inconsistent tick spacing",))
    assert not backed(1, "1 failed in 1.00s", later, ["dot outside bar"], ("inconsistent tick spacing",))
    assert not backed(1, "1 failed in 1.00s", ["nothing stopped"], [], ("inconsistent tick spacing",))
    assert not backed(1, "1 failed in 1.00s", ["an error"], [], ("inconsistent tick spacing",))
    assert not backed(1, "1 failed, 1 passed in 1.00s", later, ["inconsistent tick spacing"], ("inconsistent tick spacing",))
    assert not backed(1, "2 failed in 1.00s", later * 2, ["inconsistent tick spacing"], ("inconsistent tick spacing",))


def test_what_was_not_seen_is_the_signal_scores(read, rendered):
    """After the reading of the dots, the texts no longer say that the index was not seen before rounding."""
    texts = {name: hand_written(name) for name in ("README.md", "CREDITS.md", "CLAIM_INVENTORY.md")}
    texts["report"], texts["page"] = rendered, read.text
    for name, words in texts.items():
        assert "index and its nine" not in words, name
        assert "one and the same day" not in words, name
    # The run of the released program gives unrounded scores for the public sample, so the sentence says “published”.
    for name in ("README.md", "CREDITS.md", "report"):
        assert "nine signal scores behind a published index were not seen before rounding, for any day" in texts[name] \
            or "nine scores behind a published index were not seen before rounding, for any day" in texts[name], name
    assert "the nine signal scores behind a published index before rounding, for any day" in texts["CLAIM_INVENTORY.md"]
    assert "What was not seen is the nine signal scores behind a published index before rounding, for any day." in read.text
    # Four drawings give the index more finely than its label. No text says that these are the only ones.
    for name in ("README.md", "report", "page"):
        assert ("The index of Figure 10 was read more finely than its whole-number label from four drawings in the "
                "PDF, Figures 1a, 6a, 7a and 8") in texts[name], name
        assert "behind an index" not in texts[name], name
        for gone in ("only from", "is known more finely", "two drawings"):
            assert gone not in texts[name], (name, gone)


def test_the_reviser_of_2026_12_25_is_named_as_the_model_of_row_2(read, rendered, data):
    assert data["figure10"][1]["model"] == "GPT-6.3 Astra (Max)"
    texts = {name: hand_written(name) for name in ("README.md", "CREDITS.md", "CLAIM_INVENTORY.md",
                                                    "THIRD_PARTY_NOTICES.md", "paper/PROVENANCE.md")}
    texts["report"], texts["page"] = rendered, read.text
    for name, words in texts.items():
        # Figure 10 has rows named “GPT-6 Astra” and “GPT-6 Sol”; the tool that revised the audit ran GPT-6.3 Astra.
        assert "GPT-6 in Codex" not in words.replace("“GPT-6 in Codex”", ""), name
    # What the revision added: one check of the drawing and further checks of three board dates, not the board analysis.
    assert ("On 2026-12-25 the same model reviewed the corrected files and revised the audit, adding the Figure 8 "
            "check and further checks of the boards of 18 and 22 November and 17 December.") in texts["README.md"]
    assert ("On 2026-12-25 the same model reviewed the corrected files and added the check of the plotted positions "
            "and further checks of three unusual board dates.") in read.text
    assert ("On 2026-12-25 the same model, GPT-6.3 Astra in Codex, reviewed the corrected files and added the "
            "Figure 8 check (§4.1) and further checks of the boards of 18 and 22 November and 17 December (§9).") \
        in texts["report"]
    assert "**GPT-6.3 Astra in Codex**, the reader's model again, reviewed the corrected files on 2026-12-25" \
        in texts["CREDITS.md"]
    for footer in ("Revision with the check of the dots and further checks of three board dates: GPT-6.3 Astra in "
                   "Codex, 2026-12-25.",
                   "Review and correction of that revision: Claude Fable 5.2 in Claude Code, 2026-12-25.",
                   "Read of those corrections, with two further readings of the PDF: GPT-6.3 Astra in Codex, 2026-12-25.",
                   "Correction after that read: Claude Fable 5.2 in Claude Code, 2026-12-25.",
                   "Second read of the corrections: GPT-6.3 Astra in Codex, 2026-12-25.",
                   "Correction after it: Claude Fable 5.2 in Claude Code, 2026-12-25. The numbers of Figure 10"):
        assert footer in read.text, footer
    for name, words in texts.items():
        assert "the board checks" not in words and "checks of the dots and of the board dates" not in words, name
        assert "recomputed its numbers" not in words and "recomputed their numbers" not in words, name
    for name in ("README.md", "report", "page", "CREDITS.md"):
        assert "every part of this audit was written by one of the two models in rows 1 and 2 of" in texts[name], name
        assert "every check of it came from their two model families" in texts[name], name
    # How the additions of that day were checked.
    for phrase in ("using another PDF library and another solver", "Its review returned eight points, one of them graded necessary",
                   "A new session of the same model then read that revision",
                   "**Claude Sonnet 5.6 in Claude Code**, a model of the writer's family, read the corrected texts",
                   "It returned nine points, two of them graded necessary",
                   "In none of those four reads on 2026-12-24 did it run the released program",
                   "**GPT-6.3 Astra in Codex** read the corrections of those eight and nine points on 2026-12-25",
                   "It returned 17 points, five of them graded necessary.",
                   "Figures 1a and 6a draw the same index values as Figure 8, and the heights of Figure 7a draw the "
                   "three signals of the Alignment Index more finely than Figure 12 prints them.",
                   "All 17 held, two of them in part, and it corrected them.",
                   "the tests solve it again with a second solver when SciPy is installed",
                   "The corrections of the 17 points of this read were read again by the reader's model, in the "
                   "session of its revision. The corrections of the 16 points of that second read have been checked "
                   "only within the writer's model family.",
                   "It was not given the writer's review or any separate account of the changes. One of the files "
                   "themselves, this file as it then stood, gives the reason for the correction of the name.",
                   "**Claude Sonnet 5.6 in Claude Code** read the corrections of the 16 points on the same day, in a "
                   "new session",
                   "It found thirteen of the 16 points resolved and three resolved with a new fault at the same "
                   "place, one of those in part, and it returned nine points of its own, three of them graded "
                   "necessary",
                   "The writer's model checked each against the files and corrected all nine.",
                   "**GPT-6.3 Astra in Codex** read the corrections of its 17 points on 2026-12-25, with the files "
                   "before and after them, the differences, the PDF and its own report of the earlier read. This read "
                   "was not made in a new session. It continued the Codex session in which the same model had "
                   "reviewed the files and made its revision that morning, so that session's history was before it.",
                   "It found 13 of its 17 points resolved, two resolved in part and two resolved with a new fault at "
                   "the same place, and it returned 16 further points, two of them graded necessary.",
                   "By its account every number of the texts that it worked out again agreed.",
                   "**Claude Fable 5.2 in Claude Code** checked each of the 16 points against the files on the same day",
                   "All 16 held, and it corrected them.",
                   "**Claude Sonnet 5.6 in Claude Code** read these last corrections on the same day, in a new session",
                   "It found the 17 points addressed and returned ten points of its own, three of them graded necessary.",
                   "GPT-6.3 Astra's review of 2026-12-25 covered those changes"):
        assert phrase in texts["CREDITS.md"], phrase
    assert "Claude Sonnet 5.6" not in " ".join(row["model"] for row in data["figure10"])
    assert any(row["model"].startswith("Claude Sonnet 5.5") for row in data["figure10"])
    for name in ("README.md", "report", "page"):
        assert "returned 17 points, among them two further readings of the PDF" in texts[name], name
        assert ("GPT-6.3 Astra in Codex then read those corrections as well, in the session in which it had made its "
                "revision") in texts[name], name
        assert "16 further points" in texts[name], name
        assert "Those last corrections have been checked only within the writer's model family." in texts[name], name
        assert "the other model family has not checked those two" not in texts[name], name
    # The earlier read recomputed what §4.1 then held; the section has gained numbers since.
    assert "recomputed the numbers then in §4.1 with code of its own that reads the drawings from the PDF" in texts["report"]
    # §4.1 gained numbers after each of the two reads, so neither is said to have recomputed “the numbers of §4.1”.
    assert "recomputed the numbers then in §4.1 and returned 16 further points" in texts["report"]
    assert "recomputed the numbers of §4.1" not in texts["report"]
    for name in ("README.md", "page"):
        assert "recomputed the numbers then given for the dots with code of its own" in texts[name], name
        assert "recomputed the numbers of the dots" not in texts[name], name
    assert "or the reason for any change" not in texts["CREDITS.md"]
    assert "no explanation of the changes accompanied the files" not in texts["CREDITS.md"]


def _sized(style: str) -> dict[str, str]:
    """The rules of a style sheet that set a text size, by selector."""
    sized = {}
    for selector, declarations in re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", style, flags=re.S)):
        size = re.search(r"(?:^|;)\s*font(?:-size)?:\s*([^;]+)", declarations)
        if size:
            sized[selector.strip()] = size.group(1).strip()
    return sized


class NoteOfTheChart(HTMLParser):
    """The chart's note with everything it stands in: tag, class and `style` attribute of each, outermost first."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.open: list[tuple[str, str, str]] = []
        self.found: list[list[tuple[str, str, str]]] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("meta", "input", "br", "link", "img", "hr"):
            return
        self.open.append((tag, a.get("class") or "", a.get("style") or ""))
        if (tag, a.get("class")) == ("p", "soft") and ("figure", "errors") in [(t, c) for t, c, _ in self.open]:
            self.found.append(list(self.open))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if self.open and self.open[-1][0] == tag:
            self.open.pop()


def _inline_sizes(text: str) -> list[tuple[str, str]]:
    """(tag, style) for the chart's note and each thing it stands in that sets a text size in its own `style`."""
    parser = NoteOfTheChart()
    parser.feed(text)
    assert len(parser.found) == 1 and not parser.open
    assert [tag for tag, _, _ in parser.found[0]] == ["html", "body", "main", "figure", "p"]
    return [(tag, style) for tag, _, style in parser.found[0]
            if re.search(r"(?:^|;)\s*font(?:-size)?\s*:", style, flags=re.I)]


def test_the_note_under_the_error_chart_has_the_size_of_the_page(text):
    """One text size for running text: neither the chart's note nor anything it stands in sets a size,
    in the style sheet or in a `style` attribute of its own."""
    # In the page as written: no `style` attribute with a size on the note, the chart or what they stand in.
    assert _inline_sizes(text) == []
    figure = '<figure class="errors">'
    assert text.count(figure) == 1
    assert _inline_sizes(text.replace(figure, '<figure class="errors" style="font-size:21px">')) == [
        ("figure", "font-size:21px")]
    assert _inline_sizes(text.replace('<p class="soft">The dashed line', '<p class="soft" style="color:red; font: 9px serif">The dashed line')) == [
        ("p", "color:red; font: 9px serif")]
    assert _inline_sizes(text.replace(figure, '<figure class="errors" style="FONT-SIZE:21px">')) == [
        ("figure", "FONT-SIZE:21px")]
    style = text[text.index("<style>") + len("<style>"):text.index("</style>")]
    assert text.count("<style>") == 1 and "<link" not in text.replace('<link rel="icon"', "")
    assert ".errors .soft { margin: 4px 0 0; }" in style
    # Every rule that sets a size, by selector. The note is a paragraph of class `soft` in a figure of class
    # `errors`, inside `main`: none of these, and no rule for `p` or `figure`, is in the list.
    assert _sized(style) == {
        "body": '16px/1.55 system-ui, -apple-system, "Segoe UI", sans-serif',
        "h1": "clamp(26px, 5vw, 34px)", "h2": "21px",
        "code": "0.92em ui-monospace, Consolas, monospace",
        "input[type=number]": "inherit", "button": "inherit",
        "svg text": "12px system-ui, sans-serif"}
    # The check sees a size given to the box around the note, and one given to the note itself.
    box = ".errors { margin: 20px 0; padding: 16px; background: var(--wash); }"
    assert box in style
    assert ".errors" in _sized(style.replace(box, box.replace("margin: 20px 0;", "font-size: 21px; margin: 20px 0;")))
    assert ".errors .soft" in _sized(style.replace(".errors .soft { margin", ".errors .soft { font-size: .9em; margin"))


def test_page_carries_the_disclosure_and_the_limits(read):
    words = read.text
    assert "Claude Fable 5.2 is also the model in row 1 of Figure 10, the table examined here." in words
    assert "The model that wrote the original audit is ranked first in the table under test." in words
    assert "The model that wrote this audit" not in words
    assert "changes no model's rank, and the estimates behind the scores were not tested here." in words
    assert "It does not show that the published scores were made by adding one." in words
    assert "this audit describes the gap of Figure 10 and does not explain it." in words
    assert "had read the released code without running it" in words
    assert "a second derivation and not a blind prediction" in words
    # How the page is made and how the leaderboard pages answered are told in the README and the report.
    assert "No such copy was made for this audit" in words
    assert "automated visitors" not in words and "written by a program" not in words
    assert "GPT-6.3 Astra in Codex, a model of another family and the one that first raised the question" in words
    assert "GPT-6.3 Astra is the model in row 2 of Figure 10." in words


def test_every_write_up_says_which_model_is_ranked_first(rendered):
    assert "Claude Fable 5.2, is ranked first in the table under test" in hand_written("README.md")
    assert "Claude Fable 5.2, is the model in row 1 of Figure 10" in rendered


def test_every_write_up_says_that_the_reader_s_model_is_in_the_table(data):
    assert data["figure10"][1]["model"] == "GPT-6.3 Astra (Max)"
    # The report as the code under test writes it, so that a changed sentence is seen.
    assert ("GPT-6.3 Astra is the model in row 2 of Figure 10."
            in build.render()["results/RESULTS.md"].decode("utf-8"))
    for name, sentence in (("README.md", "GPT-6.3 Astra is in the table under\n  test as well, in row 2."),
                           ("CREDITS.md", "GPT-6.3 Astra, the reader's model, is in row 2, as “GPT-6.3 Astra (Max)”.")):
        assert sentence in (ROOT / name).read_text(encoding="utf-8"), name


def test_rows_table(read, data):
    table = read.tables["rows"]
    assert table["head"] == [["Row", "Model", "Printed index", "Weighted average", "Gap", "With this constant"]]
    rows = data["figure10"]
    assert len(table["body"]) == len(rows) == 20
    for shown_row, row in zip(table["body"], rows):
        printed = row["cells"][INDEX][0]
        assert shown_row == [str(row["row"]), row["model"], str(printed), two(printed - gap(row)),
                             signed(gap(row)), "does not fit"]
    assert tidy(read.by_id["status"]) == status(rows, 0)


def test_printed_table_is_figure10_in_its_own_order(read, data, readings):
    table = read.tables["printed"]
    names = [name for name, _ in WEIGHTS]
    # The order of the columns as the first route read them from the page of the PDF.
    assert readings[0]["figure10"]["columns"] == [INDEX, *names]
    assert table["head"][0] == ["Row", "Model", INDEX, *names]
    assert table["head"][1] == ["Weight", "—", "1", "1", "1", "0.170", "0.060", "0.100", "0.035", "0.075", "0.060"]
    assert len(table["body"]) == 20
    for shown_row, row in zip(table["body"], data["figure10"]):
        assert shown_row == [str(row["row"]), row["model"], str(row["cells"][INDEX][0]),
                             *(str(row["cells"][name][0]) for name in names)]


def test_blocks_table_is_the_stage_c_file(read, stage_c_file):
    table = read.tables["blocks"]
    assert table["head"][0] == ["Date", "Signals", "Models", "Task Outcome index", "Tool Use index",
                                "Raw steerability", "Added number", "Largest error"]
    assert table["head"][1] == ["Implied by the paper's weights", f"{2 / 3.5:.6f}", f"{0.5 / 3.5:.6f}",
                                f"{1000 / 3.5:.3f}", "—", "0"]
    dates = stage_c_file["dates"]
    assert [row[0] for row in table["body"]] == dates and len(dates) == 15
    for shown_row, date in zip(table["body"], dates):
        fit = stage_c_file["c1"][date]
        residual = fit["largest_residual"]
        assert shown_row == [date, fit["signals"], str(fit["models"]),
                             f"{fit['coefficients']['task_outcome']:.6f}", f"{fit['coefficients']['tool_use']:.6f}",
                             f"{fit['coefficients']['raw_st']:.3f}", f"{fit['constant']:.3f}",
                             "below 0.000001" if residual < 1e-6 else f"{residual:.3f}"]
    assert sum(1 for row in table["body"] if row[-1] == "below 0.000001") == 14


def test_offsets_table_is_the_stage_c_file(read, stage_c_file):
    table = read.tables["offsets"]
    assert table["head"] == [["Date", INDEX, "Task Outcome index", "Tool Use index", "Tool Use offset taken from"]]
    series = stage_c_file["c3"]["series"]
    assert [row[0] for row in table["body"]] == [s["date"] for s in series] == stage_c_file["dates"]
    for shown_row, s in zip(table["body"], series):
        # Where the offset of Tool Use comes from, worked out here from the file: a raw tool score while the
        # files hold one, the raw headline score afterwards; the one date that does not match is marked.
        basis = ("raw tool score" if "tool_use_on_raw_bash" in stage_c_file["offsets"][s["date"]]
                 else "raw headline score (implied)")
        if s["date"] in stage_c_file["inexact_dates"]:
            basis += "; this row is approximate"
        assert shown_row == [s["date"], "—" if s["offset_index"] is None else two(s["offset_index"]),
                             two(s["offset_task_outcome"]), two(s["offset_tool_use"]), basis]
    assert [row[1] for row in table["body"]].count("—") == 2
    marks = [row[4] for row in table["body"]]
    assert marks.count("raw tool score") == 10 and marks.count("raw headline score (implied)") == 4
    assert marks[10] == "raw headline score (implied); this row is approximate" and table["body"][10][0] == "2026-12-17"


def page_data(text: str) -> dict:
    found = re.search(r"^const DATA = (\{.*\});$", text, flags=re.M)
    return json.loads(found.group(1))


def test_the_script_is_given_the_keyed_figure(text, data):
    given = page_data(text)
    assert given["columns"] == [name for name, _ in WEIGHTS]
    assert given["weights"] == [w for _, w in WEIGHTS]
    rows = data["figure10"]
    for got, row in zip(given["rows"], rows):
        assert got["row"] == row["row"] and got["model"] == row["model"]
        assert got["index"] == row["cells"][INDEX][0]
        assert got["scores"] == [row["cells"][name][0] for name, _ in WEIGHTS]
        assert F(got["gapTimesTotal"], 3500) == gap(row)
        assert got["gapLong"] == signed(gap(row), 6)
    low = (max(gap(row) for row in rows) - 1) * 100
    high = (min(gap(row) for row in rows) + 1) * 100
    assert given["allFit"] == [low, high] == [215, 300]
    assert (given["min"], given["max"], given["start"], given["bound"]) == (0, 500, 0, 1)
    assert [p["c"] for p in given["presets"]] == [0, 215, 250, 300]


def test_every_element_the_script_asks_for_is_on_the_page(text, read):
    script = re.search(r"<script>(.*?)</script>", text, flags=re.S).group(1)
    asked = set(re.findall(r'getElementById\("([^"]+)"\)', script))
    assert {"c-range", "c-number", "status", "chart", "selfcheck"} <= asked
    given = page_data(text)
    asked |= {p["id"] for p in given["presets"]} | {f"fit-{row['row']}" for row in given["rows"]}
    assert asked <= set(read.ids)
    assert len(read.ids) == len(set(read.ids))
    # The four buttons show the constants they set.
    assert [tidy(read.by_id[p["id"]]) for p in given["presets"]] == ["No constant", "2.15", "2.50", "3.00"]


def tags(text: str, name: str) -> list[dict]:
    """The attributes of every `<name ...>` tag of the page; an attribute without a value reads as ""."""
    found = []
    for inside in re.findall(rf"<{name}\b([^>]*)>", text):
        found.append({key: value for key, _, value in re.findall(r'([a-z-]+)(="([^"]*)")?', inside)})
    return found


def test_the_controls_are_written_for_the_range_of_the_script(text):
    """The slider and the number box span what the script is given, and every control starts switched off."""
    given = page_data(text)
    inputs = {tag["id"]: tag for tag in tags(text, "input")}
    assert set(inputs) == {"c-range", "c-number"}
    slider, box = inputs["c-range"], inputs["c-number"]
    assert (slider["type"], slider["min"], slider["max"], slider["step"], slider["value"]) == (
        "range", str(given["min"]), str(given["max"]), "1", str(given["start"]))
    assert (given["min"], given["max"]) == (0, 500)
    assert (box["type"], box["min"], box["max"], box["step"], box["value"]) == (
        "number", shown(given["min"]), shown(given["max"]), "0.01", shown(given["start"]))
    buttons = {tag["id"]: tag for tag in tags(text, "button")}
    assert set(buttons) == {p["id"] for p in given["presets"]}
    assert all("disabled" in tag for tag in [slider, box, *buttons.values()])


def test_range_ends_are_rounded_so_that_the_sentence_holds(read, rendered, results, boards):
    """An end printed for a range that fits lies inside the exact range; an “at least” or “at most” holds."""
    report_text = rendered
    low, high = results["a4"]["low"], results["a4"]["high"]
    execute, web = results["a6"]["ranges"]["Execute"][0], results["a6"]["ranges"]["Web retrieval"][1]
    for words, pattern in ((read.text, r"any multiplier from (\d\.\d{5}) to (\d\.\d{5})"),
                           (report_text, r"any ratio from (\d\.\d{5}) to (\d\.\d{5})")):
        shown_low, shown_high = map(F, re.search(pattern, words).groups())
        assert low <= shown_low < shown_high <= high
        assert shown_low - low < F(1, 100000) and high - shown_high < F(1, 100000)
        assert F(re.search(r"Execute at least (\d\.\d{3})", words).group(1)) <= execute
        assert F(re.search(r"Web retrieval at most (\d\.\d{3})", words).group(1)) >= web
    # “by up to”: the printed number is not below the largest difference found.
    largest = boards["c4"]["half_width_largest_difference"]
    said = F(re.search(r"published interval of 2026-12-17 by up to (\d+\.\d{2})\.", report_text).group(1))
    assert largest <= said < largest + F(1, 100)


def test_links_and_anchors_resolve(read):
    outside = {"https://arxiv.org/abs/2612.27331v1", "https://github.com/Arena-OSS/arena-rank",
               "https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset",
               "https://huggingface.co/datasets/lmarena-ai/agent-arena-10k",
               "https://creativecommons.org/licenses/by/4.0/"}
    # Empty, or the file view of one repository; a link to a file of this project starts with it.
    assert page.LINK_BASE == "" or re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+/blob/main/", page.LINK_BASE)
    seen, own = set(), set()
    for link in read.links:
        if page.LINK_BASE and link.startswith(page.LINK_BASE):
            link = link[len(page.LINK_BASE):]
            assert link and not link.startswith(("#", "http")), link
        elif page.LINK_BASE and not link.startswith(("#", "https://")):
            raise AssertionError(f"a link to a file of this project without the file view: {link}")
        if link.startswith("#"):
            assert link[1:] in read.ids, link
        elif link.startswith("https://"):
            seen.add(link)
        else:
            assert not link.startswith(("http:", "/", "file:")) and ".." not in link, link
            assert (ROOT / link).is_file(), link
            own.add(link)
    assert seen == outside
    assert {"README.md", "results/RESULTS.md", "results/stage_c.json", "ledger/cells.tsv",
            "THIRD_PARTY_NOTICES.md"} <= own


PRIVATE = [r"\bStage [ABC]\b", r"pre-?registration", r"\bP[1-7]\b", r"\bC\d{1,2}\b", r"\bK[1-5]\b", r"\bA\d{1,2}\b",
           r"\bplan\b", r"katflow", r"atelier", r"\bLayer [AB]\b", r"checklist", r"\blens", r"TODO", r"@@",
           r"[A-Za-z]:[\\/]", r"\bUsers\b", r"release candidate", r"\bdraft\b", r"unpublished", r"still to come"]


def test_page_has_no_working_vocabulary(read, text):
    for pattern in PRIVATE:
        assert not re.search(pattern, read.text), pattern
    assert "@@" not in text


def test_page_agrees_with_the_report_and_the_readme(read, rendered):
    words = read.text
    results = rendered
    readme = hand_written("README.md")
    for phrase, in_results, in_readme in (
            ("2.00 to 3.15", True, True),
            ("between 2.15 and 3.00", True, True),
            ("from 1.00175 to 1.00230", True, False),
            ("2.6 to 6.0 points above the lowest", True, True),
            ("a trillionth of a point", True, True),
            ("±8 to ±38", True, True),
            ("between −0.75 and +0.75", True, False),
            ("Execute at least 0.137 where Table 4 has 0.060", True, False),
            ("Web retrieval at most 0.013 where", True, False),
            ("0.071 points", True, True),
            ("to within 0.000001", True, True),
            ("GPT-6.3 Astra in Codex, a model of another family", True, True)):
        assert phrase in words, phrase
        assert not in_results or phrase in results, phrase
        assert not in_readme or phrase in readme, phrase
    assert "On 14 of the 15 dates the three fitted multipliers equal the implied ones" in words
    assert "On 14 of the 15 dates the fit matches" in results
    assert "On 14 of the 15 dates" in readme
    # The two long hashes of the report stand once each, in the list at its end.
    listed = results.index("## 13. Pinned files")
    assert results.count(source.PDF_SHA256) == 1 and results.index(source.PDF_SHA256) > listed
    assert results.count(source.AGENT_INDEX_SHA256) == 1 and results.index(source.AGENT_INDEX_SHA256) > listed
    assert f"{source.PDF_BYTES:,} bytes" in results and source.PDF_SHA256 in readme
    assert "The index has 15 board dates, from 2026-11-18 to 2026-12-23." in readme
    assert "Only the bash recovery history" in words
    # 20 files of the dataset are stored and 10 are read: the page counts the ones it reads.
    assert "10 of its files are read here, as stored on 2026-12-24 at revision 3d1ce19" in words
    assert "files were stored here" not in words
    # The report and the page say where the terms of others' material are listed.
    assert "under which terms, is listed in [the third-party notices](../THIRD_PARTY_NOTICES.md)." in results
    assert "under which terms, is listed in the third-party notices" in words
    # What the review took out stays out of all three texts.
    for gone in ("leave standing", "would give the gap", "would produce the gap", "Run as released",
                 "differ on every date", "at most 1.0.", "1.00174 and 1.00231", "at least 0.138",
                 "nly the maintainers can say", "what the released program returns", "up to 0.071",
                 "could be worked out", "7 × 2.52 =", "show one tool signal", "before it runs anything"):
        for name, where in (("page", words), ("report", results), ("README", readme)):
            assert gone not in where, (gone, name)


def test_a_template_with_a_mark_missing_or_left_over_is_refused(data, results, released, boards, tmp_path, monkeypatch):
    template = page.TEMPLATE.read_text(encoding="utf-8")
    changed = tmp_path / "template.html"
    monkeypatch.setattr(page, "TEMPLATE", changed)
    changed.write_text(template.replace("@@DATA@@", "null"), encoding="utf-8")
    with pytest.raises(page.ReportError, match="@@DATA@@ 0 times, not once"):
        page.html_text(data, results, released, boards)
    changed.write_text(template.replace("<body>", "<body>@@NOTE@@"), encoding="utf-8")
    with pytest.raises(page.ReportError, match="still holds an unfilled mark"):
        page.html_text(data, results, released, boards)


# --------------------------------------------------------------------------
# The page's script, run under Node
# --------------------------------------------------------------------------

# (name, control, value given to it, constant expected afterwards in hundredths)
STEPS = [
    *((f"slider {h}", "range", h, h) for h in (1, 100, 199, 200, 205, 214, 215, 216, 250, 299, 300, 301, 315,
                                               400, 415, 416, 500, 0)),
    ("box 2.15", "number", "2.15", 215), ("box 3", "number", "3", 300), ("box 2.5", "number", "2.5", 250),
    ("box 2.149", "number", "2.149", 215), ("box with spaces", "number", " 3.00 ", 300),
    ("box above the range", "number", "7", 500), ("box below the range", "number", "-1", 0),
    ("box 2.05", "number", "2.05", 205), ("box with words", "number", "abc", 205), ("box emptied", "number", "", 205),
    ("box 2.155", "number", "2.155", 216), ("box 2.165", "number", "2.165", 217),
    ("box 2.145", "number", "2.145", 215), ("box just under a half", "number", "2.144999999999", 214),
    ("box without a whole part", "number", ".5", 50), ("box in another notation", "number", "2e0", 50),
    ("box 2.05 again", "number", "2.05", 205), ("box 1.265", "number", "1.265", 127),
    # Only plain decimal notation is taken: each of these leaves the constant at 1.27.
    ("box 1.265e0", "number", "1.265e0", 127), ("box 2.155e0", "number", "2.155e0", 127),
    ("box 1e2", "number", "1e2", 127), ("box with a comma", "number", "1,5", 127),
    ("box in hexadecimal", "number", "0x10", 127), ("box Infinity", "number", "Infinity", 127),
    ("box with two points", "number", "1.2.3", 127),
    ("box with a plus sign", "number", "+2.5", 250), ("box ending in a point", "number", "2.", 200),
    ("box of a point alone", "number", ".", 200), ("box of a sign alone", "number", "-", 200),
    ("box below zero by a little", "number", "-0.004", 0), ("box 2.05 a third time", "number", "2.05", 205),
    ("button lower end", "button", "set-low", 215), ("button upper end", "button", "set-high", 300),
    ("button middle", "button", "set-mid", 250), ("button none", "button", "set-none", 0),
    ("width 260", "resize", 260, 0), ("slider 250 when narrow", "range", 250, 250), ("width 200", "resize", 200, 250),
    ("width 335", "resize", 335, 250), ("width 480", "resize", 480, 250), ("width 720", "resize", 720, 250),
    ("slider 500 when wide", "range", 500, 500), ("width 1000", "resize", 1000, 500),
]
# One printed score, the build's range, the order of two weights and the build's gap of row 1, each changed
# in the numbers handed to the script. The last leaves the range as it is: only the gaps then disagree.
CHANGED_DATA = [('"index":1450,', '"index":1451,'), ('"allFit":[215,300]', '"allFit":[215,301]'),
                ('"weights":[1000,1000,1000,170,60,', '"weights":[1000,1000,1000,60,170,'),
                ('"gapTimesTotal":8810,', '"gapTimesTotal":8811,')]


def run_harness(text: str, folder: Path, steps: list) -> dict:
    path = folder / "page.html"
    path.write_bytes(text.encode("utf-8"))
    request = json.dumps([{"name": name, "via": via, "value": value} for name, via, value, _ in steps])
    run = subprocess.run([NODE, str(HARNESS), str(path), request], capture_output=True, text=True, encoding="utf-8")
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def close(a: float, b: float) -> bool:
    return abs(a - b) < 1e-6


def chart_problems(name: str, chart: dict, hundredths: int, width: int, rows: list[dict]) -> list[str]:
    bad = []

    def need(condition: bool, what: str) -> None:
        if not condition:
            bad.append(f"{name}: {what}")

    if chart is None:
        return [f"{name}: no chart"]
    c = hundredths / 100
    inside = sum(1 for row in rows if fits(row, hundredths))
    need(chart["svgs"] == 1 and chart["role"] == "img", "one drawing with the role of an image")
    need(chart["width"] == max(260, width) and chart["viewBox"] == f"0 0 {chart['width']} {chart['height']}",
         f"width {chart['width']} for a box of {width}")
    need(chart["label"] == f"Gap of each of the 20 rows of Figure 10. The band is everything within 1 of "
         f"{'zero' if hundredths == 0 else 'a constant of ' + shown(hundredths)}; "
         f"{inside} of 20 rows are inside it.", f"label {chart['label']!r}")
    lines = chart["lines"]
    need([ln["value"] for ln in lines] == list(range(-1, 7)), "one line per whole number from -1 to 6")
    need(all(ln["cls"] == ("zero" if ln["value"] == 0 else "gridline") for ln in lines), "the zero line is marked")
    need(all(ln["y1"] == ln["y2"] and ln["x2"] == chart["width"] and 0 < ln["x1"] < 60 for ln in lines),
         "lines are level and end at the right edge")
    if len(lines) < 2:
        return bad
    step = lines[1]["y1"] - lines[0]["y1"]

    def y(value: float) -> float:
        return lines[0]["y1"] + (value - lines[0]["value"]) * step

    need(step < 0 and all(close(ln["y1"], y(ln["value"])) for ln in lines), "the axis is even and points up")
    band, mid = chart["band"], chart["mid"]
    need(band is not None and close(band["y"], y(c + 1)) and close(band["y"] + band["height"], y(c - 1)),
         "the band runs from the constant minus 1 to the constant plus 1")
    need(band is not None and band["y"] >= 0 and band["y"] + band["height"] <= chart["height"]
         and band["x"] == lines[0]["x1"] and close(band["x"] + band["width"], chart["width"]),
         "the band lies inside the drawing")
    need(mid is not None and close(mid["y1"], y(c)) and mid["y1"] == mid["y2"], "the dashed line is at the constant")
    dots = chart["dots"]
    need([d["row"] for d in dots] == [row["row"] for row in rows], "one dot per row, in order")
    if len(dots) != len(rows) or band is None:
        return bad
    for d, row in zip(dots, rows):
        yes = fits(row, hundredths)
        need(close(d["cy"], y(float(gap(row)))), f"dot of row {row['row']} is at its gap")
        need(d["cls"] == ("dot filled" if yes else "dot open"), f"dot of row {row['row']} is {d['cls']}")
        need((band["y"] - 1e-6 <= d["cy"] <= band["y"] + band["height"] + 1e-6) == yes,
             f"dot of row {row['row']} is inside the band exactly when the row fits")
        need(d["title"] == f"Row {row['row']}, {row['model']}: gap {signed(gap(row), 6)}", f"title {d['title']!r}")
    apart = [b["cx"] - a["cx"] for a, b in zip(dots, dots[1:])]
    need(all(close(x, apart[0]) for x in apart) and apart[0] >= 2 * dots[0]["r"]
         and dots[0]["cx"] - dots[0]["r"] > band["x"] and dots[-1]["cx"] + dots[-1]["r"] < chart["width"],
         "dots are evenly spaced, do not touch and lie inside the drawing")
    expected = list(range(1, 21)) if apart[0] >= 22 else [1, 5, 10, 15, 20]
    labels = chart["rowLabels"]
    need([lb["row"] for lb in labels] == expected and all(lb["text"] == str(lb["row"]) for lb in labels),
         f"row labels {[lb['row'] for lb in labels]}")
    need(all(close(lb["x"], dots[lb["row"] - 1]["cx"]) for lb in labels if 1 <= lb["row"] <= 20)
         and all(b["x"] - a["x"] >= 18 for a, b in zip(labels, labels[1:])), "row labels sit under their dots, apart")
    need(chart["texts"] == ["Gap, in index points", MINUS + "1", *map(str, range(0, 7)), "Row of Figure 10"],
         f"texts {chart['texts']}")
    return bad


def problems(text: str, folder: Path, rows: list[dict]) -> list[str]:
    """Every way in which the page's script disagrees with the fractions worked out here."""
    out = run_harness(text, folder, STEPS)
    bad = []
    if out["selfcheck"]["ok"] != "yes" or ("They equal the gaps that the program which wrote this page stored in it"
                                           not in out["selfcheck"]["text"]):
        bad.append(f"the page's own check says {out['selfcheck']}")
    buttons = ["set-none", "set-low", "set-mid", "set-high"]
    if out["listeners"] != {"range": ["input"], "number": ["change"], "window": ["resize"],
                            "buttons": [[name, ["click"]] for name in buttons]}:
        bad.append(f"listeners {out['listeners']}")
    if out["enabled"] != ["c-range", "c-number", *buttons]:
        bad.append(f"switched on: {out['enabled']}")
    width = 720
    shots = [("start", "start", None, 0, out["start"])] + [
        (name, via, value, expected, shot) for (name, via, value, expected), shot in zip(STEPS, out["steps"])]
    for name, via, value, h, shot in shots:
        if via == "resize":
            width = value
        if via != "start" and shot["called"] != 1:
            bad.append(f"{name}: {shot['called']} listeners were called")
        expected = {
            "constant": h, "status": status(rows, h), "range": str(h), "valuetext": shown(h), "number": shown(h),
            "fits": ["fits" if fits(row, h) else "does not fit" for row in rows],
            "classes": ["t yes" if fits(row, h) else "t no" for row in rows],
        }
        for key, want in expected.items():
            if shot[key] != want:
                bad.append(f"{name}: {key} is {shot[key]!r}, expected {want!r}")
        bad += chart_problems(name, shot["chart"], h, width, rows)
    for find, replace in CHANGED_DATA:
        assert text.count(find) == 1, find
        check = run_harness(text.replace(find, replace), folder, [])["selfcheck"]
        if check["ok"] != "no" or "does not agree with the build" not in check["text"]:
            bad.append(f"with {replace} the page's own check says {check}")
    return bad


@needs_node
def test_page_script_agrees_with_python(text, data, tmp_path):
    assert problems(text, tmp_path, data["figure10"]) == []


@needs_node
def test_the_range_of_the_slider_by_every_step(text, data, tmp_path):
    """All 501 positions of the slider: the rows that fit and the sentence above the chart."""
    rows = data["figure10"]
    steps = [(f"slider {h}", "range", h, h) for h in range(0, 501)]
    out = run_harness(text, tmp_path, steps)
    every = []
    for (_, _, _, h), shot in zip(steps, out["steps"]):
        assert shot["fits"] == ["fits" if fits(row, h) else "does not fit" for row in rows], h
        assert shot["status"] == status(rows, h), h
        if all(fits(row, h) for row in rows):
            every.append(h)
    assert every == list(range(215, 301))


# One change of the script each (tests/page_changes.py). With any of them the comparison above must find
# something.


@needs_node
@pytest.mark.parametrize("find, replace", [c[1:] for c in SCRIPT_CHANGES], ids=[slug(c[0]) for c in SCRIPT_CHANGES])
def test_a_changed_script_is_noticed(find, replace, text, data, tmp_path):
    assert text.count(find) == 1
    assert problems(text.replace(find, replace), tmp_path, data["figure10"]) != []


# --------------------------------------------------------------------------
# The page refuses sentences that are no longer true
# --------------------------------------------------------------------------

def _a(*path, value):
    def change(parts):
        x = parts[1]
        for key in path[:-1]:
            x = x[key]
        x[path[-1]] = value
    return change


def _one_row_fits(parts):
    parts[1]["a1"]["fits"] = [9]


def _gap_of_row_5(parts):
    parts[1]["gaps"][4]["g"] += F(1, 100)


def _average_of_row_1(parts):
    parts[1]["gaps"][0]["M"] += 1


def _same_row_sets_both_ends(parts):
    parts[1]["a3"]["high_set_by"] = parts[1]["a3"]["low_set_by"]


def _alignment_misses_a_row(parts):
    parts[1]["a7"]["fits"] = parts[1]["a7"]["fits"][:-1]


def _release_differs(parts):
    parts[2]["release"]["equal_within_1e-6"] = False


def _board_of_the_paper_date(parts):
    parts[3]["print_date_on_file"] = True


def _two_dates_inexact(parts):
    c = parts[3]
    c["inexact_dates"] = c["inexact_dates"] + c["exact_dates"][-1:]
    c["exact_dates"] = c["exact_dates"][:-1]


def _offsets_coincide(parts):
    for key in ("offset_index", "offset_task_outcome", "offset_tool_use"):
        parts[3]["c3"]["series"][-1][key] = F(1100)


def _no_offset_on_a_third_date(parts):
    parts[3]["c3"]["series"][2]["offset_index"] = None


def _narrow_interval(parts):
    cells = parts[0]["figure10"][0]["cells"]
    cells[INDEX] = (cells[INDEX][0], 3)


def _captured(parts):
    parts[3]["c5"]["captured"] = True


def _no_raw_tool_score_on_the_first_date(parts):
    c = parts[3]
    del c["offsets"][c["dates"][0]]["tool_use_on_raw_bash"]


def _coverage_floor_is_no_whole_percentage(parts):
    parts[2]["release"]["min_coverage"] = 0.985


def _an_old_tool_board_runs_past_the_change(parts):
    parts[3]["files"]["agent_tool_hallucination"]["dates"].append("2026-12-17")


def _no_exception_to_the_stated_slopes(parts):
    parts[3]["post_hoc"]["december_17"]["index_on_blocks"]["exceptions"].clear()


def _six_weights_out_of_reach_in_the_returned_set_only(parts):
    for row in parts[1]["figure8_plot"]["six"]["label_out_of_reach"]:
        row["in_every_best_set"] = False


PAGE_GUARDS = [
    ("with no constant no row of the page fits", _one_row_fits),
    ("the ends of the constant's range are whole hundredths inside the slider", _a("a3", "low", value=F(2151, 1000))),
    ("the page's whole-number gaps equal the gaps of the results", _gap_of_row_5),
    ("the chart's axis holds every gap and the band at both ends of the slider", _a("a1", "max", value=F(7))),
    ("the worked example of row 1 gives the weighted average of the results", _average_of_row_1),
    ("two different rows set the ends of the constant's range", _same_row_sets_both_ends),
    ("the constant of the middle button lies strictly inside the test for every row of the page",
     _a("a3", "low", value=F(5, 2))),
    ("one ratio fits every row of the page", _a("a4", "empty", value=True)),
    ("rounding of the printed tool weights closes no row of the page", _a("a5", 0, "no_solution", value=False)),
    ("free tool weights that fit lie away from Table 4 for Execute and Web retrieval",
     _a("a6", "ranges", "Execute", value=(F(5, 100), F(7, 100)))),
    ("the Alignment Index fits in every row of the page", _alignment_misses_a_row),
    ("the released code returns the weighted mean for every model of the page", _release_differs),
    ("the stored dataset lists no board of the paper's date", _board_of_the_paper_date),
    ("all boards of the page but one fit exactly", _two_dates_inexact),
    ("the page gives an offset of the index on every date but the first two", _no_offset_on_a_third_date),
    ("the three offsets of the page differ on every date where all three are exact", _offsets_coincide),
    ("the files hold a raw tool score exactly on the dates before the change of the tool signals",
     _no_raw_tool_score_on_the_first_date),
    ("the run of the page scores every model on all nine signals with a whole percentage as its floor",
     _coverage_floor_is_no_whole_percentage),
    ("only the bash recovery history is unused and both old tool histories end before the change",
     _an_old_tool_board_runs_past_the_change),
    ("changing weights alone exceeds the assumed allowance of the plot check",
     _a("figure8_plot", "nine", "minimax", value=F(3, 5))),
    ("the highest positions of Figure 7a are the dots of the page rounded to two decimals",
     _a("figure8_plot", "figure7a_rounded_matches", value=19)),
    ("the highest bars of Figures 1a and 6a stand at the dots of the page",
     _a("figure8_plot", "panels_with_bars", "Figure 1a", "max_difference", value=F(1, 1000))),
    ("with signals rounded down or up only nine free weights rounded down fit the dots of the page",
     _a("figure8_plot", "other_rounding", "down", "nine", "fits", value=False)),
    ("an addition and a multiplier exist on the page under rounding down and under rounding up",
     _a("figure8_plot", "other_rounding", "up", "shift", value=(F(3), F(3)))),
    ("the drawn index values of the page lie on both sides of their labels and within half a point",
     _a("figure8_plot", "dot_minus_label", "min", value=F(1, 100))),
    ("the heights of Figure 7a on the page lie on both sides of the labels of Figure 12 and within half a point",
     _a("figure8_plot", "figure7a_heights", "height_minus_label", "max", value=F(-1, 100))),
    ("the weighted heights of Figure 7a on the page lie close to the dots of Figure 11",
     _a("figure8_plot", "figure7a_heights", "max_weighted_error", value=F(1, 100000))),
    ("one printed index of the page is out of reach of every best set of weights",
     _six_weights_out_of_reach_in_the_returned_set_only),
    ("the extra board checks cover the first two dates and one exception on the unmatched date",
     _no_exception_to_the_stated_slopes),
    ("the gap is smaller than every printed half-width of the index", _narrow_interval),
    ("the page says that no same-day capture was made", _captured),
]


def test_every_guard_of_the_page_has_a_test():
    in_source = [key for key, _ in calls(SRC / "page.py")]
    assert sorted(in_source) == sorted(key for key, _ in PAGE_GUARDS)
    assert len({slug(key) for key in in_source}) == len(in_source)


@pytest.mark.parametrize("key, change", PAGE_GUARDS, ids=[slug(key) for key, _ in PAGE_GUARDS])
def test_page_guard(key, change, data, results, released, boards):
    parts = [copy.deepcopy(x) for x in (data, results, released, boards)]
    # Unchanged, the page is written without a stop.
    assert page.body(*parts)
    change(parts)
    with pytest.raises(page.ReportError, match=re.escape(key)):
        page.body(*parts)
