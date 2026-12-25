"""Checks that the guard tests fail when their guard is taken out.

    py -3.13 -I -B tests/mutation_check.py

A copy of `src/` is made in a temporary folder, beside copies of every file
the code pins: the PDF, the frozen pre-registration, the stored boards with
their manifest, the pinned files of the released code and what the second
command wrote. The whole test suite must pass on the unchanged copy. Then, for
each entry below, one guard is removed or one constant is changed in a fresh
copy and the named tests are run against it. The entry counts as caught when
a named test runs and fails; an error while a test is set up does not count.
Nothing in the project folder is changed.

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
one. Such a removal counts only when every test case written for that
condition fails because nothing stopped (pytest's “DID NOT RAISE”). When a
later guard stops instead, or the code runs into an error, the case does not
show that this one condition is needed; the line then says which of the two
it was, and the entry counts as not caught.

For two conditions of `src/figure8.py` that cannot be shown: a count of dots
or of bars other than 20 in Figure 8 leaves the rows of the dots and the rows
of the bars unequal in number, and the next guard stops whatever the input.
`BACKED` names these two conditions with that guard. For them the removal
counts when every case fails by that guard, and by nothing else.

For a guard taken out whole the line says in the same words how its cases
failed, and any failure counts.
The guards of `src/report_bc.py` and the other guards
of `src/page.py` are taken out whole only. Of the fifteen guards of
`src/report.py` outside that section, two are taken out by entries typed
below; the other thirteen have no test that makes them stop, and no entry.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from guards import calls, clause, require_clauses, slug, stop_clauses, stops  # noqa: E402
from page_changes import SCRIPT_CHANGES  # noqa: E402

WORKERS = 4
# Conditions of the guards of `src/figure8.py` that a later guard backs: (message of the guard, number of
# the condition) -> the messages of the guards that stop the same input once the condition is taken out.
BACKED = {
    # With 20 bars, a number of dots other than 20 gives a list of their rows that is not as long as
    # the list of the rows of the bars, and with 20 dots a number of bars other than 20 does.
    ("expected 20 dots, bars and labels", 1): ("dot and bar rows do not align",),
    ("expected 20 dots, bars and labels", 2): ("dot and bar rows do not align",),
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
    ("a fit on the allowance is refused for rounding to nearest too", "figure8.py",
     "    if open_end and t == HALF + PLOT_ALLOWANCE:", "    if t == HALF + PLOT_ALLOWANCE:",
     "test_on_the_allowance_a_fit_counts_only_where_both_ends_can_be_reached"),
    ("the printed index left out of the count of rows", "figure8.py",
     "        low = max(mean + middle - HALF, dot - PLOT_ALLOWANCE, label - HALF)\n"
     "        high = min(mean + middle + HALF, dot + PLOT_ALLOWANCE, label + HALF)",
     "        low = max(mean + middle - HALF, dot - PLOT_ALLOWANCE)\n"
     "        high = min(mean + middle + HALF, dot + PLOT_ALLOWANCE)",
     "test_the_count_of_rows_uses_the_printed_index"),
    ("the axis line of a panel counted as a bar", "figure8.py",
     "if left < F(x) < right), reverse=True)", "if left <= F(x) < right), reverse=True)",
     "test_the_unchanged_drawing_passes"),
    ("the lower end of a bar taken for its middle", "figure8.py",
     "middles = sorted((index((F(a) + F(b)) / 2) for x, a, b in lines", "middles = sorted((index(F(a)) for x, a, b in lines",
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
    ("report prints the excluded low end of an addition as it stands", "report.py",
     "{low(way['shift'][0], 4)}", "{_up(way['shift'][0], 4)}",
     "test_a_number_that_must_not_be_reached_is_printed_past_it"),
    ("report prints the excluded high end of an addition as it stands", "report.py",
     "{high(way['shift'][1], 4)}", "{_down(way['shift'][1], 4)}",
     "test_a_number_that_must_not_be_reached_is_printed_past_it"),
    ("report prints the excluded low end of a multiplier as it stands", "report.py",
     "{low(way['ratio'][0], 6)}", "{_up(way['ratio'][0], 6)}",
     "test_a_number_that_must_not_be_reached_is_printed_past_it"),
    ("report prints the excluded high end of a multiplier as it stands", "report.py",
     "{high(way['ratio'][1], 6)}", "{_down(way['ratio'][1], 6)}",
     "test_a_number_that_must_not_be_reached_is_printed_past_it"),
    ("page prints a tolerance below zero", "page.py",
     '(max(fit["excess_over_rounding"], 0), 6)', '(fit["excess_over_rounding"], 6)',
     "test_a_number_that_must_not_be_reached_is_printed_past_it"),
    ("report prints a threshold that has to be exceeded as it stands", "report.py",
     '(_above if fit["tolerance_must_exceed_it"] else _up)', "_up",
     "test_a_number_that_must_not_be_reached_is_printed_past_it"),
    ("report prints an excluded end of a range as it stands", "report.py",
     'low, high = (_above if excluded == "low" else _up), (_below if excluded == "high" else _down)',
     "low, high = _up, _down",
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
    ("report rounds the low end of an addition outward", "report.py",
     "{low(way['shift'][0], 4)}", "{_d(way['shift'][0], 4)}", "test_figure8_printed_ranges_lie_inside_the_exact_ones"),
    ("report rounds the high end of an addition outward", "report.py",
     "{high(way['shift'][1], 4)}", "{_d(way['shift'][1], 4)}", "test_figure8_printed_ranges_lie_inside_the_exact_ones"),
    ("report rounds the high end of a multiplier outward", "report.py",
     "{high(way['ratio'][1], 6)}", "{_d(way['ratio'][1], 6)}", "test_figure8_printed_ranges_lie_inside_the_exact_ones"),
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
    ("page rounds the low end of the addition outward", "page.py",
     "{_up(p['shift'][0], 4)}", "{_d(p['shift'][0], 4)}", "test_figure8_printed_ranges_lie_inside_the_exact_ones"),
    ("page rounds the high end of the addition outward", "page.py",
     "{_down(p['shift'][1], 4)}", "{_d(p['shift'][1], 4)}", "test_figure8_printed_ranges_lie_inside_the_exact_ones"),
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
     "{_up(a4['low'], 5)}",
     "{_d(a4['low'], 5)}",
     "test_range_ends_are_rounded_so_that_the_sentence_holds"),
    ("page: the least weight of Execute is rounded to the nearest", "page.py",
     "{_down(execute[0], 3)}",
     "{_d(execute[0], 3)}",
     "test_range_ends_are_rounded_so_that_the_sentence_holds"),
    ("report: the upper end of the ratios that fit is rounded to the nearest", "report.py",
     "{_down(a4['high'], 5)}",
     "{_d(a4['high'], 5)}",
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
    replaced by `False`; a guard with a single condition is left to
    `plot_guard_mutations`. The test cases written for the condition must fail,
    each because nothing stopped (`independent`) or, for a condition of
    `BACKED`, because the guard named there stopped (`backed`).
    """
    found = []
    for what, name, function, test in (
            ("report", "report.py", "_figure8", "test_figure8_report_stops_on_a_changed_conclusion"),
            ("page", "page.py", "_plot_section", "test_page_plot_section_stops_on_a_changed_conclusion")):
        found += [(f"{what} condition {number} removed: {key}", name, whole, changed,
                   f"{test} and {slug(key)} and {clause(number)}")
                  for key, number, whole, changed in require_clauses(ROOT / "src" / name, function)]
    joined = stop_clauses(ROOT / "src" / "figure8.py", "PlotError")
    several = {key for key, number, _, _ in joined if number > 1}
    found += [(f"plot condition {number} removed: {key}", "figure8.py", whole, changed,
               f"test_figure8_guard and {slug(key)} and {clause(number)}")
              for key, number, whole, changed in joined if key in several]
    return found


def script_mutations() -> list[tuple[str, str, str, str, str]]:
    """One entry per change of the page's script, made in the template."""
    return [(f"page script: {label}", "page_template.html", find, replace, "test_page_script_agrees_with_python")
            for label, find, replace in SCRIPT_CHANGES]


def kinds(output: str) -> list[str]:
    """How each failed test failed, read from the lines of pytest's short summary."""
    found = []
    for line in output.splitlines():
        if line.startswith("FAILED "):
            found.append("nothing stopped" if "DID NOT RAISE" in line
                         else "another safeguard stopped" if "Regex pattern did not match" in line
                         else "an error")
    return found


def independent(code: int, summary: str, how: list[str]) -> bool:
    """Every selected test ran and failed, and each of them because nothing stopped."""
    return (code == 1 and "failed" in summary and "error" not in summary and "passed" not in summary
            and bool(how) and set(how) == {"nothing stopped"})


def stopped_by(output: str) -> list[str]:
    """The messages that stopped where another one was expected.

    pytest prints each on a line of its own, as `Actual message: '...'` (as `Input: '...'` before version 8.4).
    """
    found = []
    for line in output.splitlines():
        for mark in ("Actual message:", "Input:"):
            if line.startswith("E ") and mark in line:
                found.append(line.split(mark, 1)[1].strip().strip("'\""))
                break
    return found


def backed(code: int, summary: str, how: list[str], messages: list[str], guards: tuple[str, ...]) -> bool:
    """Every selected test ran and failed, each because one of these later guards stopped, and nothing else."""
    return (code == 1 and "failed" in summary and "error" not in summary and "passed" not in summary
            and bool(how) and set(how) == {"another safeguard stopped"} and len(messages) == len(how)
            and all(any(guard in message for guard in guards) for message in messages))


def _run(copy: Path, tests: str | None) -> tuple[int, str, list[str], list[str]]:
    # A wide terminal, so that pytest does not shorten the lines of its summary.
    env = dict(os.environ, ARENA_AUDIT_SRC=str(copy), COLUMNS="1000")
    command = [sys.executable, "-I", "-B", "-m", "pytest", "tests", "-q",
               "-p", "no:cacheprovider"]
    if tests:
        command += ["-k", tests]
    # Only the last line is read, and it is ASCII. A byte that this process cannot decode
    # (the two can differ in their text encoding) must not end the run.
    run = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True, errors="replace")
    lines = run.stdout.strip().splitlines()
    return run.returncode, lines[-1] if lines else "", kinds(run.stdout), stopped_by(run.stdout)


def _project(tmp: str, number: int) -> Path:
    """A stand-in project folder: `source.ROOT` of the copy of src points here."""
    project = Path(tmp) / f"project{number}"
    for name in NEEDED:
        (project / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, project / name)
    return project


def _one(project: Path, entry: tuple[str, str, str, str, str], alone: bool,
         guards: tuple[str, ...] = ()) -> tuple[bool, str]:
    """`alone`: the entry takes out one condition, and counts only if its cases fail because nothing
    stopped, or, where `guards` are named, because one of these later guards stopped."""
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
    code, summary, how, messages = _run(copy, tests)
    # A caught change is a test that ran and failed. An error while setting a
    # test up does not count.
    caught = code == 1 and "failed" in summary and "error" not in summary
    told = ""
    if alone or "guard removed" in label:
        told = "  {" + ", ".join(f"{how.count(kind)} {kind}" for kind in sorted(set(how))) + "}"
    if guards:
        told += f"  backed by: {'; '.join(sorted(set(messages)))}"
        if caught and not backed(code, summary, how, messages, guards):
            return False, f"NOT AS NAMED {label}  [{summary.strip('= ')}]{told}"
    elif alone and caught and not independent(code, summary, how):
        return False, f"NOT ALONE    {label}  [{summary.strip('= ')}]{told}"
    return caught, f"{'caught     ' if caught else 'NOT CAUGHT '}  {label}  [{summary.strip('= ')}]{told}"


def main() -> int:
    missing = [name for name in NEEDED if not (ROOT / name).is_file()]
    if missing:
        print("the planted-fault check needs these files, which are not here:")
        for name in missing:
            print(f"  {name}")
        print("README, 'Run it', says where the PDF and the released package come from")
        return 1
    by_condition = clause_mutations()
    entries = MUTATIONS + guard_mutations() + section_guard_mutations() + plot_guard_mutations() + by_condition
    alone = {label for label, _, _, _, _ in by_condition}
    later = {f"plot condition {number} removed: {key}": guards for (key, number), guards in BACKED.items()}
    if not set(later) <= alone:
        print(f"BACKED names conditions that the source does not have: {sorted(set(later) - alone)}")
        return 1
    if shutil.which("node"):
        entries += script_mutations()
    else:
        print(f"Node is not installed: {len(SCRIPT_CHANGES)} changes of the page's script are left out")
    with tempfile.TemporaryDirectory() as tmp:
        projects = [_project(tmp, number) for number in range(WORKERS)]

        # First the unchanged copy: every test must pass there, or a later
        # failure would say nothing about the change.
        shutil.copytree(ROOT / "src", projects[0] / "src")
        code, summary, _, _ = _run(projects[0] / "src", None)
        print(f"unchanged copy: {summary}")
        if code != 0 or "failed" in summary or "error" in summary:
            print("the unchanged copy does not pass; nothing below can be trusted")
            return 1

        def work(number: int) -> list[tuple[int, bool, str]]:
            return [(i, *_one(projects[number], entries[i], entries[i][0] in alone, later.get(entries[i][0], ())))
                    for i in range(number, len(entries), WORKERS)]

        with ThreadPoolExecutor(WORKERS) as pool:
            results = sorted(item for part in pool.map(work, range(WORKERS)) for item in part)
    for _, _, line in results:
        print(line)
    caught = sum(1 for _, ok, _ in results if ok)
    print(f"{caught} of {len(entries)} changes were caught")
    print(f"{len(alone)} of them take out one condition; each of those counts only if every case written "
          f"for it failed because nothing stopped, or for the {len(later)} conditions that a later guard "
          f"backs, because that guard stopped")
    return 0 if caught == len(entries) else 1


if __name__ == "__main__":
    raise SystemExit(main())
