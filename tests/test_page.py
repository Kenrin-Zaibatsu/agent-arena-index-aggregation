"""Tests of the reader page (`index.html`).

    py -3.13 -I -B -m pytest tests -q -p no:cacheprovider

The page is built here from the modules under test, so a changed copy of
`src/` gives a changed page. Its tables are read back from the HTML and
compared, header and rows in order, with values worked out here. Its script is
run under Node (`tests/page_harness.js`) and what it shows is compared with
exact fractions; those tests are skipped when Node is not installed.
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
import report
import source

from conftest import ROOT, SRC
from guards import calls, slug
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
def stage_c_file() -> dict:
    """The same board calculations as the two tables by date, saved as JSON."""
    return json.loads((ROOT / "results" / "stage_c.json").read_text(encoding="utf-8"))["stage_c"]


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


def test_figure8_visual_and_report(read, text, results):
    p = results["figure8_plot"]
    # Data labels, bar lengths and reference ticks share one 0–1 scale.
    bars = re.findall(r'--limit:([\d.]+)%"><span style="width:([\d.]+)%"', text)
    assert len(bars) == 2
    for (limit, width), key in zip(bars, ("six", "nine")):
        assert F(limit) == 60
        assert abs(F(width) / 100 - p[key]["minimax"]) < F(1, 1000000)
    report_text = tidy(" ".join(report._figure8(p)))
    for phrase in ("0.795416", "0.625281", "0.10 point", "0.60", "0.025281", "0.125281"):
        assert phrase in read.text and phrase in report_text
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


@pytest.mark.parametrize("path, value, message", [
    (("nine", "minimax"), F(59, 100), "the Figure 8 sensitivity check"),
    (("figure7a_rounded_matches",), 19, "Figure 7a carries the dots of Figure 8 rounded to two decimals"),
    (("other_rounding", "down", "nine", "fits"), False,
     "of the other ways of rounding only nine free weights with signals rounded down fit the dots"),
    (("figure11", "dot_minus_weighted_labels", "min"), F(1, 100),
     "the drawn dots and half-widths lie on both sides of their labels and within half a point"),
], ids=["bound", "figure7a", "rounding", "sides"])
def test_figure8_report_stops_on_a_changed_conclusion(path, value, message, results):
    changed = copy.deepcopy(results["figure8_plot"])
    assert report._figure8(changed)          # unchanged, the section is written
    x = changed
    for key in path[:-1]:
        x = x[key]
    x[path[-1]] = value
    with pytest.raises(report.ReportError, match=re.escape(message)):
        report._figure8(changed)


def test_figure8_other_rounding_in_all_three_texts(read, results):
    """The page, the report and the README give the same thresholds for the other ways of rounding."""
    p = results["figure8_plot"]
    need = {(way, key): f"{float(p['other_rounding'][way][key]['excess_over_rounding']):.6f}"
            for way in ("down", "up") for key in ("six", "nine")}
    assert need == {("down", "six"): "0.143457", ("down", "nine"): "0.011307",
                    ("up", "six"): "0.564958", ("up", "nine"): "0.239636"}
    report_text = tidy(" ".join(report._figure8(p)))
    readme = tidy((ROOT / "README.md").read_text(encoding="utf-8"))
    inventory = tidy((ROOT / "CLAIM_INVENTORY.md").read_text(encoding="utf-8"))
    for number in need.values():
        assert number in read.text and number in report_text, number
    for surface in (read.text, report_text, readme, inventory):
        assert need["down", "nine"] in surface
    assert "| Down | 0.143457 | 0.011307 |" in report_text and "| Up | 0.564958 | 0.239636 |" in report_text
    assert "fails in 5 of these 6 cases" in report_text
    assert "so this check would not exclude them" in read.text and "so this check would not exclude them" in readme
    # Each threshold stands with its own way of rounding and its own set of weights.
    for sentence in (f"If they were rounded down, the best nine weights would need only about {need['down', 'nine']} point per dot",
                     f"The six tool weights would still need about {need['down', 'six']}.",
                     f"If they were rounded up, the six tool weights would need about {need['up', 'six']} point and all "
                     f"nine about {need['up', 'nine']}."):
        assert sentence in read.text, sentence
    assert f"nine free shares would need only about {need['down', 'nine']} point per dot" in readme
    assert f"nine free weights with the signals rounded down, where about {need['down', 'nine']} point per dot is enough" \
        in report_text
    assert "The paper does not say how the signal scores were rounded" in read.text
    assert "The paper does not say how the signals were rounded" in readme
    assert "The paper does not say how the printed scores were rounded" in report_text
    # What the drawings show about rounding, with the ends as the results have them.
    assert "runs from −0.4962 to +0.3829 point, with 10 rows above zero and 10 below" in report_text
    assert "run from −0.3152 to +0.2573 point, with 14 rows above zero and 6 below" in report_text
    # What this audit found, not what the PDF lacks; and the rounding of the index labels only if the dots show the scores.
    assert "For the nine signals this audit found no finer drawing in the PDF; Figure 6d (p. 13)" in report_text
    assert "For the nine signal scores this audit found no finer drawing in the PDF." in read.text
    assert "For the nine signals this audit found no finer drawing in the PDF." in readme
    assert "So if the dots show the scores, these labels were rounded to the nearest whole number." in report_text
    assert "If the dots show the scores, the index labels of Figure 8 were rounded to the nearest whole number" in read.text
    assert "If the dots show the scores, the index labels of Figure 8 were rounded to the nearest whole number." in readme
    assert "Figure 11, which draws the Alignment Index in the same way" in read.text
    assert "Figure 11, which draws the Alignment Index in the same way" in report_text
    for surface in (read.text, report_text, readme):
        assert "has no finer drawing" not in surface and "The PDF shows" not in surface
    for surface in (readme, inventory):
        assert "whether the signals were rounded to nearest, down or up" in surface
        assert "three ways of rounding" not in surface
    # Figure 7a is described as the same index to two decimals, not as an agreement within a tolerance.
    for surface in (read.text, report_text, readme):
        assert "rounded to two decimals" in surface
        assert "agree within" not in surface and "agree with these centres within" not in surface


def test_figure8_printed_ranges_lie_inside_the_exact_ones(read, results):
    """An end of a range said to fit is rounded inward, and the three texts print the same ends."""
    p = results["figure8_plot"]
    (lo, hi), (rlo, rhi) = p["shift"], p["ratio"]
    surfaces = {"page": read.text, "report": tidy(" ".join(report._figure8(p))),
                "README": tidy((ROOT / "README.md").read_text(encoding="utf-8"))}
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


def test_what_was_not_seen_is_the_signal_scores(read):
    """After the reading of the dots, the texts no longer say that the index was not seen before rounding."""
    texts = {name: tidy((ROOT / name).read_text(encoding="utf-8"))
             for name in ("README.md", "CREDITS.md", "CLAIM_INVENTORY.md", "results/RESULTS.md")}
    texts["page"] = read.text
    for name, words in texts.items():
        assert "index and its nine" not in words, name
        assert "one and the same day" not in words, name
    # The run of the released program gives unrounded scores for the public sample, so the sentence says “published”.
    for name in ("README.md", "CREDITS.md", "results/RESULTS.md"):
        assert "nine signal scores behind a published index were not seen before rounding, for any day" in texts[name] \
            or "nine scores behind a published index were not seen before rounding, for any day" in texts[name], name
    assert "the nine signal scores behind a published index before rounding, for any day" in texts["CLAIM_INVENTORY.md"]
    assert "What was not seen is the nine signal scores behind a published index before rounding, for any day." in read.text
    # Figure 7a also draws the index more finely than the label.
    for name in ("README.md", "results/RESULTS.md", "page"):
        assert "is known more finely than its label only from two drawings in the PDF, Figures 7a and 8" in texts[name], name
        assert "behind an index" not in texts[name] and "only from the dots of Figure 8" not in texts[name], name


def test_the_reviser_of_2026_12_25_is_named_as_the_model_of_row_2(read, data):
    assert data["figure10"][1]["model"] == "GPT-6.3 Astra (Max)"
    texts = {name: tidy((ROOT / name).read_text(encoding="utf-8"))
             for name in ("README.md", "CREDITS.md", "CLAIM_INVENTORY.md", "results/RESULTS.md",
                          "THIRD_PARTY_NOTICES.md", "paper/PROVENANCE.md")}
    texts["page"] = read.text
    for name, words in texts.items():
        # Figure 10 has rows named “GPT-6 Astra” and “GPT-6 Sol”; the tool that revised the audit ran GPT-6.3 Astra.
        assert "GPT-6 in Codex" not in words.replace("“GPT-6 in Codex”", ""), name
    assert "On 2026-12-25 the same model reviewed the corrected files" in texts["README.md"]
    assert "On 2026-12-25 the same model reviewed the corrected files" in read.text
    assert "On 2026-12-25 the same model, GPT-6.3 Astra in Codex, reviewed the corrected files" in texts["results/RESULTS.md"]
    assert "**GPT-6.3 Astra in Codex**, the reader's model again, reviewed the corrected files on 2026-12-25" \
        in texts["CREDITS.md"]
    assert "Revision with the checks of the dots and of the board dates: GPT-6.3 Astra in Codex, 2026-12-25." in read.text
    for name in ("README.md", "results/RESULTS.md", "page", "CREDITS.md"):
        assert "every part of this audit was written by one of the two models in rows 1 and 2 of" in texts[name], name
        assert "every check of it came from their two model families" in texts[name], name
    # How the additions of that day were checked.
    for phrase in ("using another PDF library and another solver", "Its review returned eight points, one of them graded necessary",
                   "A new session of the same model then read that revision",
                   "**Claude Sonnet 5.6 in Claude Code**, a model of the writer's family, read the corrected texts",
                   "It returned nine points, two of them graded necessary",
                   "No model of the reader's family has checked either of the two",
                   "Only the writer's model has checked the corrections to the nine points of the last read",
                   "GPT-6.3 Astra's review of 2026-12-25 covered those changes"):
        assert phrase in texts["CREDITS.md"], phrase
    assert "Claude Sonnet 5.6" not in " ".join(row["model"] for row in data["figure10"])
    assert any(row["model"].startswith("Claude Sonnet 5.5") for row in data["figure10"])
    for name in ("README.md", "results/RESULTS.md", "page"):
        assert "the other model family has not checked those two" in texts[name], name


def test_the_note_under_the_error_chart_has_the_size_of_the_page(text):
    """One text size for running text: the chart's note sets none of its own."""
    style = text[text.index("<style>"):text.index("</style>")]
    assert ".errors .soft { margin: 4px 0 0; }" in style
    sizes = sorted(set(re.findall(r"font(?:-size)?:\s*([^;}]+)", style)))
    assert sizes == ["0.92em ui-monospace, Consolas, monospace", "12px system-ui, sans-serif",
                     '16px/1.55 system-ui, -apple-system, "Segoe UI", sans-serif', "21px", "clamp(26px, 5vw, 34px)",
                     "inherit"]


def test_page_carries_the_disclosure_and_the_limits(read):
    words = read.text
    assert "Claude Fable 5.2 is also the model in row 1 of Figure 10, the table examined here." in words
    assert "The model that wrote this audit is ranked first in the table under test." in words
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


def test_every_write_up_says_which_model_is_ranked_first():
    for name, sentence in (("README.md", "Claude Fable 5.2, is ranked first\n  in the table under test"),
                           ("results/RESULTS.md", "Claude Fable 5.2, is the model in row 1 of Figure 10")):
        assert sentence in (ROOT / name).read_text(encoding="utf-8"), name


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


def test_range_ends_are_rounded_so_that_the_sentence_holds(read, results, boards):
    """An end printed for a range that fits lies inside the exact range; an “at least” or “at most” holds."""
    report_text = tidy(build.render()["results/RESULTS.md"].decode("utf-8"))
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


def test_page_agrees_with_the_report_and_the_readme(read):
    words = read.text
    results = tidy((ROOT / "results" / "RESULTS.md").read_text(encoding="utf-8"))
    readme = tidy((ROOT / "README.md").read_text(encoding="utf-8"))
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
    ("with signals rounded down or up only nine free weights rounded down fit the dots of the page",
     _a("figure8_plot", "other_rounding", "down", "nine", "fits", value=False)),
    ("the drawn index values of the page lie on both sides of their labels and within half a point",
     _a("figure8_plot", "dot_minus_label", "min", value=F(1, 100))),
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
