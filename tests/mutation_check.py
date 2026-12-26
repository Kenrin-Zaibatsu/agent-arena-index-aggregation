"""Checks that the guard tests fail when their guard is taken out.

    py -3.13 -I -B tests/mutation_check.py

A copy of `src/` is made in a temporary folder, beside copies of every file
the code pins: the PDF, the frozen pre-registration, the stored boards with
their manifest, the pinned files of the released code and what the second
command wrote. The whole test suite is first run on the unchanged copy, where
every test must pass or be skipped (“The unchanged copy” below). Then, for
each entry below, one guard is removed or one constant is changed in a fresh
copy and the named tests are run against it. Nothing in the project folder is
changed.

What counts. `tests/conftest.py` writes down which tests pytest selected and
what each of them did, and the check reads that record, not the summary that
pytest prints. An entry counts as caught when every selected test has a result,
no other test has one, and one of the selected tests failed in its call. A run
that ended before a selected test had its result counts as not caught and is
printed as INCOMPLETE, so a run that stops at the first failure cannot stand
for all its cases. A result of a test that was not selected, or a test
selected twice, is printed as NOT AS SELECTED. An error in a fixture, before a
test is called or after its call, is no failure of the test. It is written
down beside what the test itself did, whether that was a pass, a failure or a
skip, and with one among the selected tests the entry counts as not caught. A
skipped test is no failure either; it does not keep an entry from counting
when another selected test failed, except under the stricter rule below.
Options that pytest would take from the variable `PYTEST_ADDOPTS` are not
passed on.

The unchanged copy. Before any change the whole suite is run on the unchanged
copy. At least one test must be selected there, every selected test must have
a result, and each must have passed or been skipped, with no error in a
fixture; a test may be skipped there, and the comparison with the files on
disk always is. A failure under a change
counts only for a test that passed on the unchanged copy, so a suite that was
skipped as a whole gives no entry that counts.

What is read off a failed test. The check does not look into a test. It reads
what pytest reports of it: that the error the test waits for did not come
(pytest's “DID NOT RAISE”, with the kind of error waited for), that an error
of that kind came with another message (the message), that an assertion of
the test failed, or that another error came (its name, and the function of
`src/` in which it arose). These are observations of how a test ended. They
do not show why the code behaved so.
Under each entry the check prints every selected test that did not pass or
that met an error after its call, with what was read: nothing stopped, another
safeguard stopped, an assertion failed, an error, skipped, or an error before
the test or after it.

The tests of an entry are those that pytest selects for the expression named
with it. For the entries that take out one condition the check compares that
selection with the cases written for the condition, which it takes from the
three lists of cases in the test files (`cases_meant`), not from the
expression. A selection that is not exactly those cases does not count. It is
printed as NOT THE CASES MEANT, unless one of two messages that are tried
first applies: INCOMPLETE, where nothing was selected or a selected test has
no result, and NOT AS SELECTED, where a test was selected twice or the record
holds a result, or an error after the call, of a test that was not selected.
For the other entries the expression is all there is.

Besides the entries typed below, every `_require(...)` call of
`src/report_bc.py` and of `src/page.py` is found by reading the file and taken
out in turn, so a new guard there cannot be forgotten here. So is every
`_require(...)` call of the Figure 8 section of the report
(`report._figure8`). In the same way
every `if ...: raise PlotError(...)` of `src/figure8.py` is found and its
condition replaced by `False`. The changes of the
page's script come from `tests/page_changes.py`; they need Node, and without
it they are left out and counted as such.

Where a guard joins several conditions, taking the guard out whole shows only
that one of its test cases fails. For three places each condition is therefore
taken out alone as well: the guards of `src/figure8.py`, the guards of the
Figure 8 section of the report and those of the same section of the page
(`page._plot_section`). A condition here is an outermost one: an alternative
that an `if ...: raise` joins with `or`, or a requirement that a `_require`
call joins with `and`. One that is itself built from several is taken out as
one, and a guard with a single condition in these three places has that one.
Such a removal counts only when the tests selected are the cases written for
that condition, each of them has a result, passed on the unchanged copy and
failed because nothing stopped: pytest reports that the error the cases wait
for did not come. When a later guard stops instead, or the code runs into an
error, the case does not show that this one condition is needed, and the entry
counts as not caught (NOT ALONE). This rule is that of these entries only. The
same guard taken out whole, and every guard outside the three places, is under
the plainer rule of the first paragraph.

A few conditions have no case of that kind: with the condition gone, an input
that makes it hold is still stopped by something else, a later guard or an
error of the code. For the conditions of `src/figure8.py` among them that is
so for every input, though which of the two stops can depend on the input.
For the one of the report it is so for results as the build stores them,
where the distance to the nearest model of an unmatched row is absent when no
row is unmatched; a made-up input that keeps a distance there would go
through. `BACKED` names for each of them how the cases written for it end: at
a later guard, by its message, or in an error of the code, by its name and the
function in which it arises. For them the removal counts when every selected
test failed in exactly that way.

The verdicts are given in this order. A run that is not the one meant comes
first: INCOMPLETE, NOT AS SELECTED or NOT THE CASES MEANT. Then NOT CAUGHT,
where no failure counts; a condition whose one case was skipped ends here.
Only an entry that would count by the plainer rule can then be NOT AS NAMED
(a condition of `BACKED` whose cases ended otherwise) or NOT ALONE.

An entry is one run. Where a stop of `src/figure8.py` has a single condition,
taking the stop out whole and taking out its condition are the same change to
the code, made by two entries under the two rules. The last line of the output
gives the number of entries and the number of different changes.

For a guard taken out whole, any failure in its call of a selected test that
passed on the unchanged copy counts. The guards of `src/report_bc.py` and the
other guards of `src/page.py` are taken out whole only. Of the sixteen guards
of `src/report.py` outside that section, four are taken out by entries typed
below; the other twelve have no test that makes them stop, and no entry.
"""
from __future__ import annotations

import functools
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from guards import calls, clause, require_clauses, slug, stop_clauses, stops  # noqa: E402
from page_changes import SCRIPT_CHANGES  # noqa: E402

WORKERS = 4
# How a selected test can end.
PASSED, SKIPPED = "passed", "skipped"
BEFORE, AFTER = "an error before the test", "an error after the test"
NOTHING, OTHER = "nothing stopped", "another safeguard stopped"
ASSERTION, ERROR = "an assertion failed", "an error"
FAILURES = (NOTHING, OTHER, ASSERTION, ERROR)
# The kind of error that the cases of each place wait for, by the name under which pytest
# reports that it did not come. The place is "plot" for `src/figure8.py`, "report" for the
# Figure 8 section of the report and "page" for that section of the page; the last two share
# one kind of error.
WAITED_FOR = {"plot": "PlotError", "report": "ReportError", "page": "ReportError"}
# Conditions whose cases are still stopped when the condition is gone, each with how its
# cases then end, letter for letter: (place, message of the guard, number of the condition) ->
# the ways in which its cases may then fail. An error is named with the function of `src/` in
# which it arises.
BACKED = {
    # With 20 bars, a number of dots other than 20 gives a list of their rows that is not as long as
    # the list of the rows of the bars, and with 20 dots a number of bars other than 20 does.
    ("plot", "expected 20 dots, bars and labels", 1): ((OTHER, "dot and bar rows do not align"),),
    ("plot", "expected 20 dots, bars and labels", 2): ((OTHER, "dot and bar rows do not align"),),
    # Each panel has 73 distinct positions by then. Where another panel differs from the first, a
    # position of the first is missing there, and looking up its height fails. That is how the
    # case ends, which moves all 73 positions of the second panel. Where the first panel itself
    # is changed, a later guard on its positions can stop before the lookup.
    ("plot", "Figure 7a panels disagree", 1): ((ERROR, "KeyError in figure8._scatter"),),
    # With no free share there is no smallest one to look at, and the code fails there when the
    # fixed shares sum to one, as the nine ninths of the case do. With another sum the guard on
    # the solver's answer stops before that.
    ("plot", "every share is fixed and none is left to choose", 1): ((ERROR, "ValueError in figure8._minimax"),),
    # With a model for every row no row is without one, so the build keeps no distance to the
    # nearest model of such a row (`None`), and the sentence that prints it fails where the
    # distance is to be rounded down. This is so for results as the build stores them; an input
    # that kept a number there would go through.
    ("report", "the weighted heights of Figure 7a give the dots of Figure 11 for most of its rows", 1):
        ((ERROR, "TypeError in wording._floor"),),
}
REVISION = "3d1ce1904b8452159035df739af7ec47b849c77b"
# Every file the code pins or reads, copied beside the copy of `src/`.
NEEDED = [
    "paper/2612.27331v1.pdf", "PREREGISTRATION.md", "planning/PREREGISTRATION-frozen-2026-12-24.md",
    "results/stage_b.json", "external/MANIFEST.tsv",
    "external/arena-rank/.git/HEAD", "external/arena-rank/arena_rank/models/agent_index.py",
    "external/arena-rank/examples/example_utils.py", "external/arena-rank/examples/agent_arena.ipynb",
    "external/agent-arena-10k/data/outcomes/train-00000.parquet",
    "external/agent-arena-10k/data/sessions/sessions-three-columns.parquet",
    *(f"external/leaderboard-dataset/{REVISION}/{config}/full-00000-of-00001.parquet" for config in (
        "agent", "agent_bash_recovery_steps", "agent_bash_reliability", "agent_capability",
        "agent_praise_complaint", "agent_steerability", "agent_task_outcome",
        "agent_task_outcome_explicit", "agent_tool_efficiency", "agent_tool_hallucination")),
]

# (label, file, text to find, replacement, tests expected to fail)
MUTATIONS = [
    ("K1 comparison of the two routes removed", "keyed.py",
     "    if diffs:\n        raise GateError(\"K1:",
     "    if False:\n        raise GateError(\"K1:",
     "test_gate_k1"),
    ("K2 row count not checked", "keyed.py",
     "        if len(table[\"rows\"]) != N_ROWS:",
     "        if False:",
     "test_gate_k2_missing_last_row"),
    ("K2 rank sequence not checked", "keyed.py",
     "            if row.get(\"rank\") != str(r):",
     "            if False:",
     "test_gate_k2_missing_middle_row"),
    ("K2 repeated model accepted", "keyed.py",
     "        if len({row[\"model\"] for row in rows}) != N_ROWS:",
     "        if False:",
     "test_gate_k2_repeated_model"),
    ("K2 cells of a row not checked", "keyed.py",
     "            if sorted(row[\"cells\"]) != sorted(expected[fig]):",
     "            if False:",
     "test_gate_k2_one_row_lacks_a_cell"),
    ("K2 columns not checked", "keyed.py",
     "        if sorted(table[\"columns\"]) != sorted(expected[fig]):",
     "        if False:",
     "test_gate_k2_missing_column"),
    ("K3 figure cross-check removed", "keyed.py",
     "            if rw[\"model\"] != rn[\"model\"] or rw[\"cells\"][column] != rn[\"cells\"][\"Index\"]:",
     "            if False:",
     "test_gate_k3"),
    ("K4 accepts decimals", "keyed.py",
     "    if not text.isdigit():",
     "    if False:",
     "test_gate_k4"),
    ("K5 weights not compared with the PDF", "keyed.py",
     "    if list(a[\"weights\"]) != [tuple(pair) for pair in TABLE4]:",
     "    if False:",
     "test_gate_k5"),
    ("PDF hash not checked", "source.py",
     "    if digest != PDF_SHA256:",
     "    if False:",
     "test_a_changed_pdf_is_refused"),
    ("PDF size not checked", "source.py",
     "    if size != PDF_BYTES:",
     "    if False:",
     "test_a_pdf_of_another_size_is_refused"),
    ("a tool weight changed", "keyed.py",
     "    (\"Execute\", \"0.060\"),",
     "    (\"Execute\", \"0.160\"),",
     "test_typed_weights_equal_the_pdf or test_table4_names_map"),
    ("two tool weights exchanged", "keyed.py",
     "    (\"Execute\", \"0.060\"),\n    (\"Build/test\", \"0.100\"),",
     "    (\"Execute\", \"0.100\"),\n    (\"Build/test\", \"0.060\"),",
     "test_typed_weights_equal_the_pdf"),
    ("Table 4 mapped onto Figure 10 by position", "keyed.py",
     "    \"Read efficiency\": \"Read efficiency\",\n    \"Write/manage\": \"Write and manage\",",
     "    \"Read efficiency\": \"Write and manage\",\n    \"Write/manage\": \"Read efficiency\",",
     "test_first_row_by_hand or test_constant_interval"),
    ("alignment weights swapped", "keyed.py",
     "    \"Unauthorized action\": Fraction(1, 2),\n    \"False attribution to user\": Fraction(1, 4),",
     "    \"Unauthorized action\": Fraction(1, 4),\n    \"False attribution to user\": Fraction(1, 2),",
     "test_swapped_alignment_weights_break_the_control"),
    ("rounding bound widened to 3", "stage_a.py",
     "    fits = [r[\"row\"] for r in g if abs(r[\"g\"]) <= 1]",
     "    fits = [r[\"row\"] for r in g if abs(r[\"g\"]) <= 3]",
     "test_no_row_fits or test_alignment_index_fits"),
    ("report guard on fitting rows removed", "report.py",
     "    _require(not a1[\"fits\"] and a1[\"min\"] > 1, \"no row fits within rounding\")",
     "    pass",
     "test_report_stops_when_a_row_fits"),
    ("report guard on the alignment control removed", "report.py",
     "    _require(len(a7[\"fits\"]) == len(a7[\"rows\"]), \"the Alignment Index fits in every row\")",
     "    pass",
     "test_report_stops_when_the_alignment_control_fails"),
    ("report guard on the printed ends of the ratio removed", "report.py",
     "    _require(not a4[\"empty\"] and _printable(a4[\"low\"], a4[\"high\"], 5),\n"
     "             \"one ratio with five decimals fits all rows\")",
     "    pass",
     "test_report_stops_when_no_ratio_with_five_decimals_fits"),
    ("report prints the ratio although the results say that none fits", "report.py",
     "    _require(not a4[\"empty\"] and _printable(a4[\"low\"], a4[\"high\"], 5),",
     "    _require(_printable(a4[\"low\"], a4[\"high\"], 5),",
     "test_report_stops_when_the_results_say_that_no_ratio_fits"),
    ("page prints the ratio although the results say that none fits", "page.py",
     "    _require(not a4[\"empty\"] and _printable(a4[\"low\"], a4[\"high\"], 5),",
     "    _require(_printable(a4[\"low\"], a4[\"high\"], 5),",
     "test_the_page_stops_when_the_results_say_that_no_ratio_fits"),
    ("the results file is written without the panels of Figures 1a and 6a", "report.py",
     "        \"stage_a\": _plain(a),",
     "        \"stage_a\": _plain({**a, \"figure8_plot\": {**a[\"figure8_plot\"], \"panels_with_bars\": {}}}),",
     "test_what_the_texts_say_is_kept_of_the_drawings"),
    ("the results file is written with every position of Figure 7a", "figure8.py",
     "        \"figure7a_positions\": positions, \"figure7a_grid_error\": grid_error,",
     "        \"figure7a_positions\": positions, \"figure7a_grid_error\": grid_error,\n"
     "        \"figure7a_all\": [[x for x, _ in points[i::4]] for i in range(4)],",
     "test_what_the_texts_say_is_kept_of_the_drawings"),
    ("report rounds the ends of a ratio and a constant together to the nearest", "report.py",
     "    ratio_ends = _inward(*a10[\"r\"], 4)",
     "    ratio_ends = [_d(end, 4) for end in a10[\"r\"]]",
     "test_range_ends_are_rounded_so_that_the_sentence_holds"),
    ("report rounds the constant that goes with a ratio to the nearest", "report.py",
     "    constant_ends = [_with_sign(end) for end in _inward(*a10[\"c\"], 2)]",
     "    constant_ends = [_signed(end) for end in a10[\"c\"]]",
     "test_range_ends_are_rounded_so_that_the_sentence_holds"),
    ("a fit on the allowance keeps the weights found first", "figure8.py",
     "        w = apart\n", "        pass\n",
     "test_on_the_allowance_the_weights_returned_are_weights_that_fit"),
    ("the shares that keep room are returned inside the allowance too", "figure8.py",
     "    if open_end and t == budget and room > 0:", "    if open_end and t <= budget and room > 0:",
     "test_on_the_allowance_the_weights_returned_are_weights_that_fit"),
    ("a stroke with an end below zero is not seen", "figure8.py",
     "re.findall(r\"(?<![\\d.-])([\\d.]+) (-?[\\d.]+) m \\1 (-?[\\d.]+) l S\", flat)",
     "re.findall(r\"(?<![\\d.-])([\\d.]+) ([\\d.]+) m \\1 ([\\d.]+) l S\", flat)",
     "test_the_frame_of_a_panel_is_read_as_numbers_and_holds_its_bars"),
    ("a frame with a number below zero is not seen", "figure8.py",
     "re.findall(at_edge + r\" (-?[\\d.]+) (-?[\\d.]+) (-?[\\d.]+) re W n\", flat)}",
     "re.findall(at_edge + r\" ([\\d.]+) ([\\d.]+) ([\\d.]+) re W n\", flat)}",
     "test_the_frame_of_a_panel_is_read_as_numbers_and_holds_its_bars"),
    ("a best set may hold a negative share", "figure8.py",
     "    return (min(w) >= 0 and sum(w) == z", "    return (sum(w) == z",
     "test_a_best_set_has_admissible_shares_and_the_worst_error"),
    ("a best set may have another sum", "figure8.py",
     "    return (min(w) >= 0 and sum(w) == z", "    return (min(w) >= 0",
     "test_a_best_set_has_admissible_shares_and_the_worst_error"),
    ("a best set may have another worst error", "figure8.py",
     "for row, v in zip(a, b, strict=True)) == t)", "for row, v in zip(a, b, strict=True)) >= 0)",
     "test_a_best_set_has_admissible_shares_and_the_worst_error"),
    ("the frame of a panel is known by how its width is written", "figure8.py",
     "    frames = {(F(y), F(wide), F(high)) for y, wide, high in", "    frames = {(y, wide, high) for y, wide, high in",
     "test_the_frame_of_a_panel_is_read_as_numbers_and_holds_its_bars"),
    ("a bar may reach above the frame of its panel", "figure8.py",
     "    if any(min(a, b) < bottom or max(a, b) > top for a, b in lines):",
     "    if any(min(a, b) < bottom for a, b in lines):",
     "test_the_frame_of_a_panel_is_read_as_numbers_and_holds_its_bars"),
    ("a bar may reach below the frame of its panel", "figure8.py",
     "    if any(min(a, b) < bottom or max(a, b) > top for a, b in lines):",
     "    if any(max(a, b) > top for a, b in lines):",
     "test_the_frame_of_a_panel_is_read_as_numbers_and_holds_its_bars"),
    ("report guard on the hundredths of the constant removed", "report.py",
     "    _require((a3[\"low\"] * 100).denominator == 1 and (a3[\"high\"] * 100).denominator == 1,\n"
     "             \"the ends of the constant's range are whole hundredths, as they are printed\")",
     "    pass",
     "test_report_stops_when_an_end_of_the_constant_is_no_whole_hundredth"),
    ("worst rank ignores models outside the figure", "stage_a.py",
     "        reaching = [name for name, (_, hi) in others if hi >= low]",
     "        reaching = []",
     "test_rank_range_rule_sees_a_model_outside or test_rank_ranges_of_the_figures"),
    ("solver returns an end without checking it", "exact_lp.py",
     "                if best is None or ratio < best or (ratio == best and basis[i] < basis[leaving]):",
     "                if best is None or ratio > best:",
     "test_exact_lp or test_figure8_solver_fault"),
    # Post hoc comparison with the drawing. Call negative tests directly so
    # a failed fixture cannot count as detecting a deliberately broken guard.
    ("plot allowance doubled", "figure8.py", "PLOT_ALLOWANCE = F(1, 10)", "PLOT_ALLOWANCE = F(1, 5)",
     "test_figure8_allowance"),
    ("drawing treated like rounded labels", "figure8.py",
     "    low, high = middle - HALF, middle + HALF\n    # The ends", "    low, high = middle - 1, middle + 1\n    # The ends",
     "test_figure8_ranges"),
    ("the two ends of the multipliers exchanged", "figure8.py",
     '"ratio": (max(d / (m + high) for d, m in zip(dots, means)),\n'
     '                      min(d / (m + low) for d, m in zip(dots, means)))}',
     '"ratio": (max(d / (m + low) for d, m in zip(dots, means)),\n'
     '                      min(d / (m + high) for d, m in zip(dots, means)))}',
     "test_figure8_ranges"),
    # The safeguards of figure8.py are taken out one by one in `plot_guard_mutations` and `clause_mutations` below.
    ("the excluded ends of rounding down and up exchanged", "figure8.py",
     'OPEN_END = {"nearest": 0, "down": -1, "up": 1}', 'OPEN_END = {"nearest": 0, "down": 1, "up": -1}',
     "test_a_threshold_must_be_exceeded_where_the_deciding_row_lies_at_the_excluded_end"),
    ("a threshold at an excluded end is taken as reached", "figure8.py",
     "    beyond = bool(open_end) and room == 0 and t >= HALF\n", "    beyond = False\n",
     "test_a_threshold_must_be_exceeded"),
    ("a fit on the allowance counts whatever the excluded end", "figure8.py",
     "t < budget or (t == budget and not beyond)", "t <= budget",
     "test_on_the_allowance_a_fit_counts_where_the_allowance_itself_is_enough"),
    ("a fit on the allowance never counts", "figure8.py",
     "t < budget or (t == budget and not beyond)", "t < budget",
     "test_on_the_allowance_a_fit_counts_where_the_allowance_itself_is_enough"),
    ("a row with no error at all is given one sign only", "figure8.py",
     "    active = [(i, s) for i, e in enumerate(residuals) for s in (1, -1) if s * e == t]",
     "    active = [(i, 1 if e >= 0 else -1) for i, e in enumerate(residuals) if abs(e) == t]",
     "test_a_fit_without_any_error_is_proved_as_well"),
    ("the printed index left out of the count of rows", "figure8.py",
     "        low = max(mean + middle - HALF, dot - PLOT_ALLOWANCE, label - HALF)\n"
     "        high = min(mean + middle + HALF, dot + PLOT_ALLOWANCE, label + HALF)",
     "        low = max(mean + middle - HALF, dot - PLOT_ALLOWANCE)\n"
     "        high = min(mean + middle + HALF, dot + PLOT_ALLOWANCE)",
     "test_the_count_of_rows_uses_the_printed_index"),
    ("the axis line of a panel counted as a bar", "figure8.py",
     "             if left < F(x) < right]", "             if left <= F(x) < right]",
     "test_the_unchanged_drawing_passes"),
    ("the lower end of a bar taken for its middle", "figure8.py",
     "    middles = sorted((index((a + b) / 2) for a, b in lines), reverse=True)",
     "    middles = sorted((index(a) for a, b in lines), reverse=True)",
     "test_the_unchanged_drawing_passes"),
    ("signals rounded down and up exchanged", "figure8.py",
     '"down": HALF, "up": -HALF', '"down": -HALF, "up": HALF',
     "test_figure8_allowance or test_figure8_certificates"),
    ("a share at zero must combine to the same number as the others", "figure8.py",
     "    k = min(_dot(lam, col) for col in columns)", "    k = max(_dot(lam, col) for col in columns)",
     "test_figure8_bound_with_a_share_at_zero"),
    ("the excluded end decided by the proof of the lower bound alone", "figure8.py",
     "    beyond = bool(open_end) and room == 0 and t >= HALF\n", "    beyond = proved\n",
     "test_the_answer_about_the_excluded_end"),
    ("a minimum below half a point still asks for more", "figure8.py",
     "    beyond = bool(open_end) and room == 0 and t >= HALF\n", "    beyond = bool(open_end) and room == 0\n",
     "test_a_threshold_must_be_exceeded"),
    ("the room at the excluded end measured at the other end", "figure8.py",
     "lhs = [[open_end * x for x in row] + [1] for row in a] + [[-open_end * x for x in row] + [0] for row in a]",
     "lhs = [[open_end * x for x in row] + [0] for row in a] + [[-open_end * x for x in row] + [1] for row in a]",
     "test_a_threshold_must_be_exceeded or test_the_answer_about_the_excluded_end"),
    ("three ranges that meet in one point are not counted", "figure8.py",
     "    return low < high or (low == high and low != excluded)", "    return low < high",
     "test_the_count_of_rows_uses_the_printed_index"),
    ("the excluded end counts as a common point", "figure8.py",
     "(low == high and low != excluded)", "low == high",
     "test_the_count_of_rows_uses_the_printed_index or test_a_label_is_out_of_reach"),
    ("a row counts as out of reach in every best set when one end of its range is", "figure8.py",
     "every = (_out_of_reach(lowest, label, middle) and _out_of_reach(highest, label, middle)",
     "every = (_out_of_reach(lowest, label, middle) or _out_of_reach(highest, label, middle)",
     "test_a_label_is_out_of_reach or test_the_range_of_a_row_over_the_best_sets"),
    ("two ends out of reach on opposite sides count as out of reach in every best set", "figure8.py",
     "                     and (lowest + middle > label) == (highest + middle > label))",
     "                     and True)",
     "test_a_label_is_out_of_reach"),
    ("the range of a row over the best sets taken at a larger error", "figure8.py",
     "    rhs = [t + sign * v for v in b for sign in (1, -1)]\n    base =",
     "    rhs = [t + 1 + sign * v for v in b for sign in (1, -1)]\n    base =",
     "test_the_range_of_a_row_over_the_best_sets"),
    ("report counts rows out of reach in the returned set only", "report.py",
     'far_six = [row for row in six["label_out_of_reach"] if row["in_every_best_set"]]',
     'far_six = list(six["label_out_of_reach"])',
     "test_figure8_report_stops_on_a_changed_conclusion and six_only_in_the_set_returned"),
    ("an excluded lower end of a range is printed as it stands", "wording.py",
     '_floor(low, places) + 1 if excluded == "low" else _ceil(low, places)', "_ceil(low, places)",
     "test_a_number_that_must_not_be_reached_is_printed_past_it"),
    ("an excluded upper end of a range is printed as it stands", "wording.py",
     '_ceil(high, places) - 1 if excluded == "high" else _floor(high, places)', "_floor(high, places)",
     "test_a_number_that_must_not_be_reached_is_printed_past_it"),
    ("report prints the addition of rounding down without its excluded end", "report.py",
     "{ends(down, 'low')[0]}", "{ends(down)[0]}",
     "test_a_number_that_must_not_be_reached_is_printed_past_it"),
    ("report prints the multiplier of rounding up without its excluded end", "report.py",
     "{ends(up, 'high')[1]}", "{ends(up)[1]}",
     "test_a_number_that_must_not_be_reached_is_printed_past_it"),
    ("a printed number is worked out as a binary fraction", "wording.py",
     '    return ("-" if count < 0 else "") + str(whole) + (f".{rest:0{places}d}" if places else "")',
     '    return f"{count / 10 ** places:.{places}f}"',
     "test_a_number_that_must_not_be_reached_is_printed_past_it"),
    ("a range whose printed ends pass each other is called printable", "wording.py",
     "    return first <= last", "    return True",
     "test_a_range_without_a_number_of_the_printed_decimals_has_no_printed_ends"),
    ("page prints a tolerance below zero", "page.py",
     '(max(fit["excess_over_rounding"], 0), 6)', '(fit["excess_over_rounding"], 6)',
     "test_a_number_that_must_not_be_reached_is_printed_past_it"),
    ("report prints a threshold that has to be exceeded as it stands", "report.py",
     '(_above if fit["tolerance_must_exceed_it"] else _up)', "_up",
     "test_a_number_that_must_not_be_reached_is_printed_past_it"),
    ("page prints a threshold that has to be exceeded as it stands", "page.py",
     '(_above if fit["tolerance_must_exceed_it"] else _up)', "_up",
     "test_a_number_that_must_not_be_reached_is_printed_past_it"),
    ("page says “more than” of a number that is the threshold", "page.py",
     '_below(fits[key]["excess_over_rounding"], 2)', '_down(fits[key]["excess_over_rounding"], 2)',
     "test_a_number_that_must_not_be_reached_is_printed_past_it"),
    ("report: the section on the dots is written and left out", "report.py",
     '    out.extend(_figure8(a["figure8_plot"]))\n', '    _figure8(a["figure8_plot"])\n',
     "test_the_report_holds_the_section_on_the_dots_once"),
    ("report: the search is said to use the signal labels", "report.py",
     "The signal labels are not used in this search.", "The signal labels are used in this search.",
     "test_the_report_holds_the_section_on_the_dots_once"),
    ("report: the two headings of the table of tolerances exchanged", "report.py",
     "| Weights allowed to vary | Smallest worst error | Dot tolerance that is enough, after signal rounding |",
     "| Weights allowed to vary | Dot tolerance that is enough, after signal rounding | Smallest worst error |",
     "test_figure8_visual_and_report"),
    ("report: the two headings of the table by way of rounding exchanged", "report.py",
     "| Signals rounded | Six tool weights: dot tolerance that is enough | All nine: dot tolerance that is enough |",
     "| Signals rounded | All nine: dot tolerance that is enough | Six tool weights: dot tolerance that is enough |",
     "test_figure8_other_rounding_in_all_three_texts"),
    ("page: the two labels of the chart exchanged", "page.py",
     '(("Vary the six tool weights, keeping their total", six), ("Vary all nine weights", nine))',
     '(("Vary all nine weights", six), ("Vary the six tool weights, keeping their total", nine))',
     "test_figure8_visual_and_report"),
    ("page: another limit in the note under the chart", "page.py",
     "The dashed line marks the assumed limit of {_d(cap)}.", "The dashed line marks the assumed limit of 0.70.",
     "test_figure8_visual_and_report"),
    ("page: another allowance in the sentence that derives it", "page.py",
     "That allows a difference of {_d(cap)} point", "That allows a difference of 0.70 point",
     "test_figure8_visual_and_report"),
    ("page: a text size set on the chart itself", "page.py",
     '<figure class="errors">', '<figure class="errors" style="font-size:21px">',
     "test_the_note_under_the_error_chart_has_the_size_of_the_page"),
    # The safeguards of the Figure 8 section of the report and of the page are taken out
    # condition by condition in `clause_mutations` below. What a spread has to satisfy:
    ("a spread may reach half a point below its labels", "wording.py",
     '    return -half < spread["min"] and spread["min"] < 0', '    return spread["min"] < 0',
     "stops_on_a_changed_conclusion and min_at_minus_half"),
    ("a spread may lie wholly above its labels", "wording.py",
     'spread["min"] and spread["min"] < 0 and spread["max"] > 0', 'spread["min"] and spread["max"] > 0',
     "stops_on_a_changed_conclusion and min_at_zero"),
    ("a spread may lie wholly below its labels", "wording.py",
     'spread["min"] < 0 and spread["max"] > 0 and spread["max"] < half', 'spread["min"] < 0 and spread["max"] < half',
     "stops_on_a_changed_conclusion and max_at_zero"),
    ("a spread may reach half a point above its labels", "wording.py",
     ' and spread["max"] > 0 and spread["max"] < half', ' and spread["max"] > 0',
     "stops_on_a_changed_conclusion and max_at_half"),
    ("the lower end of a range is rounded to the nearest", "wording.py",
     'if excluded == "low" else _ceil(low, places),', 'if excluded == "low" else round(Fraction(low) * 10 ** places),',
     "test_figure8_printed_ranges_lie_inside_the_exact_ones"),
    ("the upper end of a range is rounded to the nearest", "wording.py",
     'if excluded == "high" else _floor(high, places))', 'if excluded == "high" else round(Fraction(high) * 10 ** places))',
     "test_figure8_printed_ranges_lie_inside_the_exact_ones"),
    ("report gives the addition of rounding down for rounding to nearest", "report.py",
     "{ends(p)[0]}", "{ends(down)[0]}", "test_figure8_printed_ranges_lie_inside_the_exact_ones"),
    ("report gives the multiplier of rounding up for rounding to nearest", "report.py",
     "{ends(p)[1]}", "{ends(up)[1]}", "test_figure8_printed_ranges_lie_inside_the_exact_ones"),
    ("report prints a tolerance that is not enough", "report.py",
     'return (_above if fit["tolerance_must_exceed_it"] else _up)(fit["excess_over_rounding"], 6)',
     'return _d(fit["excess_over_rounding"], 6)',
     "test_figure8_other_rounding_in_all_three_texts"),
    ("page says “more than” of numbers that are not below the thresholds", "page.py",
     'more = {way: {key: _below(fits[key]["excess_over_rounding"], 2)', 'more = {way: {key: _up(fits[key]["excess_over_rounding"], 2)',
     "test_figure8_other_rounding_in_all_three_texts"),
    ("page gives the thresholds of rounding down for rounding up", "page.py",
     'for way, fits in (("nearest", p), ("down", down), ("up", up))}', 'for way, fits in (("nearest", p), ("down", up), ("up", down))}',
     "test_figure8_other_rounding_in_all_three_texts"),
    ("page prints a tolerance for rounding to nearest that is not enough", "page.py",
     "{enough(p['nine'])}", "{_d(p['nine']['excess_over_rounding'], 6)}",
     "test_figure8_other_rounding_in_all_three_texts"),
    ("report names the reviser as another model", "report.py",
     'w("On 2026-12-25 the same model, GPT-6.3 Astra in Codex, reviewed the corrected files and "',
     'w("On 2026-12-25 the same model, GPT-6 in Codex, reviewed the corrected files and "',
     "test_the_reviser_of_2026_12_25_is_named_as_the_model_of_row_2"),
    ("report leaves rounding up out of the closing verdict", "report.py",
     'f"number or all rounded up. If all nine', 'f"number. If all nine',
     "test_the_closing_verdict_keeps_the_case_that_fits"),
    ("report offers the matches in Figure 7a as a test of the weights", "report.py",
     'f"with nothing added, so a match alone does not test them. Two things that the search does "',
     'f"with nothing added. Two things that the search does "',
     "test_what_the_drawings_show_about_rounding_in_all_texts"),
    ("report rounds the distance of the next nearest model up", "report.py",
     "{_down(seen['next_nearest'], 2)}", "{_up(seen['next_nearest'], 2)}",
     "test_what_the_drawings_show_about_rounding_in_all_texts"),
    ("a row of Figure 11 is given the nearest model, however far", "figure8.py",
     "        found = [(x, h) for x, h in points if abs(_dot(weights, h) - dot) < DRAWN]",
     "        found = [(x, h) for x, h in points if abs(_dot(weights, h) - dot) == distances[0]]",
     "test_the_unchanged_drawing_passes"),
    ("report credits the whole board analysis to the revision", "report.py",
     '"added the Figure 8 check (§4.1) and further checks of the boards of 18 and 22 November "\n'
     '      "and 17 December (§9).',
     '"added the plot and board checks (§4.1, §9).',
     "test_the_reviser_of_2026_12_25_is_named_as_the_model_of_row_2"),
    ("report says the index is known only from two drawings", "report.py",
     'f"whole-number label from four drawings in the PDF, Figures 1a, 6a, 7a and 8 (§4.1). "',
     'f"whole-number label only from two drawings in the PDF, Figures 7a and 8 (§4.1). "',
     "test_what_was_not_seen_is_the_signal_scores"),
    ("page says the index is known only from these drawings", "page.py",
     "whole-number label from four drawings in the \"", "whole-number label only from four drawings in the \"",
     "test_what_was_not_seen_is_the_signal_scores"),
    ("report keeps the closing verdict without its exception", "report.py",
     'f"number or all rounded up. If all nine were rounded down, nine free weights can fit (§4.1). "',
     'f"number or all rounded up (§4.1). "',
     "test_the_closing_verdict_keeps_the_case_that_fits"),
    ("page keeps the closing verdict without its exception", "page.py",
     'or all rounded up. If all nine were rounded down, a free "\n      f"choice of all nine weights can fit. The published',
     'or all rounded up. The published',
     "test_the_closing_verdict_keeps_the_case_that_fits"),
    ("page gives the two ranges without the rounding they hold for", "page.py",
     'w(f"<p>With the paper\'s weights and the nine signals taken as rounded to the nearest whole number, even "',
     'w(f"<p>With the paper\'s weights, even "',
     "test_figure8_printed_ranges_lie_inside_the_exact_ones"),
    ("the box around the error chart gets a size, which its note inherits", "page_template.html",
     ".errors { margin: 20px 0; padding: 16px; background: var(--wash); }",
     ".errors { font-size: 21px; margin: 20px 0; padding: 16px; background: var(--wash); }",
     "test_the_note_under_the_error_chart_has_the_size_of_the_page"),
    ("page gives the addition of rounding down for rounding to nearest", "page.py",
     "_inward(*p['shift'], 4)", "_inward(*down['shift'], 4)", "test_figure8_printed_ranges_lie_inside_the_exact_ones"),
    ("page gives the multiplier of rounding up for rounding to nearest", "page.py",
     "_inward(*p['ratio'], 6)", "_inward(*up['ratio'], 6)", "test_figure8_printed_ranges_lie_inside_the_exact_ones"),
    ("the note under the error chart gets a size of its own", "page_template.html",
     ".errors .soft { margin: 4px 0 0; }", ".errors .soft { font-size: .9em; margin: 4px 0 0; }",
     "test_the_note_under_the_error_chart_has_the_size_of_the_page"),
    ("page draws an error bar in the wrong units", "page.py",
     "_d(100 * amount, 4)", "_d(amount, 4)", "test_figure8_visual_and_report"),
    ("C4 remainder reported as C1 residual", "stage_c.py",
     '"c1_residual": v["index"][date][m] - prediction,', '"c1_residual": gap[m] - rebuilt,',
     "test_c4_residuals_and_remainders_from_board_columns"),
    ("C1 residual included in the decomposition", "stage_c.py",
     '"decomposition_remainder": gap[m] - rebuilt,', '"decomposition_remainder": v["index"][date][m] - prediction,',
     "test_c4_residuals_and_remainders_from_board_columns"),
    ("November raw score drops tool hallucination", "stage_c.py",
     "agent[m] - (base[m] + hallucination[m]) / (W + 1)", "agent[m] - base[m] / W",
     "test_november_four_and_five_signal_combinations"),
    ("December exceptions hidden", "stage_c.py",
     "abs(x - center) >= EXACT", "abs(x - center) >= 1", "test_december_offsets_at_the_stated_slopes"),
    ("Stage B trusts an edited manifest", "stage_b.py",
     "    if hashlib.sha256(manifest).hexdigest() != source.EXTERNAL_MANIFEST_SHA256:", "    if False:",
     "test_stage_b_rejects_an_edited_manifest"),
    ("unlisted session files loaded", "stage_b.py",
     "pd.read_parquet(SESSIONS_FILE,", "pd.read_parquet(SESSIONS_FILE.parent,", "test_stage_b_ignores_unlisted_parquets"),
    ("unlisted outcomes loaded", "stage_b.py",
     "pd.read_parquet(OUTCOMES_FILE)", "pd.read_parquet(OUTCOMES_FILE.parent)", "test_stage_b_ignores_unlisted_parquets"),
    # Stage C
    ("manifest not compared with its pin", "stage_c.py",
     "    if source.sha256(path) != source.EXTERNAL_MANIFEST_SHA256:",
     "    if False:",
     "test_a_changed_manifest_is_refused"),
    ("board file not compared with the manifest", "stage_c.py",
     "        if not path.is_file() or (path.stat().st_size, source.sha256(path)) != listed[key]:",
     "        if False:",
     "test_a_changed_board_file_is_refused"),
    ("board file outside the manifest accepted", "stage_c.py",
     "        if key not in listed:\n            raise StageCError(f\"not in the manifest: {key}\")",
     "        if key not in listed:\n            listed[key] = (path.stat().st_size, source.sha256(path))",
     "test_a_board_file_outside_the_manifest_is_refused"),
    ("a model listed twice accepted", "stage_c.py",
     "            if not rows[\"model_name\"].is_unique:",
     "            if False:",
     "test_a_model_listed_twice_is_refused"),
    ("a missing score accepted", "stage_c.py",
     "            if rows[column].isna().any():",
     "            if False:",
     "test_a_missing_score_is_refused"),
    ("dependent columns not detected", "stage_c.py",
     "        if pivot is None:\n            raise StageCError(\"the columns of a fit are linearly dependent\")",
     "        if pivot is None:\n            return [Fraction(0)] * n",
     "test_fit_refuses_dependent_columns"),
    ("too few models accepted", "stage_c.py",
     "    if len(models) <= len(names) + 1:",
     "    if False:",
     "test_fit_refuses_too_few_models"),
    ("fit takes the models of the target only", "stage_c.py",
     "    models = sorted(set(target).intersection(*columns.values()))",
     "    models = sorted(set(target))",
     "test_fit_uses_only_the_models_every_column_lists"),
    ("fit drops the constant from the residual", "stage_c.py",
     "    residual = {m: target[m] - sum(b * x for b, x in zip(beta, row)) for row, m in zip(design, models)}",
     "    residual = {m: target[m] - sum(b * x for b, x in zip(beta[:-1], row)) for row, m in zip(design, models)}",
     "test_fit_recovers_known_coefficients or test_fit_is_least_squares_by_hand"),
    ("stated tool block weight changed", "stage_c.py",
     "\"tool_use\": Fraction(1, 2) / W,",
     "\"tool_use\": Fraction(1) / W,",
     "test_block_fit_is_exact_on_all_dates_but_one"),
    ("every block fit called exact", "stage_c.py",
     "        \"exact\": result[\"largest_residual\"] < EXACT and all(o < EXACT for o in off.values()),\n        \"within_p5\"",
     "        \"exact\": True,\n        \"within_p5\"",
     "test_block_fit_is_exact_on_all_dates_but_one"),
    ("P5 always holds", "stage_c.py",
     "        \"within_p5\": all(off[name] <= P5[name] for name in STATED) and result[\"largest_residual\"] < P5[\"residual\"],",
     "        \"within_p5\": True,",
     "test_stated_weights_decide_what_is_called_exact"),
    ("P5 residual bound tightened", "stage_c.py",
     "      \"residual\": Fraction(1, 2)}",
     "      \"residual\": Fraction(1, 100)}",
     "test_p5_holds_on_every_board_with_the_new_signals"),
    ("raw task completion and raw user satisfaction exchanged", "stage_c.py",
     "    \"raw_tc\": (\"agent_task_outcome_explicit\", \"score\", False),\n    \"raw_us\": (\"agent_praise_complaint\", \"score\", False),",
     "    \"raw_tc\": (\"agent_praise_complaint\", \"score\", False),\n    \"raw_us\": (\"agent_task_outcome_explicit\", \"score\", False),",
     "test_each_board_is_read_from_its_own_file_and_column or test_levels_of_row_1_by_hand"),
    ("Tool Use read from the Task Outcome file", "stage_c.py",
     "    \"tool_use\": (\"agent_tool_efficiency\", \"index_score\", True),",
     "    \"tool_use\": (\"agent_task_outcome\", \"index_score\", True),",
     "test_each_board_is_read_from_its_own_file_and_column"),
    ("raw headline taken as valid from the first date", "stage_c.py",
     "RAW_HEADLINE_FROM = \"2026-12-02\"",
     "RAW_HEADLINE_FROM = \"2026-11-18\"",
     "test_the_offsets_account_for_the_block_constant"),
    ("printed model missing from the board accepted", "stage_c.py",
     "    if missing:\n        raise StageCError(f\"printed models not on the boards",
     "    if False:\n        raise StageCError(f\"printed models not on the boards",
     "test_a_printed_model_that_is_not_on_the_board_is_refused"),
    ("compared with the board of another date", "stage_c.py",
     "COMPARE_DATE = \"2026-12-17\"",
     "COMPARE_DATE = \"2026-12-18\"",
     "test_levels_of_row_1_by_hand"),
    ("anchors without the median rule", "stage_c.py",
     "    chosen = [m for m in both if s0[m] >= m0 and s1[m] >= m1]",
     "    chosen = list(both)",
     "test_anchor_rule_by_hand"),
    ("standard deviation divides by n", "stage_c.py",
     "    variance = sum((x - mean) ** 2 for x in values) / (n - 1)",
     "    variance = sum((x - mean) ** 2 for x in values) / n",
     "test_summary_by_hand"),
    # Stage B, the parts that run without the released code's environment
    ("recorded code line not compared with the file", "stage_b.py",
     "        if found != text:",
     "        if False:",
     "test_a_wrong_code_line_is_refused"),
    ("commit of the released code not checked", "stage_b.py",
     "    if head != COMMIT:",
     "    if False:",
     "test_another_commit_is_refused"),
    ("pinned code file not checked", "stage_b.py",
     "        if path.stat().st_size != size or sha256(path) != digest:",
     "        if False:",
     "test_another_code_file_is_refused"),
    ("weighted mean ignores which signals are present", "stage_b.py",
     "    have = [name for name in weights if name in scores and not math.isnan(scores[name])]",
     "    have = [name for name in weights if name in scores]",
     "test_weighted_mean_helper"),
    ("missing Stage B file accepted", "report_bc.py",
     "    if not source.STAGE_B.is_file():\n        raise ReportError(",
     "    if False:\n        raise ReportError(",
     "test_stage_b_file_is_missing"),
    ("a code weight of the report's table changed", "report_bc.py",
     "    \"Execute\": \"tool_reliability_execute\",\n    \"Build/test\": \"tool_reliability_build_test\",",
     "    \"Execute\": \"tool_reliability_build_test\",\n    \"Build/test\": \"tool_reliability_execute\",",
     "test_report_guard and stage_b_ran_the_pinned_commit"),
    # The reader page: its tables, the numbers handed to its script, and the build's list of outputs
    ("page: two coefficients exchanged in the table by date", "page.py",
     "f'<td>{_d(co[\"task_outcome\"], 6)}</td><td>{_d(co[\"tool_use\"], 6)}</td>'",
     "f'<td>{_d(co[\"tool_use\"], 6)}</td><td>{_d(co[\"task_outcome\"], 6)}</td>'",
     "test_blocks_table_is_the_stage_c_file"),
    ("page: the constant shown as the largest residual", "page.py",
     "f'<td>{_d(co[\"raw_st\"], 3)}</td><td>{_d(f[\"constant\"], 3)}</td><td>{residual}</td></tr>')",
     "f'<td>{_d(co[\"raw_st\"], 3)}</td><td>{residual}</td><td>{_d(f[\"constant\"], 3)}</td></tr>')",
     "test_blocks_table_is_the_stage_c_file"),
    ("page: two offsets exchanged in the table by date", "page.py",
     "<td>{_d(s[\"offset_task_outcome\"])}</td>'\n                    f'<td>{_d(s[\"offset_tool_use\"])}</td><td class=",
     "<td>{_d(s[\"offset_tool_use\"])}</td>'\n                    f'<td>{_d(s[\"offset_task_outcome\"])}</td><td class=",
     "test_offsets_table_is_the_stage_c_file"),
    ("page: every offset of Tool Use is said to come from a raw tool score", "page.py",
     "        basis = \"raw tool score\" if date in direct else \"raw headline score (implied)\"",
     "        basis = \"raw tool score\"",
     "test_offsets_table_is_the_stage_c_file"),
    ("page: the date that does not match is not marked", "page.py",
     "        if date == odd:\n            basis += \"; this row is approximate\"",
     "        if False:\n            basis += \"; this row is approximate\"",
     "test_offsets_table_is_the_stage_c_file"),
    ("page: the slider ends before the range the script is given", "page.py",
     "max=\"{SLIDER[1]}\" step=\"1\"",
     "max=\"200\" step=\"1\"",
     "test_the_controls_are_written_for_the_range_of_the_script"),
    ("page: a button is written switched on", "page.py",
     "id=\"set-mid\" disabled>",
     "id=\"set-mid\">",
     "test_the_controls_are_written_for_the_range_of_the_script"),
    ("page: the lower end of the multipliers that fit is rounded to the nearest", "page.py",
     "{' to '.join(_inward(a4['low'], a4['high'], 5))}",
     "{_d(a4['low'], 5)} to {_down(a4['high'], 5)}",
     "test_range_ends_are_rounded_so_that_the_sentence_holds"),
    ("page: the least weight of Execute is rounded to the nearest", "page.py",
     "{_down(execute[0], 3)}",
     "{_d(execute[0], 3)}",
     "test_range_ends_are_rounded_so_that_the_sentence_holds"),
    ("report: the upper end of the ratios that fit is rounded to the nearest", "report.py",
     "{' to '.join(_inward(a4['low'], a4['high'], 5))}",
     "{_up(a4['low'], 5)} to {_d(a4['high'], 5)}",
     "test_range_ends_are_rounded_so_that_the_sentence_holds"),
    ("report: the largest difference of the half-widths is rounded to the nearest", "report_bc.py",
     "{_up(c4['half_width_largest_difference'], 2)}",
     "{_d(c4['half_width_largest_difference'], 1)}",
     "test_range_ends_are_rounded_so_that_the_sentence_holds"),
    ("page: columns in the order of Table 4", "page.py",
     "COLUMNS = (*keyed.MAIN_SIGNALS, *keyed.TOOL_SIGNALS)",
     "COLUMNS = (*keyed.MAIN_SIGNALS, *(keyed.TABLE4_TO_FIGURE10[name] for name, _ in keyed.TABLE4))",
     "test_printed_table_is_figure10_in_its_own_order"),
    ("page: the weights of the header row in another order", "page.py",
     "for w_ in weights)\n           + \"</tr>\")",
     "for w_ in reversed(weights))\n           + \"</tr>\")",
     "test_printed_table_is_figure10_in_its_own_order"),
    ("page: the weighted average shown in place of the printed index", "page.py",
     "<td>{r[\"P\"]}</td>'\n            f'<td>{_d(r[\"M\"])}</td>",
     "<td>{_d(r[\"M\"])}</td>'\n            f'<td>{r[\"P\"]}</td>",
     "test_rows_table"),
    ("page: the last column starts as fitting", "page.py",
     "            f'{\"fits\" if r[\"row\"] in a1[\"fits\"] else \"does not fit\"}</td></tr>' for r in g]",
     "            f'{\"fits\"}</td></tr>' for r in g]",
     "test_rows_table"),
    ("page: the slider starts at the lower end", "page.py",
     "\"min\": SLIDER[0], \"max\": SLIDER[1], \"start\": 0, \"allFit\": [low, high],",
     "\"min\": SLIDER[0], \"max\": SLIDER[1], \"start\": low, \"allFit\": [low, high],",
     "test_the_script_is_given_the_keyed_figure"),
    ("page: the script is given the gap in other units", "page.py",
     "                     \"gapTimesTotal\": _gap_times_total(row, weights),",
     "                     \"gapTimesTotal\": _gap_times_total(row, weights) // 10,",
     "test_the_script_is_given_the_keyed_figure"),
    ("page: a button with another id than the script is given", "page.py",
     "<button type=\"button\" id=\"set-low\" disabled>",
     "<button type=\"button\" id=\"set-lower\" disabled>",
     "test_every_element_the_script_asks_for_is_on_the_page"),
    ("page: the lead says the gap can be closed by rounding", "page.py",
     "whole number to an exact value, the difference can be at most 1.",
     "whole number to an exact value, the difference can be at most 3.",
     "test_headline_wording_is_pinned"),
    ("page: a link to a file that is not there", "page.py",
     "{_file('results/stage_c.json', 'the leaderboards')}",
     "{_file('results/stage_d.json', 'the leaderboards')}",
     "test_links_and_anchors_resolve"),
    ("page: a working word in the text", "page.py",
     "<li>The boards do not show the six individual tool scores.</li>",
     "<li>The boards do not show the six individual tool scores (Stage C).</li>",
     "test_page_has_no_working_vocabulary"),
    ("page: an unfilled mark is accepted", "page.py",
     "    if \"@@\" in text:",
     "    if False:",
     "test_a_template_with_a_mark_missing_or_left_over_is_refused"),
    ("page: a missing mark is accepted", "page.py",
     "        if template.count(mark) != 1:",
     "        if False:",
     "test_a_template_with_a_mark_missing_or_left_over_is_refused"),
    ("build: the page is not among the outputs", "build.py",
     "\"results/stage_c.json\",\n           \"index.html\")",
     "\"results/stage_c.json\")",
     "test_the_build_names_the_page_among_its_outputs"),
    ("build: what is written is not compared with the named outputs", "build.py",
     "    if tuple(texts) != OUTPUTS:",
     "    if False:",
     "test_the_build_names_the_page_among_its_outputs"),
    ("page: the reader's model is given another row", "page.py",
     "GPT-6.3 Astra is the model in row 2 \"",
     "GPT-6.3 Astra is the model in row 3 \"",
     "test_page_carries_the_disclosure_and_the_limits"),
    ("report: the sentence on the reader's model is dropped", "report.py",
     "to correct them. GPT-6.3 Astra is the model in row 2 of Figure 10.\")",
     "to correct them.\")",
     "test_every_write_up_says_that_the_reader_s_model_is_in_the_table"),
    ("page: the stored files are counted as the files read", "page.py",
     "{files} of its files are '\n      f\"read here, as stored on {c['commit_history']['read_on']} at revision",
     "{files} of its files were '\n      f\"stored here on {c['commit_history']['read_on']}, at revision",
     "test_page_agrees_with_the_report_and_the_readme"),
    ("page: the paper's licence stands without its link", "page.py",
     "which is under <a href=\"{LICENCE}\">CC BY 4.0</a>.",
     "which is under CC BY 4.0.",
     "test_links_and_anchors_resolve"),
    # The page as shortened on 2026-12-26.
    ("page: the lead calls the gap small with nothing to compare it with", "page.py",
     "The gap is small compared with the intervals that Figure 10 prints beside the index: it is smaller \"",
     "The gap is small: beside the intervals that Figure 10 prints with the index it is smaller \"",
     "test_headline_wording_is_pinned"),
    ("page: the paragraph on a level of the index stops before what the checks do not establish", "page.py",
     "The released program gives the index no level of its own, and the checks do \"\n"
     "      f\"not establish that the published boards were made in this way.</p>\")",
     "The released program gives the index no level of its own.</p>\")",
     "test_page_carries_the_disclosure_and_the_limits"),
    ("page: the section that sums up opens without the finding", "page.py",
     "f\"by more than rounding to whole numbers allows. \"",
     "f\"by about as much as rounding to whole numbers allows. \"",
     "test_page_carries_the_disclosure_and_the_limits"),
    ("page: the footer leaves out the revision of the reader's model", "page.py",
     "Reads, added checks and a revision: GPT-6.3 Astra in Codex, \"",
     "Reads and added checks: GPT-6.3 Astra in Codex, \"",
     "test_the_reviser_of_2026_12_25_is_named_as_the_model_of_row_2"),
    ("page: the steps of the check of the dots are written open", "page.py",
     "    w(\"<details>\")\n    w(\"<summary>The check of the dots, step by step</summary>\")",
     "    w(\"<details open>\")\n    w(\"<summary>The check of the dots, step by step</summary>\")",
     "test_what_is_closed_leaves_its_summary_in_view"),
]


def guard_mutations() -> list[tuple[str, str, str, str, str]]:
    """One entry per `_require` call of report_bc.py and of page.py: the call is replaced by `None`."""
    return [(f"{what} guard removed: {key}", name, segment, "None", f"{test} and {slug(key)}")
            for what, name, test in (("report", "report_bc.py", "test_report_guard"),
                                     ("page", "page.py", "test_page_guard"))
            for key, segment in calls(ROOT / "src" / name)]


def section_guard_mutations() -> list[tuple[str, str, str, str, str]]:
    """One entry per `_require` call of the Figure 8 section of the report: the call is replaced by `None`."""
    path = ROOT / "src" / "report.py"
    section = {key for key, _, _, _ in require_clauses(path, "_figure8")}
    return [(f"report section guard removed: {key}", "report.py", segment, "None",
             f"test_figure8_report_stops_on_a_changed_conclusion and {slug(key)}")
            for key, segment in calls(path) if key in section]


def plot_guard_mutations() -> list[tuple[str, str, str, str, str]]:
    """One entry per `if ...: raise PlotError(...)` of figure8.py: its condition is replaced by `False`."""
    return [(f"plot guard removed: {key}", "figure8.py", whole, changed, f"test_figure8_guard and {slug(key)}")
            for key, whole, changed in stops(ROOT / "src" / "figure8.py", "PlotError")]


def clause_mutations() -> list[tuple[str, str, str, str, str]]:
    """One entry per condition of a guard, in the three places named at the top.

    In the Figure 8 section of the report and of the page a condition joined with
    `and` is replaced by `True`. In figure8.py a condition joined with `or` is
    replaced by `False`. A guard with a single condition gives one entry. The
    tests selected for the condition must fail, each because nothing stopped
    (`independent`) or, for a condition of `BACKED`, in the way named there
    (`backed`).
    """
    found = []
    for what, name, function, test in (
            ("report", "report.py", "_figure8", "test_figure8_report_stops_on_a_changed_conclusion"),
            ("page", "page.py", "_plot_section", "test_page_plot_section_stops_on_a_changed_conclusion")):
        found += [(f"{what} condition {number} removed: {key}", name, whole, changed,
                   f"{test} and {slug(key)} and {clause(number)}")
                  for key, number, whole, changed in require_clauses(ROOT / "src" / name, function)]
    found += [(f"plot condition {number} removed: {key}", "figure8.py", whole, changed,
               f"test_figure8_guard and {slug(key)} and {clause(number)}")
              for key, number, whole, changed in stop_clauses(ROOT / "src" / "figure8.py", "PlotError")]
    return found


@functools.cache
def cases_meant() -> dict[str, frozenset[str]]:
    """For each removal of one condition, the tests written for that condition, by the names that
    pytest gives them. They come from the three lists of cases in the test files, where each case
    carries the message of its guard and the number of its condition. They do not come from the
    words by which pytest is asked to select them."""
    import conftest  # noqa: F401  puts `src/` on the path, as it does for the tests
    import test_figure8_guards
    import test_page
    lists = {"plot": ("tests/test_figure8_guards.py", "test_figure8_guard", test_figure8_guards.CASES),
             "report": ("tests/test_page.py", "test_figure8_report_stops_on_a_changed_conclusion",
                        test_page.REPORT_PLOT_CASES),
             "page": ("tests/test_page.py", "test_page_plot_section_stops_on_a_changed_conclusion",
                      test_page.PAGE_PLOT_CASES)}
    meant: dict[str, set[str]] = {}
    for place, (file, test, cases) in lists.items():
        for key, number, name, _ in cases:
            if number:
                meant.setdefault(f"{place} condition {number} removed: {key}", set()).add(
                    f"{file}::{test}[{slug(key)}-{clause(number)}{name}]")
    return {label: frozenset(tests) for label, tests in meant.items()}


def script_mutations() -> list[tuple[str, str, str, str, str]]:
    """One entry per change of the page's script, made in the template."""
    return [(f"page script: {label}", "page_template.html", find, replace, "test_page_script_agrees_with_python")
            for label, find, replace in SCRIPT_CHANGES]


def scheduled(node: bool = True) -> list[tuple[tuple[str, str, str, str, str], bool, tuple]]:
    """Every change of a run with what is asked of it: (entry, whether it takes out one
    condition, the ways in which its cases must fail where `BACKED` names the condition)."""
    by_condition = clause_mutations()
    alone = {label for label, _, _, _, _ in by_condition}
    named = {f"{place} condition {number} removed: {key}": ways for (place, key, number), ways in BACKED.items()}
    if not set(named) <= alone:
        raise ValueError(f"BACKED names conditions that the source does not have: {sorted(set(named) - alone)}")
    if alone != set(cases_meant()):
        raise ValueError("the conditions of the source and the conditions with a case written for them differ: "
                         f"{sorted(alone ^ set(cases_meant()))}")
    entries = MUTATIONS + guard_mutations() + section_guard_mutations() + plot_guard_mutations() + by_condition
    if node:
        entries = entries + script_mutations()
    return [(entry, entry[0] in alone, named.get(entry[0], ())) for entry in entries]


class Run(NamedTuple):
    """One run of pytest: its exit code, the last line it printed, the tests it selected, for
    each test that has a result how it ended and with what, and for each test that met an error
    after its call (where a fixture is put away) the name of that error."""
    code: int
    summary: str
    selected: tuple[str, ...]
    cases: dict[str, tuple[str, str]]
    after: dict[str, str] = {}


def waited_for(message: str) -> str:
    """The kind of error that `pytest.raises` waited for, by its bare name, from pytest's
    “DID NOT RAISE Name” (written “DID NOT RAISE <class 'module.Name'>” by older versions)."""
    for word in message.replace("<class '", " ").replace("'>", " ").split()[3:4]:
        return word.rsplit(".", 1)[-1]
    return ""


def how(result: dict) -> tuple[str, str]:
    """How one test ended, from what `tests/conftest.py` wrote down for it, and with what: the kind
    of error that did not come, the message of the safeguard that stopped where another was
    expected, or the name of an error with the function of `src/` in which it arose."""
    if result["outcome"] == "passed":
        return PASSED, ""
    if result["outcome"] == "skipped":
        return SKIPPED, ""
    if result["when"] != "call":
        return (AFTER if result["when"] == "teardown" else BEFORE), result["raised"]
    if result["raised"] == "Failed" and result["message"].startswith("DID NOT RAISE"):
        return NOTHING, waited_for(result["message"])
    if result["raised"] == "AssertionError" and result["message"].startswith("Regex pattern did not match"):
        # `pytest.raises` saw the expected kind of error with another message. That error is kept
        # inside the one pytest raises; an older pytest gives its message only in the text.
        return OTHER, result["inside_message"] if result["inside"] else stopped_by(result["message"])
    if result["raised"] == "AssertionError":
        return ASSERTION, ""
    return ERROR, " in ".join(filter(None, [result["raised"], result["where"]]))


def stopped_by(message: str) -> str:
    """The message that stopped where another one was expected, from the text of pytest's own error:
    a line `Actual message: '...'` (`Input: '...'` before pytest 8.4)."""
    for line in message.splitlines():
        for mark in ("Actual message:", "Input:"):
            if mark in line:
                return line.split(mark, 1)[1].strip()[1:-1]
    return ""


def unfinished(run: Run) -> list[str]:
    """The selected tests without a result: the run ended before them."""
    return [test for test in run.selected if test not in run.cases]


def strays(run: Run) -> list[str]:
    """What the record holds beyond one result for each selected test: a test selected more than
    once, and a result or an error after the call of a test that was not selected."""
    twice = sorted({test for test in run.selected if run.selected.count(test) > 1})
    return twice + sorted(test for test in {*run.cases, *run.after} if test not in run.selected)


def caught(run: Run, before: dict[str, str] | None = None) -> bool:
    """Every selected test has a result and no other test has one, one of the selected tests
    failed in its call, and none of them met an error before its call or after it. A skipped test
    among them does not change that. `before` says how each test ended on the unchanged copy;
    where it is given, the failure has to be one of a test that passed there."""
    if run.code != 1 or not run.selected or unfinished(run) or strays(run) or run.after:
        return False
    kinds = {test: run.cases[test][0] for test in run.selected}
    return not {BEFORE, AFTER} & set(kinds.values()) and any(
        kind in FAILURES and (before is None or before.get(test) == PASSED) for test, kind in kinds.items())


def _all_passed(run: Run, before: dict[str, str] | None) -> bool:
    return before is None or all(before.get(test) == PASSED for test in run.selected)


def independent(run: Run, error: str, before: dict[str, str] | None = None) -> bool:
    """Every selected test has a result, passed on the unchanged copy and failed, each because
    nothing stopped: pytest reports that the kind of error named here did not come."""
    return (caught(run, before) and _all_passed(run, before)
            and all(run.cases[test] == (NOTHING, error) for test in run.selected))


def backed(run: Run, ways: tuple[tuple[str, str], ...], before: dict[str, str] | None = None) -> bool:
    """Every selected test has a result, passed on the unchanged copy and failed, each in one of
    the ways named and in no other: the same kind of end, with the same message or the same error
    in the same function, letter for letter."""
    return (caught(run, before) and _all_passed(run, before)
            and all(run.cases[test] in ways for test in run.selected))


def told(run: Run) -> list[str]:
    """One line for each selected test that did not pass or that met an error after its call, with
    how it ended; one for each test that was selected more than once; and one for each test that
    was not selected and has a result or met an error after its call."""
    def ended(test: str) -> tuple[str, str]:
        kind, what = run.cases.get(test, ("no result", ""))
        after = f"; then {AFTER}: {run.after[test]}" if test in run.after else ""
        return kind, f"{kind}{': ' + what if what else ''}{after}"

    lines = []
    for test in dict.fromkeys(run.selected):
        kind, said = ended(test)
        if kind != PASSED or test in run.after:
            lines.append(f"                 {said}  <-  {test}")
    for test in strays(run):
        said = "selected more than once" if test in run.selected else f"not selected, {ended(test)[1]}"
        lines.append(f"                 {said}  <-  {test}")
    return lines


def _run(copy: Path, tests: str | None, options: tuple[str, ...] = (), root: Path = ROOT) -> Run:
    """Run the tests against a copy of `src/`. `options` are further options for pytest, and `root`
    is the folder whose `tests/` are run; the check itself passes neither. The tests of this
    function use the first to end a run early and the second to run a few tests written for it."""
    # A wide terminal, so that pytest does not shorten its last line. Options from outside
    # (`PYTEST_ADDOPTS`, such as `-x`) are not passed on: the run is the one written here.
    env = {name: value for name, value in os.environ.items() if name != "PYTEST_ADDOPTS"}
    command = [sys.executable, "-I", "-B", "-m", "pytest", "tests", "-q",
               "-p", "no:cacheprovider", *options]
    if tests:
        command += ["-k", tests]
    with tempfile.TemporaryDirectory() as folder:
        record = Path(folder) / "record.json"
        env.update(ARENA_AUDIT_SRC=str(copy), ARENA_AUDIT_RECORD=str(record), COLUMNS="1000")
        # A byte that this process cannot decode (the two can differ in their text encoding) must not end the run.
        run = subprocess.run(command, cwd=root, env=env, capture_output=True, text=True, errors="replace")
        seen = json.loads(record.read_text(encoding="utf-8")) if record.is_file() else {"selected": [], "results": {}}
    lines = run.stdout.strip().splitlines()
    return Run(run.returncode, lines[-1] if lines else "", tuple(seen["selected"]),
               {test: how(result) for test, result in seen["results"].items()},
               {test: result["after"] for test, result in seen["results"].items() if result["after"]})


def _project(tmp: str, number: int) -> Path:
    """A stand-in project folder: `source.ROOT` of the copy of src points here."""
    project = Path(tmp) / f"project{number}"
    for name in NEEDED:
        (project / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, project / name)
    return project


def _one(project: Path, entry: tuple[str, str, str, str, str], alone: bool, ways: tuple = (),
         run=None, before: dict[str, str] | None = None) -> tuple[bool, str]:
    """Make one change in a fresh copy of `src/`, run the tests named for it and say whether it counts.

    `alone`: the entry takes out one condition. It counts only if the tests selected are the cases
    written for that condition and every one of them failed because nothing stopped, or, where
    `ways` are named, in one of those ways. `before` says how each test ended on the unchanged
    copy. `run` stands in for `_run` in the tests of this function.
    """
    run = run or _run
    label, name, find, replace, tests = entry
    copy = project / "src"
    if copy.exists():
        shutil.rmtree(copy)
    shutil.copytree(ROOT / "src", copy)
    path = copy / name
    text = path.read_text(encoding="utf-8")
    if text.count(find) != 1:
        return False, f"NOT APPLIED  {label}: the text was found {text.count(find)} times"
    path.write_bytes(text.replace(find, replace).encode("utf-8"))
    result = run(copy, tests)
    ok = caught(result, before)
    verdict = "caught     " if ok else "NOT CAUGHT "
    if unfinished(result) or not result.selected:
        ok, verdict = False, "INCOMPLETE "
    elif strays(result):
        ok, verdict = False, "NOT AS SELECTED"
    elif alone and set(result.selected) != cases_meant()[label]:
        ok, verdict = False, "NOT THE CASES MEANT"
    elif ok and ways and not backed(result, ways, before):
        ok, verdict = False, "NOT AS NAMED"
    elif ok and alone and not ways and not independent(result, WAITED_FOR[label.split()[0]], before):
        ok, verdict = False, "NOT ALONE  "
    return ok, "\n".join([f"{verdict}  {label}  [{result.summary.strip('= ')}]", *told(result)])


def check(plan: list, projects: list[Path], run=None, before: dict[str, str] | None = None) -> list[tuple[bool, str]]:
    """Every change of the plan in turn, shared out over the stand-in project folders."""
    def work(number: int) -> list[tuple[int, bool, str]]:
        return [(i, *_one(projects[number], *plan[i], run=run, before=before))
                for i in range(number, len(plan), len(projects))]

    with ThreadPoolExecutor(len(projects)) as pool:
        results = sorted(item for part in pool.map(work, range(len(projects))) for item in part)
    return [(ok, line) for _, ok, line in results]


def main() -> int:
    missing = [name for name in NEEDED if not (ROOT / name).is_file()]
    if missing:
        print("the planted-fault check needs these files, which are not here:")
        for name in missing:
            print(f"  {name}")
        print("README, 'Run it', says where the PDF and the released package come from")
        return 1
    node = bool(shutil.which("node"))
    if not node:
        print(f"Node is not installed: {len(SCRIPT_CHANGES)} changes of the page's script are left out")
    try:
        plan = scheduled(node)
    except ValueError as error:
        print(error)
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        projects = [_project(tmp, number) for number in range(WORKERS)]

        # First the unchanged copy: every test must pass there or be skipped, or a later
        # failure would say nothing about the change.
        shutil.copytree(ROOT / "src", projects[0] / "src")
        first = _run(projects[0] / "src", None)
        print(f"unchanged copy: {first.summary}")
        before = {test: kind for test, (kind, _) in first.cases.items()}
        if (first.code != 0 or unfinished(first) or strays(first) or first.after or not first.selected
                or not set(before.values()) <= {PASSED, SKIPPED}):
            print("the unchanged copy does not pass; nothing below can be trusted")
            return 1
        results = check(plan, projects, before=before)
    for _, line in results:
        print(line)
    count = sum(1 for ok, _ in results if ok)
    alone = [entry for entry, one, _ in plan if one]
    named = [entry for entry, _, ways in plan if ways]
    times = Counter((name, find, replace) for (_, name, find, replace, _), _, _ in plan)
    print(f"{len(alone)} of the entries take out one condition; each of those counts only if the tests selected "
          f"are the cases written for it and each failed because nothing stopped, or for the {len(named)} "
          f"conditions that BACKED names, in the way named there")
    print(f"{count} of {len(plan)} entries were caught; the entries make {len(times)} different changes to the "
          f"code, {sum(1 for n in times.values() if n > 1)} of them by more than one entry")
    return 0 if count == len(plan) else 1


if __name__ == "__main__":
    raise SystemExit(main())
