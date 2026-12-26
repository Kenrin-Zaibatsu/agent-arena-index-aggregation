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
        "it too. The gap is small compared with the intervals that Figure 10 prints beside the index: it is "
        "smaller than the half-width of every one of them (±8 to ±38). A shift common to all rows changes no "
        "model's rank. This audit describes the gap and does not explain it, and the estimates behind the scores "
        "were not tested here.")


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
def written(data, results, released, boards) -> str:
    """The full report as the modules under test write it, with its line breaks."""
    return report.markdown(data, results, statements.check(data), released, boards)


@pytest.fixture(scope="module")
def rendered(written) -> str:
    """The same report on one line."""
    return tidy(written)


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


@pytest.fixture(scope="module")
def stage_a_file(data, results) -> dict:
    """The results of the analysis of the PDF as the build writes them to `results/stage_a.json`:
    the text of that file from the modules under test, parsed again."""
    return json.loads(report.json_text(data, results, statements.check(data)))["stage_a"]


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
# The two tables of §4.1, line by line.
TOLERANCE_LINES = ["| Weights allowed to vary | Smallest worst error | Dot tolerance that is enough, after signal rounding |",
                   "|---|---:|---:|",
                   "| Six tools sharing 1/7, each main signal fixed at 2/7 | 0.795416 | 0.295416 |",
                   "| All nine | 0.625281 | 0.125282 |"]
BY_ROUNDING_LINES = ["| Signals rounded | Six tool weights: dot tolerance that is enough | All nine: dot tolerance that is enough |",
                     "|---|---:|---:|",
                     "| To nearest | 0.295416 | 0.125282 |", "| Down | 0.143458 | 0.011307 |", "| Up | 0.564958 | 0.239637 |"]
TOLERANCES, BY_ROUNDING = " ".join(TOLERANCE_LINES), " ".join(BY_ROUNDING_LINES)


def test_the_report_holds_the_section_on_the_dots_once(rendered, results):
    """What `_figure8` writes stands in the report, once, and says how the models of Figure 7a were found."""
    section41 = cut41(rendered)
    assert section41 == tidy(" ".join(report._figure8(results["figure8_plot"])))
    assert rendered.count("What the dots in Figure 8 add") == 1
    assert ("For each row of Figure 11 the build looks among the 73 drawn models for one whose three heights, "
            "weighted 0.5, 0.25 and 0.25 as the paper states, give the row's dot to within 0.0001 point. The signal "
            "labels are not used in this search.") in section41
    assert "The signal labels are used in this search" not in rendered


def test_the_section_on_the_dots_keeps_its_lines(written, results):
    """§4.1 stands in the report line for line: its heading on a line of its own, each table as a block of lines.

    The comparison above reads the report on one line, where a heading run together with its
    paragraph, or a table written as one long line, looks the same as the section as it should be.
    """
    lines = report._figure8(results["figure8_plot"])
    assert all("\n" not in line for line in lines)
    assert written.count("\n".join(lines)) == 1
    in_report = written.split("\n")
    assert lines[:2] == [HEADING41, ""] and in_report.count(HEADING41) == 1
    assert in_report[in_report.index(HEADING41) - 1] == ""
    # A table is a table only as lines of its own, with an empty line before and after.
    for table in (TOLERANCE_LINES, BY_ROUNDING_LINES):
        for where in (lines, in_report):
            assert where.count(table[0]) == 1
            at = where.index(table[0])
            assert where[at:at + len(table)] == table
            assert where[at - 1] == "" and where[at + len(table)] == ""
    # Every other line of the section is a paragraph or empty: no line of it begins a second heading or table.
    tables = TOLERANCE_LINES + BY_ROUNDING_LINES
    assert [line for line in lines[1:] if line.startswith(("#", "|")) and line not in tables] == []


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
    """The counts that the safeguards compare with the number of rows are set to nineteen with it, so
    that only the number itself is at stake. The 20 records of the rows stay as they are."""
    p["n"] = p["figure7a_rounded_matches"] = 19
    p["other_rounding"]["down"]["nine"]["rows_with_index_label"] = 19
    p["figure7a_heights"]["unmatched"] = p["figure7a_heights"]["unmatched"][:2]


def _a_fourth_panel(p):
    p["panels_with_bars"]["Figure 6b"] = dict(p["panels_with_bars"]["Figure 1a"])


def _a_model_for_every_row(p):
    """Every row has its model, so none is without one and there is no distance to the nearest
    model of such a row: the build keeps `None` there. No input of this kind is stopped by its
    condition alone (`mutation_check.BACKED`): without it the sentence that prints that distance fails."""
    seen = p["figure7a_heights"]
    seen["matched"], seen["unmatched"], seen["values"] = list(range(1, 21)), [], 60
    seen["nearest_unmatched"] = None


def _a_row_unaccounted_for(p):
    p["figure7a_heights"]["unmatched"] = p["figure7a_heights"]["unmatched"][:2]


def _no_model_found(p):
    p["figure7a_heights"]["matched"], p["figure7a_heights"]["values"] = [], 0


def _row_19_within_reach_of_nine_weights(p):
    """Six tool weights leave row 19 out of reach and nine leave rows 9 and 12: no row is common to both."""
    p["nine"]["label_out_of_reach"] = [row for row in p["nine"]["label_out_of_reach"] if row["row"] != 19]
    assert {row["row"] for row in p["six"]["label_out_of_reach"]} == {19}
    assert {row["row"] for row in p["nine"]["label_out_of_reach"]} == {9, 12}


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
R_RANGES = "each range of an addition or of a multiplier holds a number with the decimals that are printed"
R_SIDES = "the drawn dots and half-widths lie on both sides of their labels and within half a point"
R_CONTROL = "the control lies within half a point and excludes signals all rounded down and all rounded up"
R_REACH = "no best set of weights under rounding to nearest gives every printed index"
CONTROL = ("figure11", "dot_minus_weighted_labels")
R_HEIGHTS = "the weighted heights of Figure 7a give the dots of Figure 11 for most of its rows"
R_HEIGHT_SIDES = "the heights of Figure 7a lie on both sides of the labels of Figure 12 and within half a point"
BARS = ("panels_with_bars",)
DOWN, UP = ("other_rounding", "down"), ("other_rounding", "up")
SEEN = ("figure7a_heights",)

# Ranges that hold values and none with the decimals they are printed with, four for an addition
# and six for a multiplier: each lies between two neighbouring steps of its last printed decimal. Rounded down the lower end is excluded and
# rounded up the upper end. Entries 1, 3 and 4 are the reader's examples: the addition to nearest and the two ranges under rounding down.
NARROW = {"shift": (F("0.50001"), F("0.50005")), "ratio": (F("1.0000001"), F("1.0000009")),
          ("down", "shift"): (F(0), F("0.00005")), ("down", "ratio"): (F(1), F("1.00000005")),
          ("up", "shift"): (F("2.78351"), F("2.7836")), ("up", "ratio"): (F("1.0023081"), F("1.002309"))}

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
    # For each of the six ranges: one with nothing inside, and one that holds values but none with
    # the decimals printed, so that its two printed ends would pass each other.
    (R_RANGES, 1, "no_addition", _closed("shift")),
    (R_RANGES, 1, "an_addition_between_two_printed_steps", _p("shift", value=NARROW["shift"])),
    (R_RANGES, 2, "no_multiplier", _closed("ratio")),
    (R_RANGES, 2, "a_multiplier_between_two_printed_steps", _p("ratio", value=NARROW["ratio"])),
    (R_RANGES, 3, "no_addition_rounded_down", _closed(*DOWN, "shift")),
    (R_RANGES, 3, "an_addition_rounded_down_between_two_printed_steps", _p(*DOWN, "shift", value=NARROW["down", "shift"])),
    (R_RANGES, 4, "no_multiplier_rounded_down", _closed(*DOWN, "ratio")),
    (R_RANGES, 4, "a_multiplier_rounded_down_between_two_printed_steps", _p(*DOWN, "ratio", value=NARROW["down", "ratio"])),
    (R_RANGES, 5, "no_addition_rounded_up", _closed(*UP, "shift")),
    (R_RANGES, 5, "an_addition_rounded_up_between_two_printed_steps", _p(*UP, "shift", value=NARROW["up", "shift"])),
    (R_RANGES, 6, "no_multiplier_rounded_up", _closed(*UP, "ratio")),
    (R_RANGES, 6, "a_multiplier_rounded_up_between_two_printed_steps", _p(*UP, "ratio", value=NARROW["up", "ratio"])),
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
P_PRINTED = "the range of the addition and that of the multiplier each hold a number with the decimals of the page"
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
    (P_PRINTED, 1, "no_addition", _closed("shift")),
    (P_PRINTED, 1, "an_addition_between_two_printed_steps", _p("shift", value=NARROW["shift"])),
    (P_PRINTED, 2, "no_multiplier", _closed("ratio")),
    (P_PRINTED, 2, "a_multiplier_between_two_printed_steps", _p("ratio", value=NARROW["ratio"])),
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
    # The page names the rows that are out of reach with six tool weights and with nine alike. None is
    # left when the six have none, when the nine have none, and when each has rows and no row is in both.
    (P_REACH, 1, "six_weights_only_in_the_set_returned", _out_of_reach_in_the_returned_set_only("six")),
    (P_REACH, 1, "nine_weights_only_in_the_set_returned", _out_of_reach_in_the_returned_set_only("nine")),
    (P_REACH, 1, "no_row_common_to_both", _row_19_within_reach_of_nine_weights),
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
    # The step is the last printed decimal, also for a large number and for many decimals, where a
    # quotient in binary floating point would lose it.
    large = F(10 ** 11)
    assert (_above(large, 6), _below(large, 6)) == ("100000000000.000001", "99999999999.999999")
    assert (_up(large, 6), _down(large, 6)) == ("100000000000.000000", "100000000000.000000")
    assert (_up(large + F(1, 10 ** 9), 6), _down(large - F(1, 10 ** 9), 6)) == ("100000000000.000001", "99999999999.999999")
    assert (_above(F(1), 17), _below(F(1), 17)) == ("1.00000000000000001", "0.99999999999999999")
    # Around zero and below it, and with no decimals at all.
    assert (_up(F(-3, 1000), 2), _down(F(-3, 1000), 2), _above(F(-1, 4), 2), _below(F(0), 2)) == ("0.00", "-0.01", "-0.24", "-0.01")
    assert (_up(F(13, 2), 0), _down(F(13, 2), 0), _above(F(7), 0), _below(F(7), 0)) == ("7", "6", "8", "6")
    for x in (F(1, 3), F(-1, 3), F(10 ** 11) + F(1, 3), F(5, 10 ** 7)):
        for places in (0, 4, 6, 17):
            step = F(1, 10 ** places)
            assert x <= F(_up(x, places)) < x + step and x - step < F(_down(x, places)) <= x, (x, places)
            assert x < F(_above(x, places)) <= x + step and x - step <= F(_below(x, places)) < x, (x, places)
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


def test_a_range_without_a_number_of_the_printed_decimals_has_no_printed_ends(data, results, released, boards):
    """Each end of a range is rounded inward from its own side. Where the range holds no number with the
    decimals printed, the two printed ends pass each other, and neither lies in the range. A range
    narrower than one printed step can still hold such a number, and is then printed."""
    from wording import _inward, _printable
    assert _inward(F("0.50009"), F("0.50011"), 4) == ("0.5001", "0.5001") and _printable(F("0.50009"), F("0.50011"), 4)
    # The reader's three examples: an addition under rounding down, a multiplier under rounding down
    # and an addition under rounding to nearest.
    for low, high, places, excluded, ends in ((F(0), F("0.00005"), 4, "low", ("0.0001", "0.0000")),
                                              (F(1), F("1.00000005"), 6, "low", ("1.000001", "1.000000")),
                                              (F("0.50001"), F("0.50005"), 4, None, ("0.5001", "0.5000"))):
        assert _inward(low, high, places, excluded) == ends and not _printable(low, high, places, excluded)
        first, last = map(F, ends)
        # Neither printed end lies in the range: the first is past its upper end, and the last is
        # before its lower end, or on it where that end is excluded.
        assert first > high and (last <= low if excluded == "low" else last < low)
    # Where the printed ends are in order, both lie in the range, an excluded end left out.
    for low, high, places, excluded in ((F("2.28344"), F("2.74047"), 4, None), (F("1.78344"), F("2.24047"), 4, "low"),
                                        (F("2.7835"), F("3.2404"), 4, "high"), (F("2.5"), F("2.5"), 4, None),
                                        (F("2.5"), F("2.5001"), 4, "low"), (F("2.4999"), F("2.5"), 4, "high")):
        assert _printable(low, high, places, excluded), (low, high, excluded)
        first, last = map(F, _inward(low, high, places, excluded))
        assert (low < first if excluded == "low" else low <= first) and first <= last
        assert (last < high if excluded == "high" else last <= high)
    # A single point counts only where it has the decimals and is not excluded.
    assert not _printable(F("2.5"), F("2.5"), 4, "low") and not _printable(F("2.5"), F("2.5"), 4, "high")
    assert not _printable(F(1, 3), F(1, 3), 4) and not _printable(F("2.6"), F("2.5"), 4)
    # The reader's example: the question is answered from two counts of steps, also for more decimals
    # than Python will write out as one number. Writing such a number out still stops with an error.
    from wording import _down, _inner, _with_sign
    assert _printable(0, 1, 4500) and _printable(F(1, 3), F(2, 3), 4500) and not _printable(F(1, 3), F(1, 3), 4500)
    assert _inner(F(1, 3), F(2, 3), 1) == (4, 6) and _inner(F("0.50001"), F("0.50005"), 4) == (5001, 5000)
    assert _inner(F("2.5"), F("2.5"), 4, "low") == (25001, 25000) and _inner(F("2.5"), F("2.5"), 4, "high") == (25000, 24999)
    with pytest.raises(ValueError, match="digit"):
        _down(F(1, 3), 4500)
    assert _down(F(1, 3), 4000) == "0." + "3" * 4000
    # A sign in front, as the report prints the two ends of a constant.
    assert [_with_sign(x) for x in ("-5.66", "11.32", "0.00", "-0.01")] == ["\u22125.66", "+11.32", "+0.00", "\u22120.01"]
    # The report and the page stop where they would print such a range.
    for path, way in ((("shift",), "nearest"), (("other_rounding", "down", "ratio"), "down"),
                      (("other_rounding", "up", "shift"), "up")):
        p = copy.deepcopy(results["figure8_plot"])
        _p(*path, value=NARROW[path[-1]] if way == "nearest" else NARROW[way, path[-1]])(p)
        with pytest.raises(report.ReportError, match=re.escape(R_RANGES)):
            report._figure8(p)
    p = copy.deepcopy(results["figure8_plot"])
    p["ratio"] = NARROW["ratio"]
    with pytest.raises(page.ReportError, match=re.escape(P_PRINTED)):
        page._plot_section({"figure8_plot": p}, 20)
    # On the page the two ranges of the other ways of rounding are not printed, and it writes on.
    p = copy.deepcopy(results["figure8_plot"])
    p["other_rounding"]["down"]["shift"] = NARROW["down", "shift"]
    assert page._plot_section({"figure8_plot": p}, 20)
    # The ratio of §4 of the report is printed with five decimals in the same way.
    narrow = copy.deepcopy(results)
    narrow["a4"].update(low=F("1.001741"), high=F("1.001749"))
    assert not narrow["a4"]["empty"]
    with pytest.raises(report.ReportError, match="one ratio with five decimals fits all rows"):
        report.markdown(data, narrow, statements.check(data), released, boards)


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
    # The whole sentence of each short text: which positions of Figure 7a, of how many, against what.
    assert ("Figure 7a draws the index to two decimals. Its highest 20 positions are the 20 dots of Figure 8 rounded "
            "to two decimals, to within 0.00001 point.") in read.text
    assert ("Three other drawings carry the same 20 values. Figure 7a draws the index to two decimals, and its highest "
            "20 positions match the 20 dots rounded to two decimals, to within 0.00001 point.") in readme
    rows = p["rows"]
    assert all(abs(row["figure7a_by_position"] - round(row["centre"], 2)) < F(1, 100000) for row in rows)
    # The 20 positions are the highest of the 73: taken in the order of the rows they fall, as the dots do.
    assert [row["figure7a_by_position"] for row in rows] == sorted((row["figure7a_by_position"] for row in rows), reverse=True)
    assert [row["centre"] for row in rows] == sorted((row["centre"] for row in rows), reverse=True)
    for name, words in (("page", read.text), ("README", readme)):
        assert "lowest 20" not in words and "20 lowest" not in words, name
        # What is sorted is the middles of the bars, and the dots are taken in the order of the rows.
        assert ("Figure 1a and the two panels of Figure 6a headed “All models” draw each model as a dot on a vertical "
                "interval bar. In each of these three panels the 20 highest middles of the bars, in descending order, "
                "lie within 0.00004 point of the 20 dots of Figure 8 in the order of its rows.") in words, name
        assert "agree within" not in words and "agree with these centres within" not in words, name
        assert "Figures 1a and 6a draw each model" not in words and "their 20 highest bars" not in words, name
        assert "taken from the top" not in words and "20 highest bars" not in words, name
    assert sorted(bars) == ["Figure 1a", "Figure 6a, by cost", "Figure 6a, by time"]
    assert [bars[name]["bars"] for name in sorted(bars)] == [71, 67, 67]
    assert "rounded to two decimals" in report_text and "agree within" not in report_text


def test_what_the_texts_say_is_kept_of_the_drawings(results, stage_a_file):
    """The source notes and the README list what `results/stage_a.json` keeps of Figures 1a, 6a, 7a and 8.
    What is kept is looked up in the file as the build writes it, parsed again, and not in the
    results from which it is written."""
    import test_figure8_guards as drawings
    p = stage_a_file["figure8_plot"]

    def number(value):
        return F(value["exact"]) if isinstance(value, dict) else value

    def numbers(value):
        """Every whole number and every exact fraction of a part of the file."""
        if isinstance(value, dict):
            if set(value) == {"exact", "value"}:
                return [F(value["exact"])]
            return [found for item in value.values() for found in numbers(item)]
        if isinstance(value, list):
            return [found for item in value for found in numbers(item)]
        return [F(value)] if isinstance(value, int) and not isinstance(value, bool) else []

    def others(value):
        """What a part of the file holds besides those: a decimal number that stands by itself,
        or a text that can be read as a number."""
        if isinstance(value, dict):
            return [] if set(value) == {"exact", "value"} else [found for item in value.values() for found in others(item)]
        if isinstance(value, list):
            return [found for item in value for found in others(item)]
        if isinstance(value, str):
            try:
                F(value)
            except (ValueError, ZeroDivisionError):
                return []
            return [value]
        return [value] if isinstance(value, float) else []

    def lists(value):
        if isinstance(value, dict):
            return [found for item in value.values() for found in lists(item)]
        if isinstance(value, list):
            return [len(value)] + [found for item in value for found in lists(item)]
        return []

    assert len(p["tick_positions"]) == 3 and len(p["rows"]) == 20
    assert all({"centre", "low", "high", "figure7a_by_position"} <= set(row) for row in p["rows"])
    seen = p["figure7a_heights"]
    assert len(seen["rows"]) == 17 and all(len(row["heights"]) == 3 for row in seen["rows"])
    # The 20 dots of the file are those of the results.
    assert [number(row["centre"]) for row in p["rows"]] == [row["centre"] for row in results["figure8_plot"]["rows"]]
    # Of the 73 positions of Figure 7a the 20 highest are kept, and the position of each matched model:
    # 25 different ones, and no list of all 73. No list of this part of the file is longer than 20.
    # Every number in it is a whole number or an exact fraction, so a position cannot stand in it
    # in another form. The 73 are read from the PDF once more here, and this part of the file,
    # `figure8_plot`, is searched for each of them: it holds those 25 and none of the other 48.
    assert max(lists(p)) == 20 and others(p) == []
    assert others({"a": [1.5, "1449.98", "7/2", {"exact": "1/2", "value": 0.5}, "a name", 3, True]}) == [1.5, "1449.98", "7/2"]
    dots = [row["centre"] for row in results["figure8_plot"]["rows"]]
    drawn = [x for x, _ in figure8._scatter(drawings._stream(1210), dots)[4]]
    assert len(drawn) == len(set(drawn)) == p["figure7a_positions"] == 73
    kept = {number(row["figure7a_by_position"]) for row in p["rows"]} | {number(row["index"]) for row in seen["rows"]}
    assert len(kept) == 25 and kept <= set(drawn) and sorted(drawn, reverse=True)[:20] == [
        number(row["figure7a_by_position"]) for row in p["rows"]]
    assert set(drawn) & set(numbers(p)) == kept
    # For Figures 1a and 6a: per panel a count, a page, two edges and two largest differences, and no bar.
    assert {name: {key: (value if isinstance(value, int) else value["exact"]) for key, value in panel.items()}
            for name, panel in p["panels_with_bars"].items()} == {
        "Figure 1a": {"bars": 71, "page": 3, "left_edge": "7893/250", "right_edge": "1850257700787/10000000000",
                      "max_difference": "4203789231/650945778237248", "max_tick_error": "25/4915552"},
        "Figure 6a, by cost": {"bars": 67, "page": 13, "left_edge": "135279/4000", "right_edge": "13797113/100000",
                               "max_difference": "43361625256/1181418334197075", "max_tick_error": "100/3092739"},
        "Figure 6a, by time": {"bars": 67, "page": 13, "left_edge": "15018753/100000", "right_edge": "25433891/100000",
                               "max_difference": "43361625256/1181418334197075", "max_tick_error": "100/3092739"}}
    assert sorted(p["figure11"]) == ["dot_minus_label", "dot_minus_weighted_labels", "half_width_minus_label"]
    provenance, readme = hand_written("paper/PROVENANCE.md"), hand_written("README.md")
    assert ("`results/stage_a.json` records under `stage_a.figure8_plot` the tick positions and the 20 calibrated "
            "rows of Figure 8, the 20 highest of the 73 positions of Figure 7a and the heights of its 17 matched "
            "models, summaries of the comparisons for Figures 1a, 6a and 11 (counts, largest differences and the "
            "two edges between which each panel of Figures 1a and 6a was read, not each bar or tick) and the "
            "optimization certificates.") in provenance
    assert ("`stage_a.figure8_plot` in `results/stage_a.json` holds the ticks and the 20 rows read from Figure 8, "
            "the 20 highest positions of Figure 7a and the heights of its 17 matched models, summaries of the "
            "comparisons for Figures 1a, 6a and 11, the best shares and the exact bounds") in readme
    for name, words in (("source notes", provenance), ("README", readme)):
        assert "all 73 positions" not in words and "each of the 73" not in words, name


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
    assert (len(others), len(taken_out)) == (16, 4)
    assert ("Of the sixteen other safeguards of `src/report.py` it takes out four. The other twelve have no test "
            "that makes them stop.") in hand_written("README.md")
    assert ("Of the sixteen guards of `src/report.py` outside that section, four are taken out by entries typed "
            "below; the other twelve have no test") in " ".join(mutation_check.__doc__.split())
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


# The five conditions that something else backs, with how the cases written for each of them end. They
# are written out here and are not taken from the check.
NAMED = {
    "plot condition 1 removed: expected 20 dots, bars and labels":
        (("another safeguard stopped", "dot and bar rows do not align"),),
    "plot condition 2 removed: expected 20 dots, bars and labels":
        (("another safeguard stopped", "dot and bar rows do not align"),),
    "plot condition 1 removed: Figure 7a panels disagree": (("an error", "KeyError in figure8._scatter"),),
    "plot condition 1 removed: every share is fixed and none is left to choose":
        (("an error", "ValueError in figure8._minimax"),),
    "report condition 1 removed: the weighted heights of Figure 7a give the dots of Figure 11 for most of its rows":
        (("an error", "TypeError in wording._floor"),),
}


def test_the_planted_fault_check_takes_out_every_outermost_condition():
    """What the README calls one condition, and that the list of removals holds each of them with its own test case."""
    import builtins
    import importlib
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
                 for key, number, whole, changed in joined]
    found = [(name, find, replace, tests) for _, name, find, replace, tests in mutation_check.clause_mutations()]
    assert found == expected
    # Counted here by file, so that a shorter list is seen: the requirements of the two sections, and
    # every alternative of every stop of the Figure 8 check, the stops with a single one among them.
    by_file = {name: sum(1 for entry in found if entry[0] == name) for name in ("report.py", "page.py", "figure8.py")}
    assert by_file == {"report.py": 55, "page.py": 27, "figure8.py": 44}
    assert (len({key for key, _, _, _ in joined}), len(several)) == (33, 8)
    assert sum(1 for key, _, _, _ in joined if key in several) == 19
    # Each removal changes the text it is taken from, and no two are alike.
    assert all(find != replace for _, find, replace, _ in found) and len(set(found)) == len(found)
    # Only outermost conditions are separated. A stop whose one condition is built with `and` counts as one.
    stops_of = {key: [number for k, number, _, _ in joined if k == key] for key, _, _, _ in joined}
    for key in ("a model of Figures 8 and 12 stands at another index in Figure 7a",
                "the two answers about the excluded end of a fit disagree"):
        assert stops_of[key] == [1], key
    # The four conditions of `_both_sides` are a helper's, not a safeguard's: four typed entries take them out.
    spread = [label for label, name, _, _, _ in mutation_check.MUTATIONS if name == "wording.py" and label.startswith("a spread")]
    assert len(spread) == 4
    readme = hand_written("README.md")
    for sentence in (
            "Its rule stands in full at the top of `tests/mutation_check.py`; what follows is its outline.",
            "The tests write down which of them were selected for a change and what each did, and the check reads "
            "that record.",
            "It first runs the whole suite on the unchanged copy, where every test must pass or be skipped. A change "
            "counts only if every selected test has a result and no other test has one, so a run that ends early "
            "does not count, and only through a test that passed on the unchanged copy and fails under the change.",
            "An error in a fixture, before the call of a selected test or after it, keeps a change from counting, "
            "whatever the test itself did.",
            "it also takes out one condition at a time: each alternative that a stop of the Figure 8 check joins "
            "with `or`, and each requirement that a safeguard of the two sections joins with `and`.",
            "Only the outermost conditions are separated; one that is itself built from several is taken out as "
            "one, and a safeguard with a single condition has that one.",
            "Such a removal counts only if the tests selected for it are exactly the cases written for that "
            "condition and each of them then fails because nothing stopped: pytest reports that the error the case "
            "waits for did not come.",
            "Five conditions have no case of that kind: with one of them gone, an input that makes it hold is "
            "still stopped. For a count of dots or of bars other than 20 in Figure 8 the next safeguard stops. "
            "For panels of Figure 7a that disagree, and for a fit in which no share is left free, the code fails "
            "with an error or a later safeguard stops, depending on the input. The fifth is the report's "
            "requirement that not every row of Figure 11 has its model in Figure 7a: there the code fails with an "
            "error for the results as the build stores them, not for every made-up input. The check names how the "
            "cases written for each of the five end, by the message of the later safeguard or by the name of the "
            "error and the function in which it arises, and for them the removal counts when every case fails in "
            "exactly the way named. A failure in any other way is printed as such and does not count.",
            "Where a safeguard is taken out whole, one failing test among those selected for it is enough, also "
            "when another of them was skipped.",
            "Under each change the check prints every selected test that did not pass or that met an error after "
            "its call, with what pytest reported of how it ended. The check reads those reports and does not look "
            "into a test, so they show how a test ended and not why.",
            "Where a stop of the Figure 8 check has a single condition, taking it out whole and taking out its "
            "condition are the same change to the code, made by two entries; the last line of the output counts "
            "both the entries and the different changes.",
            "The four conditions of the helper that asks a spread to lie on both sides of zero and within half a "
            "point are taken out by four entries of their own."):
        assert sentence in readme, sentence
    assert "each condition by itself" not in readme and "prints how each case failed" not in readme
    # The conditions that something else backs: each is a condition of the source, and what is named
    # for it is the message of another safeguard of the same file, or an error with the function of
    # `src/` in which it arises.
    backed = mutation_check.BACKED
    assert sorted(backed) == [
        ("plot", "Figure 7a panels disagree", 1),
        ("plot", "every share is fixed and none is left to choose", 1),
        ("plot", "expected 20 dots, bars and labels", 1), ("plot", "expected 20 dots, bars and labels", 2),
        ("report", "the weighted heights of Figure 7a give the dots of Figure 11 for most of its rows", 1)]
    in_source = {"plot": {(key, number) for key, number, _, _ in joined},
                 "report": {(key, number) for key, number, _, _ in require_clauses(SRC / "report.py", "_figure8")}}
    assert all((key, number) in in_source[place] for place, key, number in backed)
    messages = {key for key, _, _ in stops(path, "PlotError")}
    for (place, key, _), ways in backed.items():
        assert ways and len(set(ways)) == len(ways)
        for kind, what in ways:
            assert kind in (mutation_check.OTHER, mutation_check.ERROR), key
            if kind == mutation_check.OTHER:
                assert place == "plot" and what in messages and what != key, key
            else:
                error, _, where = what.partition(" in ")
                module, _, function = where.partition(".")
                assert issubclass(getattr(builtins, error), Exception), key
                assert (SRC / f"{module}.py").is_file() and callable(getattr(importlib.import_module(module), function)), key
    assert sum(1 for ways in backed.values() for kind, _ in ways if kind == mutation_check.ERROR) == 3
    assert {f"{place} condition {number} removed: {key}": ways for (place, key, number), ways in backed.items()} == NAMED
    # The kind of error that the cases of each place wait for: the classes of the code, by their names.
    assert mutation_check.WAITED_FOR == {"plot": figure8.PlotError.__name__, "report": report.ReportError.__name__,
                                         "page": page.ReportError.__name__}
    assert ("a case for each outermost condition of each safeguard of the Figure 8 check"
            in hand_written("CREDITS.md"))
    # The numbered cases of the Figure 8 check are the cases of these removals: one or more for every
    # condition, and a case numbered 0 for none of them.
    import test_figure8_guards
    numbered = {(key, number) for key, number, _, _ in test_figure8_guards.CASES if number}
    assert numbered == in_source["plot"]
    assert "A case with a condition number is made so that nothing else stops it" in test_figure8_guards.__doc__


def _record(outcome="failed", when="call", raised="", message="", inside="", inside_message="", where="", after=""):
    """What `tests/conftest.py` writes down for one test."""
    return {"when": when, "outcome": outcome, "raised": raised, "message": message,
            "inside": inside, "inside_message": inside_message, "where": where, "after": after}


def test_the_planted_fault_check_tells_how_a_test_ended():
    """From the record of one test: passed, skipped, stopped by nothing, by another safeguard, by an assertion or by an error."""
    import mutation_check as m
    assert m.how(_record("passed")) == (m.PASSED, "")
    assert m.how(_record("skipped", when="setup", raised="Skipped", message="no PDF")) == (m.SKIPPED, "")
    assert m.how(_record("skipped", raised="Skipped", message="in its call")) == (m.SKIPPED, "")
    assert m.how(_record(when="setup", raised="ValueError", message="in a fixture")) == (m.BEFORE, "ValueError")
    assert m.how(_record(when="teardown", raised="OSError", message="in a fixture", after="OSError")) == (m.AFTER, "OSError")
    # Nothing stopped: with the kind of error that was waited for, as pytest names it now and as it did before.
    assert m.how(_record(raised="Failed", message="DID NOT RAISE PlotError")) == (m.NOTHING, "PlotError")
    assert m.how(_record(raised="Failed", message="DID NOT RAISE <class 'wording.ReportError'>")) == (m.NOTHING, "ReportError")
    assert m.how(_record(raised="Failed", message="DID NOT RAISE")) == (m.NOTHING, "")
    assert (m.waited_for("DID NOT RAISE KeyError"), m.waited_for("DID NOT RAISE <class 'KeyError'>")) == ("KeyError", "KeyError")
    mismatch = "Regex pattern did not match.\n  Expected regex: 'missing\\\\ or'\n  Actual message: 'inconsistent tick spacing'"
    # The error that stopped is taken as pytest keeps it, not from the text of pytest's own message.
    assert m.how(_record(raised="AssertionError", message=mismatch, inside="PlotError",
                         inside_message="dot outside bar")) == (m.OTHER, "dot outside bar")
    # Without it (an older pytest), from the text: as pytest prints it now and as it printed it before.
    assert m.how(_record(raised="AssertionError", message=mismatch)) == (m.OTHER, "inconsistent tick spacing")
    older = "Regex pattern did not match.\n Regex: 'a'\n Input: 'dot outside bar'"
    assert m.how(_record(raised="AssertionError", message=older)) == (m.OTHER, "dot outside bar")
    assert m.how(_record(raised="AssertionError", message="assert 1 == 2")) == (m.ASSERTION, "")
    # An error is named with the function of the code in which it arose, where it arose in the code.
    assert m.how(_record(raised="KeyError", message="'k'")) == (m.ERROR, "KeyError")
    assert m.how(_record(raised="KeyError", message="'k'", where="figure8._scatter")) == (m.ERROR, "KeyError in figure8._scatter")
    # A failure that only quotes the words of a missing stop is no missing stop.
    assert m.how(_record(raised="AssertionError", message="assert 'DID NOT RAISE' in text")) == (m.ASSERTION, "")
    # What came after the call does not change how the call is read; it is kept beside it.
    assert m.how(_record(raised="KeyError", message="'k'", after="OSError")) == (m.ERROR, "KeyError")
    assert m.how(_record("passed", after="OSError")) == (m.PASSED, "")


def _run_of(*cases, code=1, without_result=0, summary="made up", tests=None, after=None):
    """A run in which the selected tests ended like this, the last `without_result` of them not at
    all. `tests` names them; without it they get made-up names. `after` gives, by the place of a
    test among them, the error that it met after its call."""
    import mutation_check as m
    if tests is None:
        tests = tuple(f"tests/test_x.py::test_x[case{number}]" for number in range(len(cases) + without_result))
    assert len(tests) == len(cases) + without_result
    return m.Run(code, summary, tuple(tests), dict(zip(tests, cases)),
                 {tests[place]: error for place, error in (after or {}).items()})


def test_the_planted_fault_check_counts_only_a_run_of_every_selected_test():
    """A change is caught by a failing test only if every selected test has a result and no other
    test has one; a removal of one condition, only if each of them failed because the error waited
    for did not come; a backed one, only in the way named. An error after a test keeps a run from
    counting, and so does a failure of a test that did not pass on the unchanged copy."""
    import mutation_check as m
    nothing, passed, skipped = (m.NOTHING, "PlotError"), (m.PASSED, ""), (m.SKIPPED, "")
    other, crash = (m.OTHER, "dot and bar rows do not align"), (m.ERROR, "KeyError in figure8._scatter")
    full = _run_of(nothing, nothing, nothing, nothing)
    assert m.unfinished(full) == [] and m.strays(full) == [] and m.caught(full) and m.independent(full, "PlotError")
    # The kind of error that did not come is part of it.
    assert not m.independent(full, "ReportError") and not m.independent(full, "")
    assert not m.independent(_run_of(nothing, (m.NOTHING, "")), "PlotError")
    assert not m.independent(_run_of(nothing, (m.NOTHING, "KeyError")), "PlotError")
    # The reader's example: four tests selected, and the run stopped after the first failure.
    early = _run_of(nothing, without_result=3)
    assert len(m.unfinished(early)) == 3 and not m.caught(early) and not m.independent(early, "PlotError")
    assert not m.backed(_run_of(other, without_result=1), (other,))
    # Any failure in a call catches a change; one that takes out a condition asks more.
    for run in (_run_of(nothing, passed), _run_of(nothing, skipped), _run_of(nothing, other), _run_of(crash),
                _run_of((m.ASSERTION, ""))):
        assert m.caught(run) and not m.independent(run, "PlotError"), run.cases
    assert not m.independent(_run_of(nothing, nothing, without_result=1), "PlotError")
    # Not caught: nothing failed, nothing was selected, an error before a test, or pytest did not end as after failures.
    assert not m.caught(_run_of(passed, passed, code=0)) and not m.caught(_run_of(code=1))
    assert not m.caught(_run_of(nothing, (m.BEFORE, "ValueError"))) and not m.caught(_run_of(passed, skipped, code=0))
    assert not m.caught(_run_of(nothing, (m.AFTER, "OSError")))
    assert not m.caught(_run_of(nothing, code=2)) and not m.caught(_run_of(nothing, code=0))
    # An error after a test, whatever the test itself did: failed, was skipped or passed. Without
    # that error each of these runs counts, because the first test failed.
    for case in (nothing, crash, skipped, passed):
        assert m.caught(_run_of(nothing, case))
        for place in (0, 1):
            run = _run_of(nothing, case, after={place: "OSError"})
            assert not m.caught(run) and not m.independent(run, "PlotError") and not m.backed(run, (nothing, case)), (case, place)
    assert m.independent(_run_of(nothing, nothing), "PlotError")
    # A result of a test that was not selected, a test selected twice, an error after a test that was not selected.
    assert m.caught(m.Run(1, "made up", ("a",), {"a": nothing}))
    for run, extra in ((m.Run(1, "made up", ("a",), {"a": passed, "b": nothing}), ["b"]),
                       (m.Run(1, "made up", ("a",), {"a": nothing, "b": nothing}), ["b"]),
                       (m.Run(1, "made up", ("a",), {"a": nothing, "b": passed}), ["b"]),
                       (m.Run(1, "made up", ("a", "a"), {"a": nothing}), ["a"]),
                       (m.Run(1, "made up", ("a",), {"a": nothing}, {"b": "OSError"}), ["b"])):
        assert m.strays(run) == extra and not m.caught(run) and not m.independent(run, "PlotError"), run
        assert not m.backed(run, (nothing, passed))
    # Against the unchanged copy: a failure counts only for a test that passed there.
    run = _run_of(nothing, nothing)
    first, second = run.selected
    both = {first: m.PASSED, second: m.PASSED}
    assert m.caught(run, both) and m.independent(run, "PlotError", both) and m.backed(run, (nothing,), both)
    one_skipped = {first: m.PASSED, second: m.SKIPPED}
    assert m.caught(run, one_skipped) and not m.independent(run, "PlotError", one_skipped)
    assert not m.backed(run, (nothing,), one_skipped)
    assert not m.caught(run, {first: m.SKIPPED, second: m.SKIPPED}) and not m.caught(run, {})
    assert not m.caught(_run_of(passed, nothing), one_skipped) and m.caught(_run_of(nothing, passed), one_skipped)
    # Backed: every test in exactly one of the ways named. The message is compared whole, and an
    # error with the function in which it arose.
    assert m.backed(_run_of(other, other), (other,)) and m.backed(_run_of(crash), (crash,))
    assert m.backed(_run_of(other, crash), (other, crash))
    for run in (_run_of(other, nothing), _run_of(other, passed), _run_of(other, skipped), _run_of(crash),
                _run_of((m.OTHER, "it is not true that dot and bar rows do not align here")),
                _run_of((m.OTHER, "dot outside bar")), _run_of((m.ERROR, "TypeError"))):
        assert not m.backed(run, (other,)), run.cases
    for elsewhere in ((m.ERROR, "TypeError in figure8._scatter"), (m.ERROR, "KeyError"),
                      (m.ERROR, "KeyError in figure8._minimax"), (m.ERROR, "KeyError in figure8._scatter and more")):
        assert not m.backed(_run_of(elsewhere), (crash,)), elsewhere


def test_the_planted_fault_check_applies_its_rule_to_each_change(tmp_path):
    """`_one` and `check` with made-up runs: what is asked of a change depends on what the plan says of it."""
    from collections import Counter
    import mutation_check as m
    plan = m.scheduled()
    assert len({entry[0] for entry, _, _ in plan}) == len(plan)
    by_label = {entry[0]: (entry, alone, ways) for entry, alone, ways in plan}
    # The plan: every removal of one condition is marked as such, and nothing else is.
    conditions = {label for label, _, _, _, _ in m.clause_mutations()}
    assert {label for label, (_, alone, _) in by_label.items() if alone} == conditions and len(conditions) == 126
    # What the plan names for the five backed conditions, against the list written out above.
    assert {label: ways for label, (_, _, ways) in by_label.items() if ways} == NAMED
    assert set(NAMED) <= conditions
    assert [entry for entry, _, _ in plan] == (m.MUTATIONS + m.guard_mutations() + m.section_guard_mutations()
                                               + m.plot_guard_mutations() + m.clause_mutations() + m.script_mutations())
    assert [entry for entry, _, _ in m.scheduled(node=False)] == [entry for entry, _, _ in plan][:-len(m.script_mutations())]
    # An entry is one run. Two entries can make the same change to the code: a stop of the Figure 8
    # check with a single condition is taken out whole and as its one condition, and nothing else is
    # made twice.
    times = Counter((name, find, replace) for (_, name, find, replace, _), _, _ in plan)
    assert (len(plan), len(times), max(times.values())) == (439, 414, 2)
    twice = {}
    for (label, name, find, replace, _), _, _ in plan:
        if times[name, find, replace] == 2:
            twice.setdefault((name, find, replace), []).append(label)
    joined = stop_clauses(SRC / "figure8.py", "PlotError")
    single_stops = [key for key, _, _ in stops(SRC / "figure8.py", "PlotError")
                    if [number for k, number, _, _ in joined if k == key] == [1]]
    assert len(single_stops) == 25
    assert sorted(twice.values()) == sorted([f"plot guard removed: {key}", f"plot condition 1 removed: {key}"]
                                            for key in single_stops)
    typed = by_label["K4 accepts decimals"]
    whole = by_label["plot guard removed: dot outside bar"]
    single = by_label["plot condition 1 removed: dot outside bar"]
    several = by_label["report condition 1 removed: the drawn dots and half-widths lie on both sides of their "
                       "labels and within half a point"]
    counted = by_label["plot condition 1 removed: expected 20 dots, bars and labels"]
    looked_up = by_label["plot condition 1 removed: Figure 7a panels disagree"]
    assert (typed[1:], whole[1:]) == ((False, ()), (False, ()))
    assert (single[1:], several[1:]) == ((True, ()), (True, ()))
    assert counted[1:] == (True, ((m.OTHER, "dot and bar rows do not align"),))
    assert looked_up[1:] == (True, ((m.ERROR, "KeyError in figure8._scatter"),))
    meant = m.cases_meant()

    def cases_of(planned):
        """The tests written for a removal of one condition, by the names that pytest gives them."""
        return tuple(sorted(meant[planned[0][0]]))

    assert [len(cases_of(planned)) for planned in (single, several, counted, looked_up)] == [1, 4, 1, 1]
    passed, skipped = (m.PASSED, ""), (m.SKIPPED, "")
    no_plot_stop, no_report_stop = (m.NOTHING, "PlotError"), (m.NOTHING, "ReportError")
    other, crash = (m.OTHER, "dot and bar rows do not align"), (m.ERROR, "KeyError in figure8._scatter")
    asked = []

    def answer(run):
        def made_up(copy, tests):
            # What the copy holds at this moment: the next change is made in the same folder.
            asked.append((copy, tests, {path.name: path.read_text(encoding="utf-8") for path in copy.glob("*.py")}))
            return run
        return made_up

    def one(planned, run, before=None):
        return m._one(tmp_path / "project", *planned, run=answer(run), before=before)

    # A typed change and a safeguard taken out whole: any failure in a call counts.
    for planned in (typed, whole):
        for run in (_run_of(no_plot_stop), _run_of(other, passed), _run_of(crash, skipped)):
            ok, said = one(planned, run)
            assert ok and said.startswith("caught"), (planned[0][0], said)
        assert one(planned, _run_of(passed, code=0))[1].startswith("NOT CAUGHT")
        # The reader's case: the test failed, and then an error came where its fixture was put away.
        ok, said = one(planned, _run_of(no_plot_stop, after={0: "OSError"}))
        assert not ok and said.splitlines() == [
            f"NOT CAUGHT   {planned[0][0]}  [made up]",
            "                 nothing stopped: PlotError; then an error after the test: OSError  <-  tests/test_x.py::test_x[case0]"]
        # Such an error is printed for a test that passed as well, and for one that was skipped.
        ok, said = one(planned, _run_of(no_plot_stop, passed, skipped, after={1: "OSError", 2: "KeyError"}))
        assert not ok and said.splitlines()[1:] == [
            "                 nothing stopped: PlotError  <-  tests/test_x.py::test_x[case0]",
            "                 passed; then an error after the test: OSError  <-  tests/test_x.py::test_x[case1]",
            "                 skipped; then an error after the test: KeyError  <-  tests/test_x.py::test_x[case2]"]
        # A failure of a test that was not selected is no failure of the tests named for the change.
        ok, said = one(planned, m.Run(1, "made up", ("a",), {"a": passed, "b": no_plot_stop}))
        assert not ok and said.splitlines() == [f"NOT AS SELECTED  {planned[0][0]}  [made up]",
                                                "                 not selected, nothing stopped: PlotError  <-  b"]
        ok, said = one(planned, m.Run(1, "made up", ("a", "a"), {"a": no_plot_stop}))
        assert not ok and said.splitlines() == [f"NOT AS SELECTED  {planned[0][0]}  [made up]",
                                                "                 nothing stopped: PlotError  <-  a",
                                                "                 selected more than once  <-  a"]
        ok, said = one(planned, m.Run(1, "made up", ("a",), {"a": no_plot_stop}, {"b": "OSError"}))
        assert not ok and said.splitlines()[2:] == [
            "                 not selected, no result; then an error after the test: OSError  <-  b"]
        # A failure counts for a test that passed on the unchanged copy, and for no other.
        run = _run_of(no_plot_stop, passed)
        failing, passing = run.selected
        assert one(planned, run, before={failing: m.PASSED, passing: m.PASSED})[0]
        assert one(planned, run, before={failing: m.PASSED, passing: m.SKIPPED})[0]
        for before in ({failing: m.SKIPPED, passing: m.PASSED}, {passing: m.PASSED}, {}):
            ok, said = one(planned, run, before=before)
            assert not ok and said.startswith("NOT CAUGHT "), before
    # The change was made in the copy that the tests were run against, and the tests named for it were asked for.
    copy, tests, files = asked[0]
    entry = typed[0]
    assert tests == entry[4] and copy == tmp_path / "project" / "src"
    for path in SRC.glob("*.py"):
        unchanged = path.read_text(encoding="utf-8")
        if path.name == entry[1]:
            assert unchanged.count(entry[2]) == 1 and files[path.name] == unchanged.replace(entry[2], entry[3]) != unchanged
        else:
            assert files[path.name] == unchanged, path.name
    # One condition, of a safeguard with one condition and of one with several: the tests selected are
    # the cases written for it, every one of them failed, and each because the error waited for did not come.
    for planned, nothing in ((single, no_plot_stop), (several, no_report_stop)):
        names = cases_of(planned)
        ok, said = one(planned, _run_of(*[nothing] * len(names), tests=names))
        assert ok and said.splitlines() == [f"caught       {planned[0][0]}  [made up]"] + [
            f"                 nothing stopped: {nothing[1]}  <-  {name}" for name in names]
        # Another kind of error was waited for, or pytest did not say which.
        for absent in ((m.NOTHING, "KeyError"), (m.NOTHING, "")):
            ok, said = one(planned, _run_of(*[absent] * len(names), tests=names))
            assert not ok and said.startswith("NOT ALONE "), said
        # Other tests than the cases written for the condition: made-up ones, one more, or (below) one fewer.
        for run in (_run_of(*[nothing] * len(names)),
                    _run_of(*[nothing] * (len(names) + 1), tests=(*names, "tests/test_x.py::test_another"))):
            ok, said = one(planned, run)
            assert not ok and said.startswith("NOT THE CASES MEANT "), said
        assert one(planned, _run_of(code=5))[1].startswith("INCOMPLETE ")          # nothing selected at all
        # A case that was skipped on the unchanged copy shows nothing about its condition.
        before = dict.fromkeys(names, m.PASSED)
        assert one(planned, _run_of(*[nothing] * len(names), tests=names), before=before)[0]
        ok, said = one(planned, _run_of(*[nothing] * len(names), tests=names), before={**before, names[-1]: m.SKIPPED})
        assert not ok and said.startswith("NOT ALONE " if len(names) > 1 else "NOT CAUGHT "), said
    names, nothing = cases_of(several), no_report_stop
    for last in (other, crash, passed, skipped):
        ok, said = one(several, _run_of(nothing, nothing, nothing, last, tests=names))
        assert not ok and said.startswith("NOT ALONE "), said
    # Which test ended how is printed for every test that did not pass.
    ok, said = one(several, _run_of(nothing, passed, nothing, other, tests=names))
    assert said.splitlines()[1:] == [
        f"                 nothing stopped: ReportError  <-  {names[0]}",
        f"                 nothing stopped: ReportError  <-  {names[2]}",
        f"                 another safeguard stopped: dot and bar rows do not align  <-  {names[3]}"]
    ok, said = one(several, _run_of(nothing, nothing, nothing, tests=names[:3]))
    assert not ok and said.startswith("NOT THE CASES MEANT "), said
    # The reader's example: the run ended after the first of four.
    ok, said = one(several, _run_of(nothing, without_result=3, tests=names, summary="1 failed, 427 deselected in 17.90s"))
    assert not ok and said.startswith("INCOMPLETE ") and "[1 failed, 427 deselected in 17.90s]" in said
    assert said.count("no result  <-  ") == 3 and said.count("nothing stopped: ReportError  <-  ") == 1
    # An error after one of the four cases.
    ok, said = one(several, _run_of(nothing, nothing, nothing, nothing, tests=names, after={3: "OSError"}))
    assert not ok and said.startswith("NOT CAUGHT ") and said.count("; then an error after the test: OSError  <-  ") == 1
    # A backed condition: only the way named.
    assert one(counted, _run_of(other, tests=cases_of(counted)))[0]
    assert one(looked_up, _run_of(crash, tests=cases_of(looked_up)))[0]
    for planned, case in ((counted, no_plot_stop), (counted, crash),
                          (counted, (m.OTHER, "it is not true that dot and bar rows do not align here")),
                          (looked_up, other), (looked_up, (m.ERROR, "TypeError in figure8._scatter")),
                          (looked_up, (m.ERROR, "KeyError")), (looked_up, (m.ERROR, "KeyError in figure8._minimax")),
                          (looked_up, no_plot_stop)):
        ok, said = one(planned, _run_of(case, tests=cases_of(planned)))
        assert not ok and said.startswith("NOT AS NAMED "), said
    assert one(counted, _run_of(passed, code=0, tests=cases_of(counted)))[1].startswith("NOT CAUGHT ")
    assert one(counted, _run_of(without_result=1, tests=cases_of(counted)))[1].startswith("INCOMPLETE ")
    assert one(counted, _run_of(other))[1].startswith("NOT THE CASES MEANT ")
    # A change whose text is not in the file is not made and not counted.
    gone = (("made up", "figure8.py", "no such line of code", "pass", "test_x"), False, ())
    assert one(gone, _run_of(no_plot_stop)) == (False, "NOT APPLIED  made up: the text was found 0 times")
    # `check` gives every change of a plan to `_one` with what the plan says of it, and keeps the order.
    some = [typed, single, counted, looked_up, several]
    answers = {typed[0][4]: _run_of(other), **{planned[0][4]: _run_of(*[other] * len(cases_of(planned)), tests=cases_of(planned))
                                                for planned in some[1:]}}
    del asked[:]

    def by_its_tests(copy, tests):
        asked.append((copy, tests))
        return answers[tests]

    results = m.check(some, [tmp_path / "a", tmp_path / "b"], run=by_its_tests)
    assert [ok for ok, _ in results] == [True, False, True, False, False]
    for (_, said), verdict in zip(results, ("caught", "NOT ALONE", "caught", "NOT AS NAMED", "NOT ALONE"), strict=True):
        assert said.startswith(verdict + " "), said
    assert [said.splitlines()[0].split("  [")[0].split("  ", 1)[1].strip() for _, said in results] == [
        entry[0] for entry, _, _ in some]
    assert sorted(tests for _, tests in asked) == sorted(entry[4] for entry, _, _ in some)
    assert {copy.parent.name for copy, _ in asked} == {"a", "b"}
    # It also passes on how each test ended on the unchanged copy.
    everything = [name for run in answers.values() for name in run.selected]
    assert [ok for ok, _ in m.check(some, [tmp_path / "a"], run=by_its_tests,
                                    before=dict.fromkeys(everything, m.PASSED))] == [True, False, True, False, False]
    assert [said.split("  ")[0] for _, said in m.check(some, [tmp_path / "a"], run=by_its_tests,
                                                       before=dict.fromkeys(everything, m.SKIPPED))] == ["NOT CAUGHT"] * 5


def test_the_planted_fault_check_gives_its_whole_plan_to_the_rule(monkeypatch, capsys):
    """`main` itself, with a made-up run of the unchanged copy and a stand-in for `check` that writes
    down what it is given: the whole plan as `scheduled` returns it, the stand-in project folders
    and how each test ended on the unchanged copy."""
    import mutation_check as m
    node = bool(shutil.which("node"))
    whole_plan = m.scheduled(node)
    passed, skipped = (m.PASSED, ""), (m.SKIPPED, "")
    unchanged = _run_of(passed, passed, skipped, code=0, summary="2 passed, 1 skipped")
    given, refused = [], []

    def recorded(plan, projects, run=None, before=None):
        given.append((plan, [project.name for project in projects], run, before))
        return [(entry[0] not in refused, f"seen  {entry[0]}") for entry, _, _ in plan]

    monkeypatch.setattr(m, "NEEDED", [])
    monkeypatch.setattr(m, "check", recorded)
    monkeypatch.setattr(m, "_run", lambda copy, tests, options=(), root=None: unchanged)
    assert m.main() == 0
    out = capsys.readouterr().out.splitlines()
    (plan, projects, run, before), = given
    assert plan == whole_plan and len(plan) == (439 if node else 439 - len(SCRIPT_CHANGES))
    assert projects == ["project0", "project1", "project2", "project3"] and m.WORKERS == 4 and run is None
    assert before == dict(zip(unchanged.selected, (m.PASSED, m.PASSED, m.SKIPPED)))
    assert "unchanged copy: 2 passed, 1 skipped" in out[:2]
    assert [line for line in out if line.startswith("seen  ")] == [f"seen  {entry[0]}" for entry, _, _ in whole_plan]
    assert out[-2:] == [
        "126 of the entries take out one condition; each of those counts only if the tests selected are the cases "
        "written for it and each failed because nothing stopped, or for the 5 conditions that BACKED names, in the "
        "way named there",
        f"{len(plan)} of {len(plan)} entries were caught; the entries make {len(plan) - 25} different changes to "
        "the code, 25 of them by more than one entry"]
    # One entry that does not count, anywhere in the plan, and the check ends with an error.
    for entry, _, _ in (whole_plan[0], whole_plan[len(whole_plan) // 2], whole_plan[-1]):
        refused[:] = [entry[0]]
        assert m.main() == 1
        assert capsys.readouterr().out.splitlines()[-1].startswith(f"{len(plan) - 1} of {len(plan)} entries were caught; ")


def test_the_planted_fault_check_runs_its_plan_by_its_rule(monkeypatch, capsys):
    """`main` with made-up runs in place of pytest and three entries in place of the plan: what the
    plan says of each entry, and how each test ended on the unchanged copy, reach the rule, and the
    check ends with an error unless every entry counted. That `main` takes the whole plan is the
    subject of the test above."""
    import mutation_check as m
    by_label = {entry[0]: (entry, alone, ways) for entry, alone, ways in m.scheduled()}
    typed, single = by_label["K4 accepts decimals"], by_label["plot condition 1 removed: dot outside bar"]
    counted = by_label["plot condition 1 removed: expected 20 dots, bars and labels"]
    meant = m.cases_meant()
    of_single, of_counted = tuple(meant[single[0][0]]), tuple(meant[counted[0][0]])
    nothing, other = (m.NOTHING, "PlotError"), (m.OTHER, "dot and bar rows do not align")
    passed, skipped = (m.PASSED, ""), (m.SKIPPED, "")
    asked_for = []
    monkeypatch.setattr(m, "NEEDED", [])
    monkeypatch.setattr(m, "WORKERS", 2)
    monkeypatch.setattr(m, "scheduled", lambda node=True: (asked_for.append(node), [typed, single, counted])[1])

    def runs(unchanged, answers):
        def made_up(copy, tests, options=(), root=None):
            return unchanged if tests is None else answers[tests]
        monkeypatch.setattr(m, "_run", made_up)
        code = m.main()
        return code, capsys.readouterr().out

    good = {typed[0][4]: _run_of(other), single[0][4]: _run_of(nothing, tests=of_single),
            counted[0][4]: _run_of(other, tests=of_counted)}
    used = [name for run in good.values() for name in run.selected]

    def unchanged_with(*cases, code=0, **more):
        """A run of the unchanged copy: the three tests of the answers above, then one that is skipped."""
        return _run_of(*cases, code=code, summary="3 passed, 1 skipped", tests=(*used, "tests/test_x.py::test_skipped"), **more)

    passing = unchanged_with(passed, passed, passed, skipped)
    code, out = runs(passing, good)
    assert code == 0 and asked_for == [bool(shutil.which("node"))]
    assert "unchanged copy: 3 passed, 1 skipped" in out and "3 of 3 entries were caught" in out
    assert "the entries make 3 different changes to the code, 0 of them by more than one entry" in out
    assert "2 of the entries take out one condition" in out and "for the 1 conditions that BACKED names" in out
    assert [line.split("  ")[0] for line in out.splitlines() if line[:1] in "cNI"] == ["caught", "caught", "caught"]
    # What the plan says of each entry reaches the rule: the same three runs with one answer exchanged.
    for label, answer, verdict in ((single, _run_of(other, tests=of_single), "NOT ALONE"),
                                   (single, _run_of((m.NOTHING, "ReportError"), tests=of_single), "NOT ALONE"),
                                   (single, _run_of(without_result=1, tests=of_single), "INCOMPLETE"),
                                   (single, _run_of(nothing), "NOT THE CASES MEANT"),
                                   (counted, _run_of(nothing, tests=of_counted), "NOT AS NAMED"),
                                   (counted, _run_of((m.ERROR, "KeyError in figure8._scatter"), tests=of_counted), "NOT AS NAMED"),
                                   (typed, _run_of(passed, code=0), "NOT CAUGHT"),
                                   (typed, _run_of(other, after={0: "OSError"}), "NOT CAUGHT"),
                                   (typed, m.Run(1, "made up", (used[0],), {used[0]: passed, "tests/test_x.py::test_y": other}),
                                    "NOT AS SELECTED")):
        code, out = runs(passing, {**good, label[0][4]: answer})
        assert code == 1 and "2 of 3 entries were caught" in out, verdict
        assert [line for line in out.splitlines() if line.startswith(verdict + " ")] != [], verdict
    # How each test ended on the unchanged copy reaches the rule too: a test that was skipped there
    # catches nothing, whichever of the three it is.
    for place, verdict in ((0, "NOT CAUGHT"), (1, "NOT CAUGHT"), (2, "NOT CAUGHT")):
        cases = [passed, passed, passed, skipped]
        cases[place] = skipped
        code, out = runs(unchanged_with(*cases), good)
        assert code == 1 and "2 of 3 entries were caught" in out, place
        assert len([line for line in out.splitlines() if line.startswith(verdict + " ")]) == 1, place
    # A suite that was skipped as a whole passes as an unchanged copy and gives no entry that counts.
    code, out = runs(unchanged_with(skipped, skipped, skipped, skipped), good)
    assert code == 1 and "0 of 3 entries were caught" in out and "the unchanged copy does not pass" not in out
    # An unchanged copy that does not pass, did not run to its end, selected nothing, or met an error
    # in a fixture, before a test or after one, ends the check before any change.
    for unchanged in (unchanged_with(passed, nothing, passed, skipped, code=1),
                      unchanged_with(passed, passed, passed, without_result=1),
                      _run_of(code=0), _run_of(code=5),
                      unchanged_with(passed, (m.BEFORE, "ValueError"), passed, skipped, code=1),
                      unchanged_with(passed, passed, passed, skipped, code=2),
                      unchanged_with(passed, passed, passed, skipped, after={0: "OSError"}),
                      unchanged_with(passed, passed, passed, skipped, code=1, after={3: "OSError"}),
                      m.Run(0, "made up", (used[0],), {used[0]: passed, used[1]: passed})):
        code, out = runs(unchanged, good)
        assert code == 1 and "the unchanged copy does not pass" in out and "entries were caught" not in out
    # A plan that cannot be made ends it too.
    monkeypatch.setattr(m, "scheduled", lambda node=True: (_ for _ in ()).throw(ValueError("entries do not apply")))
    assert runs(passing, good) == (1, "entries do not apply\n")


def test_the_record_of_a_test_is_its_call_or_what_kept_it_from_its_call():
    """What `tests/conftest.py` writes down for one test, from the reports that pytest makes of its
    three steps. The hook is called here with made-up reports."""
    import conftest
    import mutation_check as m
    import wording
    from types import SimpleNamespace as Made

    def kept(*steps, record="a file"):
        """The entry for one test after these steps, each (step, outcome, error or None)."""
        results, real = {"selected": [], "results": {}}, (conftest.RECORD, conftest._record)
        # The real record of this session is put back before this test ends, so its own entry is not lost.
        conftest.RECORD, conftest._record = record, results
        try:
            for when, outcome, error in steps:
                call = Made(excinfo=Made(value=error, traceback=[]) if error is not None else None)
                hook = conftest.pytest_runtest_makereport(Made(nodeid="a test"), call)
                next(hook)
                with pytest.raises(StopIteration):
                    hook.send(Made(get_result=lambda: Made(when=when, outcome=outcome)))
        finally:
            conftest.RECORD, conftest._record = real
        return results["results"].get("a test")

    ok = lambda when: (when, "passed", None)        # noqa: E731
    entry = kept(ok("setup"), ok("call"), ok("teardown"))
    assert m.how(entry) == (m.PASSED, "") and (entry["when"], entry["after"]) == ("call", "")
    assert m.how(kept(("setup", "skipped", pytest.skip.Exception("no PDF")), ok("teardown"))) == (m.SKIPPED, "")
    assert m.how(kept(("setup", "failed", ValueError("in a fixture")), ok("teardown"))) == (m.BEFORE, "ValueError")
    assert m.how(kept(ok("setup"), ("call", "failed", KeyError("k")), ok("teardown"))) == (m.ERROR, "KeyError")
    # Another safeguard stopped: pytest keeps the error that it saw inside its own.
    seen = AssertionError("Regex pattern did not match.\n  Expected regex: 'a'\n  Actual message: 'b'")
    seen.__context__ = figure8.PlotError("dot outside bar")
    entry = kept(ok("setup"), ("call", "failed", seen), ok("teardown"))
    assert (entry["inside"], entry["inside_message"]) == ("PlotError", "dot outside bar")
    assert m.how(entry) == (m.OTHER, "dot outside bar")
    # An error after the test, where a fixture is put away, is written beside what the test did and
    # does not take its place, whether the test passed, failed or was skipped in its call.
    for call, did in ((ok("call"), (m.PASSED, "")), (("call", "failed", KeyError("k")), (m.ERROR, "KeyError")),
                      (("call", "skipped", pytest.skip.Exception("in its call")), (m.SKIPPED, ""))):
        entry = kept(ok("setup"), call, ("teardown", "failed", OSError("x")))
        assert m.how(entry) == did and entry["after"] == "OSError", did
        assert kept(ok("setup"), call, ok("teardown"))["after"] == "", did
    # So is one after a test that was not called.
    entry = kept(("setup", "skipped", pytest.skip.Exception("no PDF")), ("teardown", "failed", OSError("x")))
    assert m.how(entry) == (m.SKIPPED, "") and entry["after"] == "OSError"
    entry = kept(("setup", "failed", ValueError("in a fixture")), ("teardown", "failed", OSError("x")))
    assert m.how(entry) == (m.BEFORE, "ValueError") and entry["after"] == "OSError"
    # Where nothing was written down of a test, an error after it has an entry of its own.
    entry = kept(("teardown", "failed", OSError("x")))
    assert m.how(entry) == (m.AFTER, "OSError") and entry["after"] == "OSError"
    # With an error, the function of the code in which it arose: the innermost one of `src/`.
    with pytest.raises(figure8.PlotError) as stopped:
        figure8._ranges([F(0)], [F(1)], F(0))
    assert conftest._where(stopped) == "figure8._ranges"
    with pytest.raises(TypeError) as failed:
        wording._down(None)
    assert conftest._where(failed) == "wording._floor"
    with pytest.raises(KeyError) as outside:
        {}["no such key"]
    assert conftest._where(outside) == ""
    # Without a file named by the check nothing is kept.
    assert kept(ok("setup"), ("call", "failed", KeyError("k")), ok("teardown"), record=None) is None


PROBE = '''import pytest


@pytest.fixture()
def put_away_badly():
    yield
    raise OSError("the fixture could not be put away")


@pytest.fixture()
def never_ready():
    raise ValueError("the fixture could not be made")


def test_fails_and_then_the_fixture_fails(put_away_badly):
    with pytest.raises(KeyError):
        pass


def test_is_skipped_and_then_the_fixture_fails(put_away_badly):
    pytest.skip("skipped in its call")


def test_passes_and_then_the_fixture_fails(put_away_badly):
    pass


def test_fails_with_nothing_after():
    with pytest.raises(KeyError):
        pass


def test_only_passes():
    pass


def test_is_never_called(never_ready):
    pass
'''


def test_an_error_in_a_fixture_is_kept_beside_what_the_test_did(tmp_path):
    """Real runs of pytest, started as the check starts them, on six tests written for this: the
    record is written by the suite's own `conftest.py`, copied beside them. A test that fails and
    whose fixture then fails where it is put away is the reader's case; it does not count."""
    import mutation_check as m
    (tmp_path / "tests").mkdir()
    shutil.copyfile(ROOT / "tests" / "conftest.py", tmp_path / "tests" / "conftest.py")
    (tmp_path / "tests" / "test_probe.py").write_text(PROBE, encoding="utf-8")
    name = "tests/test_probe.py::test_"

    def ran(words):
        run = m._run(SRC, words, root=tmp_path)
        assert m.unfinished(run) == [] and m.strays(run) == [] and all(test.startswith(name) for test in run.selected)
        return run, {test[len(name):]: how for test, how in run.cases.items()}, {test[len(name):]: error for test, error in run.after.items()}

    missing = (m.NOTHING, "KeyError")
    run, cases, after = ran("test_fails_with_nothing_after")
    assert cases == {"fails_with_nothing_after": missing} and after == {} and run.code == 1
    assert m.caught(run) and m.independent(run, "KeyError") and not m.independent(run, "PlotError")
    run, cases, after = ran("test_fails_and_then_the_fixture_fails")
    assert cases == {"fails_and_then_the_fixture_fails": missing} and after == {"fails_and_then_the_fixture_fails": "OSError"}
    assert run.code == 1 and not m.caught(run) and not m.independent(run, "KeyError") and not m.backed(run, (missing,))
    assert m.told(run) == ["                 nothing stopped: KeyError; then an error after the test: OSError  <-  "
                           f"{name}fails_and_then_the_fixture_fails"]
    run, cases, after = ran("test_is_skipped_and_then_the_fixture_fails")
    assert cases == {"is_skipped_and_then_the_fixture_fails": (m.SKIPPED, "")} and list(after.values()) == ["OSError"]
    assert not m.caught(run)
    run, cases, after = ran("test_passes_and_then_the_fixture_fails")
    assert cases == {"passes_and_then_the_fixture_fails": (m.PASSED, "")} and list(after.values()) == ["OSError"]
    assert not m.caught(run)
    run, cases, after = ran("test_is_never_called")
    assert cases == {"is_never_called": (m.BEFORE, "ValueError")} and after == {} and not m.caught(run)
    # One failing test is enough beside one that passes, and not beside one whose fixture then fails.
    run, cases, after = ran("test_fails_with_nothing_after or test_only_passes")
    assert cases == {"fails_with_nothing_after": missing, "only_passes": (m.PASSED, "")} and after == {} and m.caught(run)
    run, cases, after = ran("test_fails_with_nothing_after or test_passes_and_then_the_fixture_fails")
    assert cases == {"fails_with_nothing_after": missing, "passes_and_then_the_fixture_fails": (m.PASSED, "")}
    assert after == {"passes_and_then_the_fixture_fails": "OSError"} and not m.caught(run)
    # The whole of it, as the unchanged copy is run: all six have a result, and three an error after it.
    run, cases, after = ran(None)
    assert len(cases) == 6 and sorted(after) == ["fails_and_then_the_fixture_fails", "is_skipped_and_then_the_fixture_fails",
                                                 "passes_and_then_the_fixture_fails"]


def test_a_removal_of_one_condition_names_the_cases_written_for_it():
    """For each removal of one condition the check knows the tests written for that condition, by the
    names that pytest gives them, and counts the removal only if pytest selected exactly those
    (`_one`; the tests above and below). The names are worked out here a second time from the three
    lists of cases, and pytest is asked once whether it knows every one of them."""
    import mutation_check as m
    import test_figure8_guards
    meant, removals = m.cases_meant(), m.clause_mutations()
    assert len(removals) == 126 and {label for label, _, _, _, _ in removals} == set(meant)
    lists = {"plot": ("tests/test_figure8_guards.py", "test_figure8_guard", test_figure8_guards.CASES),
             "report": ("tests/test_page.py", "test_figure8_report_stops_on_a_changed_conclusion", REPORT_PLOT_CASES),
             "page": ("tests/test_page.py", "test_page_plot_section_stops_on_a_changed_conclusion", PAGE_PLOT_CASES)}
    written = {}
    for place, (file, test, cases) in lists.items():
        for key, number, name, _ in cases:
            if number:
                written.setdefault(f"{place} condition {number} removed: {key}", set()).add(
                    f"{file}::{test}[{slug(key)}-{clause(number)}{name}]")
    assert written == {label: set(tests) for label, tests in meant.items()}
    # No case belongs to two removals, and every removal has one.
    every = [test for tests in meant.values() for test in tests]
    assert len(every) == len(set(every)) == 167 and all(meant.values())
    # pytest knows each of them by that name.
    collected = m._run(SRC, None, ("--collect-only",)).selected
    assert len(collected) > 400 and len(set(collected)) == len(collected) and set(every) <= set(collected)
    # The words by which a removal asks pytest for its tests are those of its test, its guard and its condition.
    for label, _, _, _, words in removals:
        test, of_guard, of_condition = words.split(" and ")
        assert all(f"::{test}[{of_guard}-{of_condition}" in case for case in meant[label]), label


def test_the_planted_fault_check_sorts_what_real_tests_do(tmp_path):
    """Removals made for real in a copy of the code, each with the tests that pytest then selects and
    runs: one that nothing else stops, and the five that something else stops, each ending in the way
    written out in `NAMED` above. Asked without that way, or with another, such a removal does not count.

    Their cases need nothing but the PDF. So the stand-in project folder gets those of the check's
    files that are here; the released package, which the whole check needs, can be absent."""
    import mutation_check as m
    plan = {entry[0]: (entry, alone, ways) for entry, alone, ways in m.scheduled(node=False)}
    project = tmp_path / "project"
    for name in m.NEEDED:
        if (ROOT / name).is_file():
            (project / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, project / name)
    assert (project / "paper" / source.PDF.name).is_file()
    case = "  <-  tests/test_figure8_guards.py::test_figure8_guard["
    entry, alone, ways = plan["plot condition 1 removed: dot outside bar"]
    ok, said = m._one(project, entry, alone, ways)
    assert alone and ways == () and ok and said.startswith("caught ") and "[1 failed, " in said.splitlines()[0]
    assert said.splitlines()[1:] == [
        f"                 nothing stopped: PlotError{case}dot_outside_bar-clause01_a_bar_that_begins_at_its_dot]"]
    for label, ways in NAMED.items():
        entry, alone, planned = plan[label]
        assert alone and planned == ways and len(ways) == 1
        ok, said = m._one(project, entry, alone, planned)
        assert ok and said.startswith("caught "), said
        kind, what = ways[0]
        assert sorted(said.splitlines()[1:]) == sorted(
            f"                 {kind}: {what}  <-  {test}" for test in m.cases_meant()[label])
    # Asked as a removal that nothing else stops, one of the five does not count.
    entry, _, _ = plan["plot condition 1 removed: expected 20 dots, bars and labels"]
    ok, said = m._one(project, entry, True)
    assert not ok and said.startswith("NOT ALONE "), said
    # The right error in another function, or with no function, is not the way named.
    entry, _, _ = plan["plot condition 1 removed: Figure 7a panels disagree"]
    for ways in (((m.ERROR, "KeyError in figure8._minimax"),), ((m.ERROR, "KeyError"),)):
        ok, said = m._one(project, entry, True, ways)
        assert not ok and said.startswith("NOT AS NAMED "), said
        assert said.splitlines()[1:] == [
            f"                 an error: KeyError in figure8._scatter{case}figure_7a_panels_disagree-clause01_one_panel_moved]"]


def test_the_planted_fault_check_reads_what_each_selected_test_did(monkeypatch):
    """A real run as the check starts it, on the unchanged code. Two tests are selected. Both get a result,
    whatever options stand in the environment; in a run that ends before them, neither does."""
    import mutation_check as m
    quick = "test_a_fit_without_any_error_is_proved_as_well or test_on_the_allowance_a_fit_counts_where"
    monkeypatch.setenv("PYTEST_ADDOPTS", "--collect-only")      # options from outside are not passed on
    run = m._run(SRC, quick)
    assert run.code == 0 and len(run.selected) == 2 and all("test_figure8_guards.py::" in test for test in run.selected)
    assert set(run.cases) == set(run.selected) and set(run.cases.values()) == {(m.PASSED, "")} and run.after == {}
    assert m.unfinished(run) == [] and m.strays(run) == [] and not m.caught(run)
    assert "2 passed" in run.summary and "deselected" in run.summary
    # The same selection in a run that ends after collecting: the two tests are known and have no result.
    ended = m._run(SRC, quick, ("--collect-only",))
    assert ended.selected == run.selected and ended.cases == {} and m.unfinished(ended) == list(run.selected)
    assert not m.caught(ended) and not m.independent(ended, "PlotError")
    # Nothing is left behind in the project folder.
    assert not list(ROOT.glob("record*.json")) and not (ROOT / "src" / "record.json").exists()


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
    assert ("Claude Fable 5.2 made the corrections after each read. GPT-6.3 Astra also revised the files once, "
            "adding checks of its own. GPT-6.3 Astra is the model in row 2 of Figure 10.") in read.text
    assert ("On 2026-12-25 the same model, GPT-6.3 Astra in Codex, reviewed the corrected files and added the "
            "Figure 8 check (§4.1) and further checks of the boards of 18 and 22 November and 17 December (§9).") \
        in texts["report"]
    assert "**GPT-6.3 Astra in Codex**, the reader's model again, reviewed the corrected files on 2026-12-25" \
        in texts["CREDITS.md"]
    # The footer in short, in order: who did what. The reads are the reader's model's, and the audit,
    # the corrections and the page the writer's. The rounds are listed in the credits.
    footer = read.text[read.text.index("Idea: GPT-6.3 Astra in Codex, 2026-12-18."):]
    reader, writer = "GPT-6.3 Astra in Codex", "Claude Fable 5.2 in Claude Code"
    assert re.findall(r"([A-Z][^:.]*): ([^,]+), 2026-12-(\d\d)(?: to 2026-12-(\d\d))?", footer) == [
        ("Idea", reader, "18", ""), ("Audit, corrections and this page", writer, "22", "26"),
        ("Reads, added checks and a revision", reader, "24", "26")]
    # A link's words are read as a piece of their own, so a space stands before the full stop after them.
    assert "2026-12-26. Each round is listed in the credits . The numbers of Figure 10" in footer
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
                   "session of its revision. The corrections of the 16 points of that second read were read by the "
                   "reader's model as well, in a new session, and the corrections of the 20 points of that third "
                   "read in another new session. Of the corrections of the 21 points of that fourth read, the "
                   "reader's model read a part on 2026-12-26, with a narrow brief: the paragraph “Both at once”, the "
                   "two points it had graded necessary, and the account of who did what. The corrections of the "
                   "other 19 points and of the three points of that narrow read have been checked only within the "
                   "writer's model family.",
                   "**GPT-6.3 Astra in Codex** read a part of those corrections on 2026-12-26, in a new session "
                   "without the history of the earlier ones and without access to the web.",
                   "The brief was narrow on purpose and said so. It named three things: the paragraph “Both at once” "
                   "(§4) of the report, the two points of the fourth read that the reader had graded necessary, and "
                   "what these files say of who did what. It asked for three planted changes and for no judgement "
                   "of the other 19 points; it gave no reason for any change and no conclusion.",
                   "It found both points resolved, and each of the three planted changes made a test fail. It "
                   "returned three points, all graded advisable, each about what this file said the corrections "
                   "after its fourth read had done. The first: a sentence said that the planted-fault check compares "
                   "the selected tests with the cases written for a condition, and not what follows from the "
                   "comparison. The second: a sentence said that the build returns weights that fit where a fit lies "
                   "exactly on the allowance, which holds only where some weights fit. The third was about two "
                   "sentences: one said that the frame of a panel is compared as numbers, which holds for three of "
                   "its four numbers, and one said that a frame or a stroke with a number below zero is read, which "
                   "holds for those three numbers and for the two heights of a stroke. It had seen the results "
                   "before this read. - **Claude Fable 5.2 in Claude Code** checked the three points",
                   "without access to the web. The writer's model wrote the brief for this read and started the "
                   "session with the Codex command-line program, naming the model. The brief was narrow on purpose",
                   "and no conclusion. The reader had the files before and after the corrections, the differences, "
                   "the PDF, and its own report of the fourth read with scripts and logs of that read. It was not "
                   "given the writer's check of its 21 points or the report of the fresh reader; what this file then "
                   "said of them was among the files. By its report three further agents of the same program helped "
                   "it, and it worked the two ranges of “Both at once” out again from the PDF with code of its own: "
                   "the four fractions are the four ends, and each of the four printed numbers is the nearest one "
                   "inside its range. It found both points resolved",
                   "**Claude Fable 5.2 in Claude Code** checked the three points against the files on the same day, "
                   "with code of its own, and made the three planted changes again; for each, the tests that the "
                   "reader names failed. All three points held, and it corrected them: it reworded the four sentences "
                   "that the points concern, and one sentence in the description at the head of the planted-fault "
                   "check, which had named one message where one of two others can come first. One of the four "
                   "sentences now also says in which part of the results file a test looks at the length of lists; "
                   "the reader had remarked on that outside its three points. These are changes of wording. No "
                   "calculation, no rule of the check and no number changed.",
                   "**Claude Sonnet 5.6 in Claude Code** read the corrections of the three points on the same day, in "
                   "a new session: the reader's three paragraphs against the changed sentences and the code that "
                   "they describe, the account of the narrow read against the reader's report, its brief and the "
                   "writer's notes on how the read was run, and the changed tests. It did not run the build or the "
                   "tests; it tried the two patterns that read a frame and a stroke on inputs of its own. It found "
                   "the three points resolved and returned four points of its own, one of them graded necessary: "
                   "this file said that each of the reader's three points was about one sentence on the corrections "
                   "of the 21 points and that three sentences had been reworded, where the third point concerns two "
                   "sentences, one of them on the corrections of the fresh reader's five points, and four had been "
                   "reworded. The writer's model checked each against the files and corrected all four.",
                   "The writer's model checked each against the files and corrected all five. That test again fails "
                   "on any list longer than 20 in the part of the results file that it reads, and the build now also "
                   "reads a frame whose lower side, width or height is below zero and a vertical stroke one of whose "
                   "two heights is below zero.",
                   "counts a removal of one condition only if pytest selected exactly the cases written for it.",
                   "Where the minimum of a fit (the smallest worst error that the weights allowed in that fit reach) "
                   "lies exactly on the allowance under one-sided rounding and some weights fit, the build now "
                   "returns weights that fit.",
                   "It finds the frame of a panel of Figures 1a and 6a by the left edge as the PDF writes it, "
                   "compares the lower side, the width and the height of the frame as numbers, and stops if a bar "
                   "between the two sides reaches above or below it.",
                   "**GPT-6.3 Astra in Codex** read the corrections of its 20 points on 2026-12-25, again in a new "
                   "session without the history of the earlier ones and without access to the web. The writer's model "
                   "wrote the brief for this read and started the session with the Codex command-line program, naming "
                   "the model; the brief gave no reason for any change and no conclusion.",
                   "It was not given the writer's check of its 20 points or the report of the fresh reader; what this "
                   "file then said of them was among the files.",
                   "it planted 32 changes in copies of the code and the texts. Twenty-one of them made a test fail and "
                   "eleven did not; the ten that no test had noticed in its third read were among the twenty-one.",
                   "It found twelve of its 20 points resolved, five resolved in part and three resolved with a new "
                   "fault at the same place, and it returned 21 further points, two of them graded necessary.",
                   "**Claude Fable 5.2 in Claude Code** checked each of the 21 points against the files on the same day, "
                   "with code of its own where a number or a behaviour was at stake, and reran the eleven planted "
                   "changes that no test had noticed, which came out as the reader says. All 21 held, and it corrected "
                   "them.",
                   "**GPT-6.3 Astra in Codex** read the corrections of its 16 points on 2026-12-25, this time in a "
                   "new session without the history of the earlier ones and without access to the web.",
                   "The writer's model wrote the brief for this read and started the session with the Codex "
                   "command-line program; the brief gave no reason for any change and no conclusion.",
                   "It was not given the writer's check of its 16 points or the report of the fresh reader; what this "
                   "file then said of them was among the files.",
                   "**Claude Fable 5.2 in Claude Code** checked each of the 20 points against the files on the same day",
                   "All 20 held, and it corrected them.",
                   "**Claude Sonnet 5.6 in Claude Code** read the corrections of the 21 points on the same day, in a "
                   "new session",
                   "It did not run the test suite or the planted-fault check; it called two of the tests by "
                   "themselves.",
                   "It found 20 of the 21 points resolved and one resolved with a new fault at the same place, and it "
                   "returned five points of its own, one of them graded necessary",
                   "The writer's model checked each against the files and corrected all five.",
                   "**Claude Sonnet 5.6 in Claude Code** read the corrections of the 20 points on the same day, in a "
                   "new session",
                   "The writer's model checked each against the files and corrected all ten.",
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
                   "**Claude Fable 5.2 in Claude Code** checked each of the 17 points against the files on the same day, "
                   "with code of its own where a number was at stake. All 17 held, two of them in part, and it corrected "
                   "them.",
                   "**Claude Fable 5.2 in Claude Code** checked each of the 16 points against the files on the same day, "
                   "with code of its own where a number or a behaviour was at stake, and reran eleven of the planted "
                   "changes, which came out as the reader says. All 16 held, and it corrected them.",
                   "**Claude Fable 5.2 in Claude Code** checked each of the 20 points against the files on the same day, "
                   "with code of its own where a behaviour was at stake, and reran the ten planted changes that no test "
                   "had noticed, which came out as the reader says. All 20 held, and it corrected them.",
                   "planted 20 changes in copies of the code and the texts. Ten of them made a test fail and ten did not.",
                   "**Claude Sonnet 5.6 in Claude Code** read these last corrections on the same day, in a new session",
                   "It found the 17 points addressed and returned ten points of its own, three of them graded necessary.",
                   "GPT-6.3 Astra's review of 2026-12-25 covered those changes"):
        assert phrase in texts["CREDITS.md"], phrase
    assert "Claude Sonnet 5.6" not in " ".join(row["model"] for row in data["figure10"])
    assert any(row["model"].startswith("Claude Sonnet 5.5") for row in data["figure10"])
    # The rounds of reads and corrections are told in the README and the report, and in the credits.
    assert "returned 17 points" not in texts["page"] and "narrow brief" not in texts["page"]
    for name in ("README.md", "report"):
        assert "returned 17 points, among them two further readings of the PDF" in texts[name], name
        assert ("GPT-6.3 Astra in Codex then read those corrections as well, in the session in which it had made its "
                "revision") in texts[name], name
        assert "16 further points" in texts[name], name
        assert "GPT-6.3 Astra in Codex read those corrections too, in a new session" in texts[name], name
        assert ("The corrections of the other 19 points and of those three have been checked only within the "
                "writer's model family.") in texts[name], name
        assert "Those last corrections" not in texts[name], name
        assert len(re.findall(r"On 2026-12-26 GPT-6\.3 Astra in Codex read a part of those corrections with a "
                              r"narrow brief", texts[name])) == 1, name
        assert "the other model family has not checked those two" not in texts[name], name
    # Each account says of each round of points who read and who corrected: the reader's model read, and
    # the writer's model checked and corrected. The whole clause is compared, with its subject.
    # The first round of corrections, with its subject.
    assert ("Claude Fable 5.2 then reviewed that revision, recomputed those additions with separate code and "
            "corrected eight points; two of those corrections add to the analysis of the dots.") in texts["README.md"]
    assert ("Claude Fable 5.2 then reviewed those additions, recomputed them with separate code and corrected "
            "eight points; two of those corrections add to the analysis of the dots") in texts["report"]
    for name in ("README.md", "report"):
        assert len(re.findall(r"corrected eight points", texts[name])) == 1, name
    for name in ("README.md",):
        assert ("and returned 16 further points, which Claude Fable 5.2 checked and corrected. GPT-6.3 Astra in "
                "Codex read those corrections too, in a new session, and returned 20 more points, which Claude "
                "Fable 5.2 checked and corrected as well. In another new session GPT-6.3 Astra in Codex read those "
                "corrections in turn: it found twelve of its 20 points resolved, five resolved in part and three "
                "resolved with a new fault at the same place, and returned 21 more points, which Claude Fable 5.2 "
                "checked and corrected. On 2026-12-26 GPT-6.3 Astra in Codex read a part of those corrections "
                "with a narrow brief (") in texts[name], name
        bracket, credits = {"README.md": ("the paragraph “Both at once” in §4 of the report", "`CREDITS.md`")}[name]
        assert (f"with a narrow brief ({bracket}, the two points it had graded necessary, and the account of who "
                f"did what): it found both points resolved and returned three points on the wording of {credits}, "
                "which Claude Fable 5.2 checked and corrected. The corrections of the other 19 points") in texts[name], name
        assert ("which Claude Fable 5.2 checked and corrected. The corrections of the other 19 points and of "
                "those three have been checked only within the writer's model family. So every part of this "
                "audit was written by") in texts[name], name
        assert ("Claude Fable 5.2 checked the 17 points, repeated the two readings with its own code and corrected "
                "all 17.") in texts[name], name
    assert ("recomputed the numbers then in §4.1 and returned 16 further points. Claude Fable 5.2 checked them and "
            "corrected all 16. GPT-6.3 Astra in Codex read those corrections too, in a new session, recomputed the "
            "numbers then in §4.1 and returned 20 more points. Claude Fable 5.2 checked them and corrected all 20. "
            "In another new session GPT-6.3 Astra in Codex read those corrections in turn: it found twelve of its "
            "20 points resolved, five resolved in part and three resolved with a new fault at the same place, and "
            "returned 21 more points, among them that the two lower ends in “Both at once” (§4) had been printed "
            "just outside their ranges. Claude Fable 5.2 checked them and corrected all 21. "
            "On 2026-12-26 GPT-6.3 Astra in Codex read a part of those corrections with a narrow brief: the "
            "paragraph “Both at once” (§4), the two points it had graded necessary, and the account of who did "
            "what. It worked the two ranges of that paragraph out again from the PDF with code of its own, found "
            "both points resolved and returned three points on the wording of `CREDITS.md`. Claude Fable 5.2 "
            "checked them and corrected all three. The corrections of the other 19 points and of those three "
            "have been checked only within the writer's model family. So every part of this audit was written "
            "by") in texts["report"]
    for name in ("README.md", "report", "page", "CREDITS.md"):
        for gone in ("Astra checked and corrected", "Astra in Codex checked and corrected", "Astra corrected",
                     "Codex corrected", "Astra checked them and corrected", "Codex checked them and corrected"):
            assert gone not in texts[name], (name, gone)
        # Whoever “checked … and corrected”, in any of these forms, is the writer's model.
        correctors = re.findall(r"(.{36})checked (?:them |each of the \d+ points [^.]*?\. All \d+ held, "
                                r"(?:\w+ of them in part, )?)?and (?:it )?corrected", texts[name])
        for who in correctors:
            assert who.rstrip().endswith(("Claude Fable 5.2", "Claude Fable 5.2 in Claude Code**")), (name, who)
        # In the credits every round of points that was checked one by one is found by this pattern.
        if name == "CREDITS.md":
            assert len(correctors) == len(re.findall(r"checked each of the \d+ points", texts[name])) == 4
            assert len(re.findall(r"All \d+ held", texts[name])) == 4
    # The earlier read recomputed what §4.1 then held; the section has gained numbers since.
    assert "recomputed the numbers then in §4.1 with code of its own that reads the drawings from the PDF" in texts["report"]
    # §4.1 gained numbers after each of the two reads, so neither is said to have recomputed “the numbers of §4.1”.
    assert "recomputed the numbers then in §4.1 and returned 16 further points" in texts["report"]
    assert "recomputed the numbers of §4.1" not in texts["report"]
    assert "recomputed the numbers then given for the dots with code of its own" in texts["README.md"]
    for name in ("README.md", "page"):
        assert "recomputed the numbers of the dots" not in texts[name], name
    assert "or the reason for any change" not in texts["CREDITS.md"]
    assert "no explanation of the changes accompanied the files" not in texts["CREDITS.md"]


# A declaration that sets a text size: `font-size` or the short form `font`, in capitals or not,
# with or without space before the colon.
SIZE = re.compile(r"(?:^|;)\s*font(?:-size)?\s*:\s*([^;]+)", flags=re.I)


def _plain(css: str) -> str:
    """Style rules or declarations without their comments."""
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def _sized(style: str) -> list[tuple[str, list[str]]]:
    """Every rule of a style sheet that sets a text size, with every size that it sets, in order."""
    sized = []
    for selector, declarations in re.findall(r"([^{}]+)\{([^{}]*)\}", _plain(style)):
        sizes = [size.group(1).strip() for size in SIZE.finditer(declarations)]
        if sizes:
            sized.append((selector.strip(), sizes))
    return sized


class StyleSheets(HTMLParser):
    """The text of every `style` element of a page, whatever its attributes and wherever it stands,
    and every `link` to a style sheet."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.sheets: list[str] = []
        self.linked: list[str] = []
        self.inside = False

    def handle_starttag(self, tag, attrs):
        if tag == "style":
            self.inside = True
            self.sheets.append("")
        elif tag == "link" and "stylesheet" in (dict(attrs).get("rel") or "").lower().split():
            self.linked.append(dict(attrs).get("href") or "")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.inside = False

    def handle_endtag(self, tag):
        if tag == "style":
            self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.sheets[-1] += data


def _style_sheets(text: str) -> list[str]:
    parser = StyleSheets()
    parser.feed(text)
    assert parser.linked == []
    return parser.sheets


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
    assert [tag for tag, _, _ in parser.found[0]] == ["html", "body", "main", "details", "figure", "p"]
    return [(tag, style) for tag, _, style in parser.found[0] if SIZE.search(_plain(style))]


def test_the_note_under_the_error_chart_has_the_size_of_the_page(text):
    """One text size for running text. The rule for `body` sets it, once. Neither the chart's note nor
    anything else that the note stands in sets a size, in a style sheet of the page or in a `style`
    attribute of its own. Every `style` element of the page is read, and every declaration of a rule."""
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
    # Spelt with space before the colon, or after a comment.
    for spelt in ("font-size : 21px", "color:red; /* bigger */ font-size: 21px", "color:red;/**/FONT :9px serif"):
        assert _inline_sizes(text.replace(figure, f'<figure class="errors" style="{spelt}">')) == [("figure", spelt)]
        assert _inline_sizes(text.replace('<main id="main">', f'<main id="main" style="{spelt}">')) == [("main", spelt)]
    assert text.count('<main id="main">') == 1
    assert _inline_sizes(text.replace(figure, '<figure class="errors" style="color:red; /* font-size: 21px */">')) == []
    # The page has one style sheet: one `style` element, whatever its attributes, and no linked sheet.
    style, = _style_sheets(text)
    assert "<link" not in text.replace('<link rel="icon"', "")
    assert ".errors .soft { margin: 4px 0 0; }" in style
    # Every rule that sets a size, with every size it sets. The note is a paragraph of class `soft` in a
    # figure of class `errors`, inside `details` and `main`: none of these, and no rule for `p`, `figure`,
    # `details` or `summary`, is in the list. `body` is: it sets the size of running text, once.
    sizes = [("body", ['16px/1.55 system-ui, -apple-system, "Segoe UI", sans-serif']),
             ("h1", ["clamp(26px, 5vw, 34px)"]), ("h2", ["21px"]),
             ("code", ["0.92em ui-monospace, Consolas, monospace"]),
             ("input[type=number]", ["inherit"]), ("button", ["inherit"]),
             ("svg text", ["12px system-ui, sans-serif"])]
    assert sorted(_sized(style)) == sorted(sizes)

    def sized(sheet):
        return [selector for selector, _ in _sized(sheet)]

    # The check sees a size given to the box around the note, and one given to the note itself.
    box = ".errors { margin: 20px 0; padding: 16px; background: var(--wash); }"
    assert box in style
    assert ".errors" in sized(style.replace(box, box.replace("margin: 20px 0;", "font-size: 21px; margin: 20px 0;")))
    assert ".errors .soft" in sized(style.replace(".errors .soft { margin", ".errors .soft { font-size: .9em; margin"))
    # A rule of its own for the figure, spelt in other valid ways: the reader's examples.
    caption = ".errors figcaption {"
    assert style.count(caption) == 1
    for rule, selector in (("figure.errors { font-size : 21px; }", "figure.errors"),
                           ("figure.errors { FONT-SIZE: 21px; }", "figure.errors"),
                           ("main { color: red; /* bigger */ font-size: 21px }", "main"),
                           ("p.soft{font :9px serif}", "p.soft")):
        assert selector in sized(style.replace(caption, f"{rule}\n{caption}")), rule
    # A size that is only named in a comment sets none.
    assert _sized(style.replace(caption, f"figure.errors {{ /* font-size: 21px; */ }}\n{caption}")) == _sized(style)
    # The reader's two further examples. A second style sheet, with attributes of its own, anywhere in
    # the page: it is found, and so is the size that it gives to the figure.
    more = text.replace("</head>", '<style media="all">figure.errors { font-size: 21px }</style></head>')
    assert more != text and len(_style_sheets(more)) == 2
    assert _sized(_style_sheets(more)[1]) == [("figure.errors", ["21px"])]
    in_the_body = text.replace(figure, '<style>.errors .soft { font-size: 9px }</style>' + figure)
    assert _sized(_style_sheets(in_the_body)[1]) == [(".errors .soft", ["9px"])]
    with pytest.raises(AssertionError):
        _style_sheets(text.replace("</head>", '<link rel="stylesheet" href="more.css"></head>'))
    # A second size in the rule for `body`, after the first: both are listed, so the rule no longer
    # stands in the list as it is expected.
    first = 'font: 16px/1.55 system-ui, -apple-system, "Segoe UI", sans-serif;'
    assert style.count(first) == 1
    twice = _sized(style.replace(first, first + " font-size: 21px;"))
    assert ("body", ['16px/1.55 system-ui, -apple-system, "Segoe UI", sans-serif', "21px"]) in twice
    assert sorted(twice) != sorted(sizes)


def test_what_is_closed_leaves_its_summary_in_view(text, read):
    """Two parts of the page are closed until a reader opens them. Their headings and what sums them up stay outside."""
    opens = [m.start() for m in re.finditer("<details", text)]
    closes = [m.start() for m in re.finditer("</details>", text)]
    assert len(opens) == len(closes) == 2 and opens[0] < closes[0] < opens[1] < closes[1]
    assert text.count("<details>") == 2 and text.count("<summary>") == 2    # neither is written open
    # The steps of the check of the dots: the heading and the paragraph that sums them up come first.
    heading, summed = text.index('<h2 id="h-plot">'), text.index("<strong>Added after the original checks.</strong>")
    assert heading < summed < opens[0] and text.index("</h2>", heading) < summed
    assert ("Added after the original checks. The slider uses whole numbers. Figure 8 draws the same index with "
            "finer spacing. Its dots put a tighter limit on changing weights alone if their positions are accurate "
            "enough; how tight depends on how the signal scores were rounded. A common addition and a multiplier "
            "each still fit. The steps, with what Figures 1a, 6a and 7a add, are set out below and in §4.1 of "
            "the full report .") in read.text
    inside = text[opens[0]:closes[0]]
    assert "<summary>The check of the dots, step by step</summary>" in inside
    for figure in ("Figure 1a", "Figure 6a", "Figure 7a"):      # what the summary says is below is below
        assert figure in inside, figure
    assert 'id="h-' not in inside and 'id="h-' not in text[opens[1]:closes[1]]   # no heading that a link names
    # The notes under the table of offsets: the table, and what its dash and its word “implied” mean, come first.
    table, note = text.index('<table id="offsets"'), text.index("<p>A dash in the table means")
    assert table < text.index("</table>", table) < note < opens[1]
    assert ("A dash in the table means that no offset of the index is given for that date, and “implied” means "
            "that the offset of the Tool Use index rests on an assumption. The notes below say why.") in read.text
    offsets = read.tables["offsets"]["body"]
    assert sum(row[1] == "—" for row in offsets) == 2 and any("(implied)" in row[4] for row in offsets)
    notes = text[opens[1]:closes[1]]
    assert "<summary>Three notes on the table, and two follow-up checks</summary>" in notes
    assert "so no offset of the index is given in this table" in notes and "on the assumption that" in notes


def test_page_carries_the_disclosure_and_the_limits(read, rendered):
    words = read.text
    # The report holds the two statements that the page's paragraph on an added number rests on.
    assert ("§3.2 of the paper describes an offset for each signal, set from that signal's anchor set, and "
            "describes none for the index. The released program adds none to the index (§8).") in rendered
    assert "The checks do not establish that the published boards were anchored separately." in rendered
    assert "Claude Fable 5.2 is also the model in row 1 of Figure 10, the table examined here." in words
    assert "The model that wrote the original audit is ranked first in the table under test." in words
    assert "The model that wrote this audit" not in words
    # The size is said beside what it is small against, in the report's two statements.
    assert ("The gap is small compared with the intervals that Figure 10 prints beside the index: it is smaller "
            "than the half-width of every one of them (±8 to ±38). A shift common to all rows changes no model's "
            "rank.") in words
    assert "The gap is small:" not in words and "The gap is small." not in words
    assert ("A shift common to all rows changes no model's rank. The gap is smaller than the half-width of every "
            "printed interval of the index (±8 to ±38).") in rendered
    assert "does not explain it, and the estimates behind the scores were not tested here." in words
    assert "It does not show that the published scores were made by adding one." in words
    assert "this audit describes the gap of Figure 10 and does not explain it." in words
    assert "had read the released code without running it" in words
    assert "a second derivation and not a blind prediction" in words
    # How the page is made and how the leaderboard pages answered are told in the README and the report.
    assert "No such copy was made for this audit" in words
    assert "automated visitors" not in words and "written by a program" not in words
    assert "GPT-6.3 Astra in Codex, a model of another family and the one that first raised the question" in words
    assert "GPT-6.3 Astra is the model in row 2 of Figure 10." in words
    # The page gives the two models, their rows and the limit of the checking in short; the rounds of
    # reads and corrections are in the credits, which the page links twice.
    assert ("So every part of this audit was written by one of the two models in rows 1 and 2 of Figure 10, and "
            "every check of it came from their two model families. Of the corrections after GPT-6.3 Astra's last "
            "full read, that model read only a part. The rest of them, and the shortening of this page on "
            "2026-12-26, were checked only within the writer's model family.") in words
    assert "The final corrections" not in words
    assert ("The corrections of the other 19 points and of the three points of that narrow read have been checked "
            "only within the writer's model family. The same holds for the shortening of the reader page on "
            "2026-12-26.") in tidy(hand_written("CREDITS.md"))
    # What was known before the checks were written down is said once, among the limits, in full.
    assert ("The main checks were written down on 2026-12-24. By 2026-12-22 the study author had seen the main "
            "numbers of the printed figures and of the leaderboard of 2026-12-17, and had read the released code "
            "without running it, so a match with them is a second derivation and not a blind prediction.") in words
    assert words.index("By 2026-12-22 the study author") > words.index("Limits")
    assert words.count("written down on 2026-12-24") == 2 and "as said at the top" not in words
    assert "The credits tell who did what, and when." in words
    assert read.links.count(page.LINK_BASE + "CREDITS.md") == 2
    # What the page says an added number could come from is what the report says, and no more.
    assert ("Where an added number could come from. §3.2 of the paper gives each signal score a level of its own, "
            "set so that a set of models, the anchor set, keeps its mean score from one computation to the next, "
            "and describes no such level for the index.") in words
    # The sentence that calls it a way follows the case it speaks of, not the released program.
    assert ("If the index had a level of its own, it would differ from the weighted average of its signal scores "
            "by one number, the same for every model that has all nine signal scores ( §3.3 of the checks as "
            "written down ). That is one way such a number could arise. The released program gives the index no "
            "level of its own, and the checks do not establish that the published boards were made in this "
            "way.") in words
    assert "This is a way" not in words
    # The finding opens the section that sums up.
    assert ("In all 20 rows of Figure 10 the printed index is above the weighted average of the printed scores, by "
            "more than rounding to whole numbers allows. The labels allow a common addition, a multiplier or "
            "different tool weights.") in words
    for gone in ("probably", "is anchored separately", "explains the gap"):
        assert gone not in words, gone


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
    # “Both at once” in §4: the four printed ends of the ratio and of the constant lie in their exact
    # ranges, each within one step of its end.
    a10 = results["a10"]
    said = re.search(r"the ratio can lie anywhere from (\d\.\d{4}) to (\d\.\d{4}), each value with a constant that "
                     r"suits it, and the constant anywhere from ([\u2212+]\d+\.\d{2}) to ([\u2212+]\d+\.\d{2}), each "
                     r"value with a ratio that suits it\.", report_text)
    assert said.groups() == ("0.9933", "1.0063", "\u22125.66", "+11.32")
    ratios = [F(end) for end in said.groups()[:2]]
    constants = [F(end.replace("\u2212", "-")) for end in said.groups()[2:]]
    assert a10["r"][0] <= ratios[0] < ratios[1] <= a10["r"][1]
    assert ratios[0] - a10["r"][0] < F(1, 10000) and a10["r"][1] - ratios[1] < F(1, 10000)
    assert a10["c"][0] <= constants[0] < constants[1] <= a10["c"][1]
    assert constants[0] - a10["c"][0] < F(1, 100) and a10["c"][1] - constants[1] < F(1, 100)
    assert ("These four ends are rounded inward; the exact ends are 47075/47396 and 43925/43648 for the ratio, "
            "\u2212123649/21824 and 536709/47396 for the constant.") in report_text
    assert (tuple(a10["r"]), tuple(a10["c"])) == ((F(47075, 47396), F(43925, 43648)), (F(-123649, 21824), F(536709, 47396)))
    # The sentence says that each value goes with some value of the other. Worked out here from the 20
    # rows: with each printed end, the other number has room; one step further out, it has none.
    half = F(1, 2)
    pairs = [(row["M"], row["P"]) for row in results["gaps"]]

    def constants_with(ratio):
        return (max(index - half - ratio * (mean + half) for mean, index in pairs),
                min(index + half - ratio * (mean - half) for mean, index in pairs))

    def ratios_with(constant):
        return (max((index - half - constant) / (mean + half) for mean, index in pairs),
                min((index + half - constant) / (mean - half) for mean, index in pairs))

    assert len(pairs) == 20 and all(mean > half for mean, _ in pairs)
    for inside, outside, room, step in ((ratios, (ratios[0] - F(1, 10000), ratios[1] + F(1, 10000)), constants_with, None),
                                        (constants, (constants[0] - F(1, 100), constants[1] + F(1, 100)), ratios_with, None)):
        for end in inside:
            low_, high_ = room(end)
            assert low_ <= high_, end
        for end in outside:
            low_, high_ = room(end)
            assert low_ > high_, end
    assert "anywhere from about" not in report_text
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


def _no_ratio_with_five_decimals(parts):
    """Ratios that fit all rows remain, but none of them has five decimals."""
    parts[1]["a4"].update(low=F("1.001741"), high=F("1.001749"))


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
    ("one ratio with five decimals fits every row of the page", _no_ratio_with_five_decimals),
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
    ("the range of the addition and that of the multiplier each hold a number with the decimals of the page",
     _a("figure8_plot", "shift", value=(F("0.50001"), F("0.50005")))),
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


def test_the_page_stops_when_the_results_say_that_no_ratio_fits(data, results, released, boards):
    """The results say by a flag of their own whether any ratio fits every row. With the true ends of
    the range and that flag set, the record contradicts itself, and the page is not written."""
    parts = [copy.deepcopy(x) for x in (data, results, released, boards)]
    assert not parts[1]["a4"]["empty"] and parts[1]["a4"]["low"] < parts[1]["a4"]["high"]
    assert page.body(*parts)
    parts[1]["a4"]["empty"] = True
    with pytest.raises(page.ReportError, match="one ratio with five decimals fits every row of the page"):
        page.body(*parts)
