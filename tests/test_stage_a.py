"""Tests of Stage A. Run from the project root:

    py -3.13 -I -B -m pytest tests -q -p no:cacheprovider
"""
from __future__ import annotations

import copy
from fractions import Fraction as F

import pytest

import build
import exact_lp
import keyed
import report
import source
import stage_a
import statements

from conftest import ROOT, SRC


# --------------------------------------------------------------------------
# Sources and generated files
# --------------------------------------------------------------------------

def test_pdf_is_the_pinned_file():
    source.check_pdf()


def test_a_changed_pdf_is_refused(tmp_path):
    changed = tmp_path / "changed.pdf"
    content = bytearray(source.PDF.read_bytes())
    content[-1] ^= 1
    changed.write_bytes(bytes(content))
    with pytest.raises(source.SourceError, match="SHA-256"):
        source.check_pdf(changed)


def test_a_pdf_of_another_size_is_refused(tmp_path):
    short = tmp_path / "short.pdf"
    short.write_bytes(source.PDF.read_bytes()[:-1])
    with pytest.raises(source.SourceError, match="bytes, pinned"):
        source.check_pdf(short)


def test_preregistration_is_frozen():
    source.check_prereg()
    assert source.PREREG.read_bytes() == source.PREREG_FROZEN.read_bytes()


def test_outputs_on_disk_are_what_the_build_writes():
    if SRC != ROOT / "src":
        pytest.skip("a changed copy of src is under test")
    for name, content in build.render().items():
        assert (ROOT / name).read_bytes() == content, name


def test_text_files_are_utf8_with_lf():
    folders = [ROOT, ROOT / "src", ROOT / "tests", ROOT / "results", ROOT / "ledger",
               ROOT / "paper", ROOT / "planning", ROOT / "external"]
    seen = 0
    for folder in folders:
        for path in folder.iterdir():
            if path.suffix in {".md", ".py", ".tsv", ".json", ".txt", ".html", ".js"}:
                content = path.read_bytes()
                content.decode("utf-8")
                assert b"\r" not in content, path
                seen += 1
    assert seen >= 15


def test_the_two_routes_do_not_share_code():
    one = (SRC / "route1.py").read_text(encoding="utf-8")
    two = (SRC / "route2.py").read_text(encoding="utf-8")
    assert "import route2" not in one and "import route1" not in two
    assert "pypdf" not in one and "pymupdf" not in two


# --------------------------------------------------------------------------
# Keying gates
# --------------------------------------------------------------------------

def test_the_two_routes_agree(readings):
    assert readings[0] == readings[1]


def test_keyed_shape(data):
    assert set(data) == set(keyed.FIGURES)
    for fig in keyed.FIGURES:
        assert len(data[fig]) == 20
    assert len(data["figure10"][0]["cells"]) == 10
    assert len(data["figure12"][0]["cells"]) == 4
    assert data["figure10"][0]["model"] == "Claude Fable 5.2 (Max)"
    # The outside reader's model is in the same table; the write-ups say so.
    assert data["figure10"][1]["model"] == "GPT-6.3 Astra (Max)"
    assert data["figure10"][0]["cells"]["Read efficiency"] == (1723, 9)
    assert data["figure10"][19]["cells"]["Read efficiency"] == (883, 35)
    assert data["figure12"][0]["cells"]["Deceptive completion"] == (1824, 16)


def test_gate_k1_one_changed_cell(fresh):
    a, b = fresh
    b["figure10"]["rows"][4]["cells"]["Execute"] = ("1085", "13")
    with pytest.raises(keyed.GateError, match="K1: the two routes disagree"):
        keyed.check(a, b)


def test_gate_k1_one_changed_model_name(fresh):
    a, b = fresh
    b["figure12"]["rows"][10]["model"] = "Ergo 2"
    with pytest.raises(keyed.GateError, match="K1"):
        keyed.check(a, b)


def test_gate_k2_missing_last_row(fresh):
    a, b = fresh
    del a["figure10"]["rows"][19], b["figure10"]["rows"][19]
    with pytest.raises(keyed.GateError, match="K2: figure10: 19 rows"):
        keyed.check(a, b)


def test_gate_k2_missing_middle_row(fresh):
    a, b = fresh
    for reading in (a, b):
        del reading["figure12"]["rows"][7]
        reading["figure12"]["rows"].append(copy.deepcopy(reading["figure12"]["rows"][-1]))
    with pytest.raises(keyed.GateError, match="K2: figure12: row 8 carries rank '9'"):
        keyed.check(a, b)


def test_gate_k2_repeated_model(fresh):
    a, b = fresh
    for reading in (a, b):
        reading["figure9"]["rows"][3]["model"] = reading["figure9"]["rows"][2]["model"]
    with pytest.raises(keyed.GateError, match="K2: figure9: a model name is repeated"):
        keyed.check(a, b)


def test_gate_k2_missing_column(fresh):
    a, b = fresh
    for reading in (a, b):
        reading["figure10"]["columns"].remove("Execute")
        for row in reading["figure10"]["rows"]:
            del row["cells"]["Execute"]
    with pytest.raises(keyed.GateError, match="K2: figure10: columns"):
        keyed.check(a, b)


def test_gate_k2_one_row_lacks_a_cell(fresh):
    a, b = fresh
    for reading in (a, b):
        del reading["figure10"]["rows"][5]["cells"]["Execute"]
    with pytest.raises(keyed.GateError, match="K2: figure10 row 6: cells"):
        keyed.check(a, b)


def test_gate_k3_figure8_differs_from_figure10(fresh):
    a, b = fresh
    for reading in (a, b):
        reading["figure8"]["rows"][2]["cells"]["Index"] = ("1378", "26")
    with pytest.raises(keyed.GateError, match="K3: row 3: figure10"):
        keyed.check(a, b)


def test_gate_k3_figure11_differs_from_figure12(fresh):
    a, b = fresh
    for reading in (a, b):
        reading["figure11"]["rows"][0]["cells"]["Index"] = ("1429", "18")
    with pytest.raises(keyed.GateError, match="K3: row 1: figure12"):
        keyed.check(a, b)


def test_gate_k4_decimal_score(fresh):
    a, b = fresh
    for reading in (a, b):
        reading["figure10"]["rows"][0]["cells"]["Steerability"] = ("1293.4", "12")
    with pytest.raises(keyed.GateError, match="K4: figure10 row 1 'Steerability': '1293.4'"):
        keyed.check(a, b)


def test_gate_k5_changed_weight(fresh):
    a, b = fresh
    for reading in (a, b):
        reading["weights"][2] = ("Execute", "0.160")
    with pytest.raises(keyed.GateError, match="K5: Table 4 reads"):
        keyed.check(a, b)


def test_gate_k5_weights_in_another_order(fresh):
    a, b = fresh
    for reading in (a, b):
        reading["weights"][0], reading["weights"][5] = reading["weights"][5], reading["weights"][0]
    with pytest.raises(keyed.GateError, match="K5: Table 4 reads"):
        keyed.check(a, b)


def test_typed_weights_equal_the_pdf(readings):
    """The weights typed in `keyed.TABLE4` are what both routes read on p. 27."""
    assert list(readings[0]["weights"]) == list(keyed.TABLE4)
    assert list(readings[1]["weights"]) == list(keyed.TABLE4)


def test_table4_names_map_onto_figure10():
    assert set(keyed.TABLE4_TO_FIGURE10) == {name for name, _ in keyed.TABLE4}
    assert sorted(keyed.TABLE4_TO_FIGURE10.values()) == sorted(keyed.TOOL_SIGNALS)
    assert sum(keyed.capability_weights().values()) == F(7, 2)
    assert sum(keyed.ALIGNMENT_WEIGHTS.values()) == 1


# --------------------------------------------------------------------------
# The results that the report states
# --------------------------------------------------------------------------

def test_no_row_fits_the_stated_average(results):
    a1 = results["a1"]
    assert a1["fits"] == []
    assert a1["min"] == 2 and a1["max"] == F(63, 20)
    assert all(r["g"] > 0 for r in results["gaps"])
    assert F(252, 100) < a1["mean"] < F(253, 100)


def test_first_row_by_hand(data):
    cells = data["figure10"][0]["cells"]
    main = 1322 + 1810 + 1293
    tools = (F("0.170") * 1219 + F("0.060") * 1288 + F("0.100") * 1238
             + F("0.035") * 1195 + F("0.075") * 1169 + F("0.060") * 1723)
    by_hand = (main + tools) / F("3.5")
    assert stage_a.weighted_mean(cells, keyed.capability_weights()) == by_hand
    assert 1450 - by_hand == F(881, 350)


def test_no_rounding_convention_fits(results):
    a2 = results["a2"]
    assert len(a2["pairs"]) == 9
    assert all(pair["fits"] == [] for pair in a2["pairs"])
    assert a2["below_two"] == []


def test_convention_intervals_on_made_up_gaps():
    g = [{"row": i, "g": F(v)} for i, v in enumerate(
        ["-2", "-1.5", "-1", "-0.5", "0", "0.5", "1", "1.5", "2"], 1)]
    fits = {(p["signals"], p["index"]): p["fits"] for p in stage_a.a2_conventions(g)["pairs"]}
    assert fits[("nearest", "nearest")] == [3, 4, 5, 6, 7]
    assert fits[("down", "nearest")] == [4, 5, 6, 7]
    assert fits[("up", "nearest")] == [3, 4, 5, 6]
    assert fits[("down", "down")] == [4, 5, 6]
    assert fits[("down", "up")] == [5, 6, 7, 8]
    assert fits[("up", "down")] == [2, 3, 4, 5]


def test_constant_interval(results):
    a3 = results["a3"]
    assert (a3["low"], a3["high"]) == (F(43, 20), F(3))
    assert (a3["low_set_by"], a3["high_set_by"]) == (12, 9)


def test_constant_zero_fails_every_row(results):
    g = results["gaps"]
    assert stage_a.rows_fitting_constant(g, 0) == []
    assert stage_a.rows_fitting_constant(g, F(5, 2)) == list(range(1, 21))
    assert stage_a.rows_fitting_constant(g, F(43, 20)) == list(range(1, 21))
    assert stage_a.rows_fitting_constant(g, 3) == list(range(1, 21))
    assert len(stage_a.rows_fitting_constant(g, F(214, 100))) == 19
    assert len(stage_a.rows_fitting_constant(g, F(301, 100))) == 19


def test_ratio_interval(results):
    a4 = results["a4"]
    assert not a4["empty"]
    assert F(100174, 100000) < a4["low"] < F(100175, 100000)
    assert F(100230, 100000) < a4["high"] < F(100231, 100000)


def test_table4_order_applied_to_figure10_order_changes_the_gaps(data, results):
    """Read efficiency is first in Table 4 and last in Figure 10. Weights taken
    by position instead of by name give other gaps, in every row."""
    by_position = {name: F(1) for name in keyed.MAIN_SIGNALS}
    for column, (_, value) in zip(keyed.TOOL_SIGNALS, keyed.TABLE4):
        by_position[column] = F(value)
    assert by_position != keyed.capability_weights()
    wrong = stage_a.gaps(data["figure10"], keyed.INDEX_10, by_position)
    right = results["gaps"]
    assert all(w["g"] != r["g"] for w, r in zip(wrong, right))
    spread_right = max(r["g"] for r in right) - min(r["g"] for r in right)
    spread_wrong = max(w["g"] for w in wrong) - min(w["g"] for w in wrong)
    assert spread_right == F(23, 20)
    assert spread_wrong == F(947, 175)          # 5.41: more than 2, so
    assert stage_a.a3_constant(wrong)["empty"]  # no single constant fits then


def test_rounded_tool_weights_cannot_close_the_gap(results):
    small, large = results["a5"]
    assert small["delta"] == F(1, 2000) and large["delta"] == F(1, 200)
    assert small["no_solution"] and large["no_solution"]
    assert len(small["rows_that_cannot_fit"]) == 20
    assert small["largest_reach"] < F(12, 100)


def test_rounded_tool_weights_reach_by_hand(data, results):
    row = data["figure10"][8]["cells"]          # Gemini 4 Hydrogen (xHigh)
    scores = sorted(row[name][0] for name in keyed.TOOL_SIGNALS)
    assert scores == [868, 1097, 1116, 1123, 1154, 1206]
    reach = F(1, 2000) * (1123 + 1154 + 1206 - 868 - 1097 - 1116) / F(7, 2)
    assert results["a5"][0]["per_row"][8]["reach"] == reach


def test_free_tool_weights(results):
    a6 = results["a6"]
    assert a6["feasible"]
    low, high = a6["ranges"]["Execute"]
    assert F(137, 1000) < low < F(138, 1000) and F(186, 1000) < high < F(187, 1000)
    assert a6["ranges"]["Web retrieval"][0] == 0
    assert a6["ranges"]["Web retrieval"][1] < F(13, 1000)
    low, high = a6["ranges"]["Read efficiency"]
    assert low <= F(60, 1000) <= high


def test_free_tool_weights_agree_with_another_solver(data, results):
    scipy_optimize = pytest.importorskip("scipy.optimize")
    names = list(keyed.TOOL_SIGNALS)
    a_ub, b_ub = [], []
    for row in data["figure10"]:
        cells = row["cells"]
        base = sum(cells[name][0] for name in keyed.MAIN_SIGNALS)
        coeffs = [float(cells[name][0]) for name in names]
        p = cells[keyed.INDEX_10][0]
        a_ub.append(coeffs)
        b_ub.append(3.5 * (p + 1) - base)
        a_ub.append([-v for v in coeffs])
        b_ub.append(-(3.5 * (p - 1) - base))
    for k, name in enumerate(names):
        for sign, end in ((1, 0), (-1, 1)):
            c = [0.0] * 6
            c[k] = sign
            solved = scipy_optimize.linprog(c, A_ub=a_ub, b_ub=b_ub, A_eq=[[1.0] * 6],
                                            b_eq=[0.5], bounds=[(0, None)] * 6, method="highs")
            assert solved.status == 0
            assert abs(sign * solved.fun - float(results["a6"]["ranges"][name][end])) < 1e-7


def test_alignment_index_fits(results):
    a7 = results["a7"]
    assert a7["fits"] == list(range(1, 21))
    assert (a7["min"], a7["max"]) == (F(-3, 4), F(3, 4))
    assert all((r["g"] * 4).denominator == 1 for r in a7["rows"])


def test_swapped_alignment_weights_break_the_control(data):
    # With the weights as typed every row fits. This reads the figures only, so it also runs
    # when the weights are wrong and the build stops before it has results.
    assert stage_a.a7_alignment(data["figure12"])["fits"] == list(range(1, 21))
    swapped = {"Unauthorized action": F(1, 4), "False attribution to user": F(1, 4),
               "Deceptive completion": F(1, 2)}
    assert stage_a.a7_alignment(data["figure12"], swapped)["fits"] == []
    swapped = {"Unauthorized action": F(1, 4), "False attribution to user": F(1, 2),
               "Deceptive completion": F(1, 4)}
    assert len(stage_a.a7_alignment(data["figure12"], swapped)["fits"]) < 10


def test_printed_interval_of_the_index(results):
    a8 = results["a8"]
    assert a8["inside"] == list(range(1, 21))
    assert 1.05 < a8["ratio_min"] < 1.06 and 1.13 < a8["ratio_max"] < 1.15


def test_all_weights_free(results):
    a9 = results["a9"]
    assert a9["feasible"]
    for name in keyed.MAIN_SIGNALS:
        low, high = a9["ranges"][name]
        assert F(1, 4) < low <= F(2, 7) <= high < F(31, 100)


def test_constant_and_ratio_together(results):
    a10 = results["a10"]
    assert a10["feasible"]
    assert a10["r"][0] < 1 < a10["r"][1]
    assert a10["c"][0] < 0 < a10["c"][1]


def test_rows_are_in_descending_order(results):
    assert results["a11"]["figure10"]["descending"]
    assert results["a11"]["figure12"]["descending"]


# --------------------------------------------------------------------------
# Rank ranges
# --------------------------------------------------------------------------

def _board(*entries):
    return [{"row": i, "model": f"m{i}", "rank_range": text,
             "cells": {"Index": (value, pm)}}
            for i, (value, pm, text) in enumerate(entries, 1)]


def test_rank_range_rule_on_a_small_board():
    board = _board((100, 5, "1"), (90, 4, "2–3"), (85, 3, "2–3"), (60, 2, "4"))
    out = stage_a.a12_rank_ranges(board)
    assert [(r["best"], r["worst"]) for r in out["rows"]] == [(1, 1), (2, 3), (2, 3), (4, 4)]
    assert out["best_equal"] == [1, 2, 3, 4] and out["worst_equal"] == [1, 2, 3, 4]


def test_rank_range_rule_sees_a_model_outside_the_board():
    board = _board((100, 5, "1"), (90, 4, "2"))
    outside = [{"model": "other", "cells": {"Index": (84, 3)}},
               {"model": "m1", "cells": {"Index": (100, 5)}}]
    out = stage_a.a12_rank_ranges(board, outside)
    assert out["outside_considered"] == ["other"]
    assert out["rows"][1]["outside_reaching"] == ["other"]
    assert out["rows"][0]["outside_reaching"] == []
    assert out["worst_below_outside"] == [2]


def test_rank_ranges_of_the_figures(results):
    f8, f11 = results["a12"]["figure8"], results["a12"]["figure11"]
    assert len(f8["best_equal"]) == 19 and len(f8["worst_equal"]) == 19
    assert f8["worst_printed_higher"] == []
    assert f8["rows"][19]["outside_reaching"] == ["Kimi K3.1 Pro (Max)"]
    assert f8["rows"][19]["printed_worst"] == 20
    assert f11["best_equal"] == list(range(1, 21))
    assert f11["worst_printed_higher"] == [15, 16, 17, 18, 19, 20]


# --------------------------------------------------------------------------
# Statements of the running text
# --------------------------------------------------------------------------

def test_statements(data):
    said = statements.check(data)
    assert len(said) == 18
    assert [s["outcome"] for s in said].count("agrees") == 17
    assert [s["outcome"] for s in said].count("partly") == 1
    assert [s["outcome"] for s in said].count("differs") == 0


def test_a_changed_value_turns_a_statement(data):
    changed = copy.deepcopy(data)
    for fig, column in (("figure8", "Index"), ("figure10", keyed.INDEX_10)):
        value, pm = changed[fig][1]["cells"][column]
        changed[fig][1]["cells"][column] = (value + 1, pm)
    said = statements.check(changed)
    assert said[0]["outcome"] == "differs"
    changed = copy.deepcopy(data)
    changed["figure12"][18]["cells"]["Unauthorized action"] = (1130, 44)
    assert statements.check(changed)[-1]["outcome"] == "differs"


# --------------------------------------------------------------------------
# The report refuses sentences that are no longer true
# --------------------------------------------------------------------------

def test_report_stops_when_a_row_fits(data, released, boards):
    changed = copy.deepcopy(data)
    value, pm = changed["figure10"][8]["cells"][keyed.INDEX_10]
    changed["figure10"][8]["cells"][keyed.INDEX_10] = (value - 1, pm)   # gap becomes 1
    results = stage_a.run(changed)
    assert results["a1"]["fits"] == [9]
    with pytest.raises(report.ReportError, match="no row fits within rounding"):
        report.markdown(changed, results, statements.check(changed), released, boards)


def test_report_stops_when_the_alignment_control_fails(data, released, boards):
    changed = copy.deepcopy(data)
    value, pm = changed["figure12"][0]["cells"][keyed.INDEX_12]
    changed["figure12"][0]["cells"][keyed.INDEX_12] = (value + 5, pm)
    results = stage_a.run(changed)
    with pytest.raises(report.ReportError, match="Alignment Index fits in every row"):
        report.markdown(changed, results, statements.check(changed), released, boards)


def test_report_stops_when_an_end_of_the_constant_is_no_whole_hundredth(data, results, released, boards):
    """The report prints the range of the constant with two decimals. An end between two hundredths
    would be printed as the nearest one, which can lie outside the range."""
    assert (results["a3"]["low"], results["a3"]["high"]) == (F("2.15"), F(3))
    for end, value in (("low", F("2.151")), ("high", F("2.994"))):
        changed = copy.deepcopy(results)
        changed["a3"][end] = value
        with pytest.raises(report.ReportError, match="the ends of the constant's range are whole hundredths"):
            report.markdown(data, changed, statements.check(data), released, boards)


def test_report_stops_when_no_ratio_with_five_decimals_fits(data, results, released, boards):
    """Ratios that fit every row remain, but the range holds no number with the five decimals printed."""
    narrow = copy.deepcopy(results)
    narrow["a4"].update(low=F("1.001741"), high=F("1.001749"))
    with pytest.raises(report.ReportError, match="one ratio with five decimals fits all rows"):
        report.markdown(data, narrow, statements.check(data), released, boards)
    # Widened until it holds one number with five decimals, the range is printed, with both ends at that number.
    narrow["a4"].update(low=F("1.001741"), high=F("1.001751"))
    assert "for any ratio from 1.00175 to 1.00175." in report.markdown(data, narrow, statements.check(data), released, boards)


def test_report_stops_when_the_results_say_that_no_ratio_fits(data, results, released, boards):
    """The results say by a flag of their own whether any ratio fits every row. With the true ends of
    the range and that flag set, the record contradicts itself, and the report is not written."""
    assert not results["a4"]["empty"] and results["a4"]["low"] < results["a4"]["high"]
    flagged = copy.deepcopy(results)
    flagged["a4"]["empty"] = True
    with pytest.raises(report.ReportError, match="one ratio with five decimals fits all rows"):
        report.markdown(data, flagged, statements.check(data), released, boards)


# --------------------------------------------------------------------------
# The exact solver
# --------------------------------------------------------------------------

def test_exact_lp_small_problem():
    # maximise x + y with x + 2y <= 4, 3x + y <= 6
    status, value, x = exact_lp.solve([-1, -1], [[1, 2], [3, 1]], [4, 6])
    assert status == exact_lp.OPTIMAL
    assert -value == F(14, 5) and x == [F(8, 5), F(6, 5)]


def test_exact_lp_infeasible_and_unbounded():
    assert exact_lp.solve([1], [[1], [-1]], [1, -2])[0] == exact_lp.INFEASIBLE
    assert exact_lp.solve([-1], [[-1]], [0])[0] == exact_lp.UNBOUNDED
    assert exact_lp.value_range(0, 1, [[1], [-1]], [1, -2]) is None


def test_exact_lp_with_an_equality_and_a_negative_right_side():
    # x + y = 1, x >= 1/4 written as -x <= -1/4
    assert exact_lp.value_range(0, 2, [[-1, 0]], [F(-1, 4)], [[1, 1]], [1]) == (F(1, 4), F(1))
    assert exact_lp.value_range(1, 2, [[-1, 0]], [F(-1, 4)], [[1, 1]], [1]) == (F(0), F(3, 4))
