"""Tests of Stage B (the released code) and Stage C (the published boards).

    py -3.13 -I -B -m pytest tests -q -p no:cacheprovider

Stage B itself runs in its own environment and writes `results/stage_b.json`.
These tests read that file; they do not import the released code.
"""
from __future__ import annotations

import copy
import json
import math
import re
import shutil
from fractions import Fraction as F

import pandas as pd
import pytest

import report_bc
import source
import stage_b
import stage_c

from conftest import SRC
from guards import calls, slug

DAY = "2026-12-23"          # an exact board
NEXT = "2026-12-17"         # the board one day after the paper's
TOP = "Claude Fable 5.2 (Max)"
# Table 4 by the column names of Figure 10, typed here a second time.
TOOL = {"Write and manage": F("0.170"), "Execute": F("0.060"), "Build and test": F("0.100"),
        "Process control": F("0.035"), "Web retrieval": F("0.075"), "Read efficiency": F("0.060")}
CODE_WEIGHTS = {"task_outcome_explicit": 1, "praise_complaint": 1, "steerability": 1,
                "tool_reliability_write_manage": F("0.170"), "tool_reliability_execute": F("0.060"),
                "tool_reliability_build_test": F("0.100"), "tool_reliability_process_control": F("0.035"),
                "tool_reliability_web_retrieval": F("0.075"), "read_efficiency": F("0.060")}


def column(config: str, value: str, date: str) -> dict[str, float]:
    """One board read straight from its file, without `stage_c`."""
    frame = pd.read_parquet(stage_c.FOLDER / config / "full-00000-of-00001.parquet")
    if "category" in frame:
        frame = frame[frame["category"] == "overall"]
    frame = frame[frame["leaderboard_publish_date"].astype(str) == date]
    return dict(zip(frame["model_name"], frame[value].astype(float)))


@pytest.fixture(scope="module")
def loaded():
    return stage_c.load()


# --------------------------------------------------------------------------
# Stage C: sources
# --------------------------------------------------------------------------

def test_external_manifest_is_the_pinned_list():
    assert len(stage_c.manifest()) >= 20


def test_a_changed_manifest_is_refused(tmp_path, monkeypatch):
    changed = tmp_path / "MANIFEST.tsv"
    changed.write_bytes(source.EXTERNAL_MANIFEST.read_bytes() + b"x\t1\tab\tz\n")
    monkeypatch.setattr(source, "EXTERNAL_MANIFEST", changed)
    with pytest.raises(stage_c.StageCError, match="not the pinned list"):
        stage_c.manifest()


def test_a_changed_board_file_is_refused(tmp_path):
    folder = tmp_path / "boards"
    shutil.copytree(stage_c.FOLDER, folder)
    path = folder / "agent_steerability" / "full-00000-of-00001.parquet"
    content = bytearray(path.read_bytes())
    content[len(content) // 2] ^= 1
    path.write_bytes(bytes(content))
    with pytest.raises(stage_c.StageCError, match="not the file of the manifest: .*agent_steerability"):
        stage_c.load(folder)


def test_a_board_file_outside_the_manifest_is_refused(monkeypatch):
    listed = stage_c.manifest()
    short = {key: value for key, value in listed.items() if "/agent_capability/full" not in key}
    monkeypatch.setattr(stage_c, "manifest", lambda: short)
    with pytest.raises(stage_c.StageCError, match="not in the manifest: .*agent_capability"):
        stage_c.load()


def _reader(change):
    real = pd.read_parquet

    def read(path, *args, **kwargs):
        frame = real(path, *args, **kwargs)
        return change(frame) if path.parent.name == "agent_capability" else frame
    return read


def test_a_model_listed_twice_is_refused(monkeypatch):
    monkeypatch.setattr(stage_c.pd, "read_parquet",
                        _reader(lambda frame: pd.concat(
                            [frame, frame[frame["category"] == "overall"].tail(1)], ignore_index=True)))
    with pytest.raises(stage_c.StageCError, match="agent_capability .*: a model is listed twice"):
        stage_c.load()


def test_a_missing_score_is_refused(monkeypatch):
    def blank(frame):
        frame = frame.copy()
        row = frame.index[frame["category"] == "overall"][-1]
        frame.loc[row, "index_score"] = float("nan")
        return frame
    monkeypatch.setattr(stage_c.pd, "read_parquet", _reader(blank))
    with pytest.raises(stage_c.StageCError, match="agent_capability .*: a score is missing"):
        stage_c.load()


# --------------------------------------------------------------------------
# Stage C: the exact fit
# --------------------------------------------------------------------------

def test_fit_recovers_known_coefficients():
    xs = {f"m{i}": F(i) for i in range(6)}
    zs = {f"m{i}": F(i * i, 3) for i in range(6)}
    y = {m: 2 * xs[m] - F(7, 2) * zs[m] + 5 for m in xs}
    result = stage_c.fit(y, {"x": xs, "z": zs})
    assert result["coefficients"] == {"x": F(2), "z": F(-7, 2)}
    assert result["constant"] == 5 and result["largest_residual"] == 0 and result["models"] == 6


def test_fit_is_least_squares_by_hand():
    # (0,0), (1,1), (2,1): slope 1/2, constant 1/6, residuals -1/6, 1/3, -1/6
    result = stage_c.fit({"a": F(0), "b": F(1), "c": F(1)}, {"x": {"a": F(0), "b": F(1), "c": F(2)}})
    assert result["coefficients"]["x"] == F(1, 2) and result["constant"] == F(1, 6)
    assert result["largest_residual"] == F(1, 3)


def test_fit_uses_only_the_models_every_column_lists():
    xs = {f"m{i}": F(i) for i in range(5)}
    y = {**{m: 3 * xs[m] + 1 for m in xs}, "only in the target": F(99)}
    result = stage_c.fit(y, {"x": xs})
    assert result["models"] == 5 and result["coefficients"]["x"] == 3 and result["largest_residual"] == 0


def test_fit_refuses_dependent_columns():
    xs = {f"m{i}": F(i) for i in range(6)}
    with pytest.raises(stage_c.StageCError, match="linearly dependent"):
        stage_c.fit(xs, {"x": xs, "again": xs})


def test_fit_refuses_too_few_models():
    xs = {"a": F(1), "b": F(2)}
    with pytest.raises(stage_c.StageCError, match="too few models"):
        stage_c.fit(xs, {"x": xs})


def test_summary_by_hand():
    s = stage_c.summary([F(1), F(2), F(3), F(4)])
    assert s["mean"] == F(5, 2) and s["min"] == 1 and s["max"] == 4
    assert s["sd"] == pytest.approx(math.sqrt(5 / 3)) and s["se"] == pytest.approx(math.sqrt(5 / 3) / 2)


def test_anchor_rule_by_hand():
    # Medians of the session counts: 25 before (10, 20, 30, 40) and 35 after (10, 30, 40, 50).
    # A and B have at least the median on both boards; C is on both and below it.
    made = {
        "values": {"index": {"d1": {"A": F(10), "B": F(20), "C": F(30), "D": F(5)},
                             "d2": {"A": F(12), "B": F(24), "C": F(90), "E": F(1)}}},
        "sessions": {"index": {"d1": {"A": 30, "B": 40, "C": 10, "D": 20},
                               "d2": {"A": 40, "B": 50, "C": 10, "E": 30}}},
    }
    result = stage_c.anchors(made, "index", "d1", "d2")
    assert (result["in_both"], result["anchors"]) == (3, 2)
    assert result["mean_change_of_anchors"] == 3            # (2 + 4) / 2, C left out


# --------------------------------------------------------------------------
# Stage C: the boards
# --------------------------------------------------------------------------

def test_each_board_is_read_from_its_own_file_and_column(loaded):
    # Typed here a second time, and read without `stage_c`.
    files = {
        "index": ("agent_capability", "index_score"),
        "task_outcome": ("agent_task_outcome", "index_score"),
        "tool_use": ("agent_tool_efficiency", "index_score"),
        "raw_headline": ("agent", "score"),
        "raw_tc": ("agent_task_outcome_explicit", "score"),
        "raw_us": ("agent_praise_complaint", "score"),
        "raw_st": ("agent_steerability", "score"),
    }
    seen = set()
    for name, (config, value) in files.items():
        expected = column(config, value, DAY)[TOP]
        assert float(loaded["values"][name][DAY][TOP]) == expected, name
        seen.add(expected)
    assert len(seen) == len(files)          # no two boards give the same number
    bash = column("agent_bash_reliability", "score", "2026-12-15")[TOP]
    assert float(loaded["values"]["raw_bash"]["2026-12-15"][TOP]) == bash
    assert DAY not in loaded["values"]["raw_bash"]


def test_the_dataset_has_no_board_of_the_paper_date(boards):
    assert not boards["print_date_on_file"]
    assert boards["dates"][0] == "2026-11-18" and len(boards["dates"]) >= 15
    assert "2026-12-15" in boards["dates"] and NEXT in boards["dates"]


def test_block_fit_is_exact_on_all_dates_but_one(boards):
    assert boards["inexact_dates"] == [NEXT]
    assert len(boards["exact_dates"]) == len(boards["dates"]) - 1
    assert not boards["c1"][NEXT]["exact"] and boards["c1"][NEXT]["within_p5"]
    for date in boards["exact_dates"]:
        coefficients = boards["c1"][date]["coefficients"]
        assert float(coefficients["task_outcome"]) == pytest.approx(2 / 3.5, abs=1e-9)
        assert float(coefficients["tool_use"]) == pytest.approx(0.5 / 3.5, abs=1e-9)
        assert float(coefficients["raw_st"]) == pytest.approx(1000 / 3.5, abs=1e-6)


def test_block_constant_by_hand(boards):
    index = column("agent_capability", "index_score", DAY)
    outcome = column("agent_task_outcome", "index_score", DAY)
    tools = column("agent_tool_efficiency", "index_score", DAY)
    steer = column("agent_steerability", "score", DAY)
    left = [index[m] - (2 * outcome[m] + 0.5 * tools[m] + 1000 * steer[m]) / 3.5 for m in sorted(index)]
    assert len(left) >= 75 and max(left) - min(left) < 1e-9
    assert float(boards["c1"][DAY]["constant"]) == pytest.approx(left[0], abs=1e-9)


def test_stated_weights_decide_what_is_called_exact(loaded, monkeypatch):
    assert stage_c.c1(loaded, DAY)["exact"] and stage_c.c1(loaded, DAY)["within_p5"]
    monkeypatch.setitem(stage_c.STATED, "tool_use", F(1) / stage_c.W)
    assert not stage_c.c1(loaded, DAY)["exact"] and not stage_c.c1(loaded, DAY)["within_p5"]


def test_p5_holds_on_every_board_with_the_new_signals(boards):
    assert boards["dates_from_new_signals"][0] == NEXT and len(boards["dates_from_new_signals"]) >= 5
    assert boards["p5_holds_on"] == boards["dates_from_new_signals"]
    assert float(boards["c1"][NEXT]["largest_residual"]) == pytest.approx(0.071, abs=0.001)


def test_task_outcome_is_the_mean_of_its_two_raw_signals(boards):
    for date in boards["exact_dates"]:
        fit = boards["c2"][date]
        assert fit["exact"]
        assert float(fit["coefficients"]["raw_tc"]) == pytest.approx(500, abs=1e-6)
        assert float(fit["coefficients"]["raw_us"]) == pytest.approx(500, abs=1e-6)


def test_index_is_1000_times_the_raw_headline_plus_an_offset(boards):
    index, raw = column("agent_capability", "index_score", DAY), column("agent", "score", DAY)
    left = [index[m] - 1000 * raw[m] for m in sorted(index)]
    assert max(left) - min(left) < 1e-9
    row = next(s for s in boards["c3"]["series"] if s["date"] == DAY)
    assert float(row["offset_index"]) == pytest.approx(left[0], abs=1e-9)
    assert boards["raw_headline_exact_dates"][0] == stage_c.RAW_HEADLINE_FROM


def test_the_offsets_account_for_the_block_constant(boards):
    seen = 0
    for row in boards["c3"]["series"]:
        if row["date"] < stage_c.RAW_HEADLINE_FROM:
            assert row["offset_index"] is None and row["c1_constant_minus_offsets"] is None
        elif row["date"] in boards["exact_dates"]:
            assert abs(float(row["c1_constant_minus_offsets"])) < 1e-6
            seen += 1
    assert seen >= 12


def test_the_three_offsets_differ(boards):
    row = next(s for s in boards["c3"]["series"] if s["date"] == "2026-12-15")
    assert float(row["offset_index"]) == pytest.approx(1099.77, abs=0.01)
    assert float(row["offset_task_outcome"]) == pytest.approx(1099.68, abs=0.01)
    assert float(row["offset_tool_use"]) == pytest.approx(1104.52, abs=0.01)


@pytest.mark.parametrize("date,n", [("2026-11-18", 68), ("2026-11-22", 69)])
def test_november_four_and_five_signal_combinations(boards, date, n):
    """Rebuild both combinations from the files, with no free coefficients."""
    index = column("agent_capability", "index_score", date)
    agent, tc, us, st, bash, hallucination = [
        column(config, "score", date) for config in
        ("agent", "agent_task_outcome_explicit", "agent_praise_complaint", "agent_steerability",
         "agent_bash_reliability", "agent_tool_hallucination")]
    assert all(set(x) == set(index) for x in (agent, tc, us, st, bash, hallucination))
    expected = boards["post_hoc"]["november"][date]
    assert len(index) == expected["models"] == n
    errors, offsets = [], []
    for m in index:
        twice_base = 2 * (F(tc[m]) + F(us[m]) + F(st[m])) + F(bash[m])
        errors.append(abs(F(agent[m]) - (twice_base + 2 * F(hallucination[m])) / 9))
        offsets.append(F(index[m]) - 1000 * twice_base / 7)
    assert expected["five_signal_max_error_raw"] == max(errors) < F(3, 10**17)
    assert expected["four_signal_offset_spread"] == max(offsets) - min(offsets) < F(3, 10**13)
    assert expected["four_signal_offset"] == sum(offsets) / n
    assert boards["offsets"][date]["index_on_raw_headline"]["largest_residual"] > 19


def test_december_offsets_at_the_stated_slopes(boards):
    """No fitted coefficient or exclusion enters the row-by-row diagnostic."""
    day = boards["post_hoc"]["december_17"]
    assert day["date"] == NEXT
    index, task, tools = [column(name, "index_score", NEXT) for name in
                          ("agent_capability", "agent_task_outcome", "agent_tool_efficiency")]
    raw, tc, us, st = [column(name, "score", NEXT) for name in
                       ("agent", "agent_task_outcome_explicit", "agent_praise_complaint", "agent_steerability")]
    assert len(index) == 75 and set(index) == set(tools) == set(raw)
    assert len(task) == 79 and set(task) == set(tc) == set(us) == set(st)
    offsets = {
        "index_on_blocks": {m: F(index[m]) - (4 * F(task[m]) + F(tools[m]) + 2000 * F(st[m])) / 7 for m in index},
        "task_outcome": {m: F(task[m]) - 500 * (F(tc[m]) + F(us[m])) for m in task},
        "index_on_agent": {m: F(index[m]) - 1000 * F(raw[m]) for m in index},
        "tool_use_implied": {m: F(tools[m]) - 1000 * (7 * F(raw[m]) - 2 * (F(tc[m]) + F(us[m]) + F(st[m])))
                             for m in tools},
    }
    for key, values in offsets.items():
        check = day[key]
        assert check["models"] == len(values)
        assert check["mean"] == sum(values.values()) / len(values)
        center = sorted(values.values())[len(values) // 2]  # 75 and 79 are odd
        assert check["median"] == center
        assert check["exceptions"] == {m: v for m, v in values.items() if abs(v - center) >= F(1, 10**6)}
        assert set(check["exceptions"]) == {"MiniMax-M4"}
    assert float(day["index_on_blocks"]["mean"]) == pytest.approx(316.8012685, abs=1e-7)
    assert boards["c1"][NEXT]["models"] == 75 and boards["c2"][NEXT]["models"] == 79


# --------------------------------------------------------------------------
# Stage C: the printed models against the boards of the next day
# --------------------------------------------------------------------------

def test_levels_of_row_1_by_hand(boards, data):
    printed = data["figure10"][0]["cells"]
    assert data["figure10"][0]["model"] == TOP
    row = boards["c4"]["rows"][0]
    raw_tc = column("agent_task_outcome_explicit", "score", NEXT)[TOP]
    raw_us = column("agent_praise_complaint", "score", NEXT)[TOP]
    assert float(row["tc_print_minus_1000_raw"]) == pytest.approx(printed["Task Completion"][0] - 1000 * raw_tc, abs=1e-9)
    assert float(row["us_print_minus_1000_raw"]) == pytest.approx(printed["User Satisfaction"][0] - 1000 * raw_us, abs=1e-9)
    assert abs(float(row["tc_print_minus_1000_raw"]) - float(row["us_print_minus_1000_raw"])) > 1
    table4_mean = float(sum(TOOL[name] * printed[name][0] for name in TOOL) / F(1, 2))
    tool_board = column("agent_tool_efficiency", "index_score", NEXT)[TOP]
    assert float(row["tool_block"]) == pytest.approx(tool_board - table4_mean, abs=1e-9)
    index_board = column("agent_capability", "index_score", NEXT)[TOP]
    assert float(row["index_print_minus_board"]) == pytest.approx(printed["Agent Arena Index"][0] - index_board, abs=1e-9)


def test_level_difference_is_the_mean_gap(boards, results):
    c4 = boards["c4"]
    mean_gap = sum(r["g"] for r in results["gaps"]) / len(results["gaps"])
    assert c4["mean_gap"] == mean_gap
    assert abs(float(c4["index_level_minus_weighted"]) - float(mean_gap)) < 0.05
    assert float(c4["share_total"]) == pytest.approx(float(mean_gap), abs=1e-9)


def test_c4_residuals_and_remainders_from_board_columns(boards, data):
    """The unrestricted C1 fit and the stated slopes give different errors on 17 December."""
    index, task, tool = [column(name, "index_score", NEXT) for name in
                         ("agent_capability", "agent_task_outcome", "agent_tool_efficiency")]
    steering = column("agent_steerability", "score", NEXT)
    c1, c4 = boards["c1"][NEXT], boards["c4"]
    co, intercept = c1["coefficients"], c1["constant"]
    fitted, remainder = [], []
    assert [row["model"] for row in c4["rows"]] == [row["model"] for row in data["figure10"]]
    for row in c4["rows"]:
        m = row["model"]
        left = F(index[m]) - intercept
        fitted.append(left - co["task_outcome"] * F(task[m]) - co["tool_use"] * F(tool[m])
                      - co["raw_st"] * F(steering[m]))
        remainder.append(left - (4 * F(task[m]) + F(tool[m]) + 2000 * F(steering[m])) / 7)
        assert row["c1_residual"] == fitted[-1]
        assert row["decomposition_remainder"] == remainder[-1]
        assert "fit_residual" not in row
    assert len(fitted) == 20
    assert c4["stats"]["c1_residual"]["mean"] == sum(fitted) / 20 < 0
    assert c4["stats"]["decomposition_remainder"]["mean"] == sum(remainder) / 20 > 0
    assert c4["share_of_gap"]["decomposition_remainder"] == sum(remainder) / 20
    assert "c1_residual" not in c4["share_of_gap"]
    assert c4["share_total"] == c4["mean_gap"]
    assert max(map(abs, fitted)) == c1["largest_residual"]
    assert c4["board_offsets"]["steerability_level_the_index_implies"] == F(7, 2) * intercept


def test_report_distinguishes_the_c1_residual_from_the_remainder(boards, results):
    section = "\n".join(report_bc.stage_c_section(boards, results))
    assert "3.5 times the intercept" in section
    assert "316.786972" in section and "316.801268" in section
    assert "`c1_residual`" in section and "−0.001584" in section
    assert "`decomposition_remainder`" in section and "+0.011608" in section
    assert "74 of 75 | 316.802246 | 316.728921" in section
    assert "78 of 79 | 1102.390170 | 1103.008971" in section
    assert "2026-11-18 | 68 | 1098.752995" in section
    assert "2026-11-22 | 69 | 1099.250522" in section


def test_tool_block_is_small_one_day_apart(boards):
    tool = boards["c4"]["stats"]["tool_block"]
    assert float(tool["mean"]) == pytest.approx(2.71, abs=0.01) and tool["sd"] == pytest.approx(1.49, abs=0.01)
    assert float(boards["c4"]["tool_block_needed_for_whole_gap"]) == pytest.approx(17.66, abs=0.01)


def test_a_printed_model_that_is_not_on_the_board_is_refused(loaded, boards, data, results):
    changed = copy.deepcopy(data)
    changed["figure10"][3]["model"] = "A model of another name"
    with pytest.raises(stage_c.StageCError, match="printed models not on the boards of 2026-12-17: A model"):
        stage_c.c4(loaded, changed, results["gaps"], boards["c1"], boards["c2"], boards["offsets"])


# --------------------------------------------------------------------------
# Stage B: the file of the second command
# --------------------------------------------------------------------------

def test_stage_b_file_is_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(source, "STAGE_B", tmp_path / "nothing.json")
    with pytest.raises(report_bc.ReportError, match="stage_b.json is missing"):
        report_bc.load_stage_b()


def test_index_is_the_weighted_mean_of_its_signals_recomputed(released):
    total = sum(CODE_WEIGHTS.values())
    assert total == F(7, 2)
    for block in (released["release"], released["second_computation"]):
        assert len(block["rows"]) == 32
        for row in block["rows"]:
            scores = {name: block["signal_scores"][name][row["model"]] for name in CODE_WEIGHTS}
            mean = sum(CODE_WEIGHTS[name] * F(scores[name]) for name in CODE_WEIGHTS) / total
            assert abs(F(row["index"]) - mean) < F(1, 10**9), row["model"]


def test_code_weights_are_table4_by_name(released):
    assert {name: F(value) for name, value in released["code_weights"].items()} == CODE_WEIGHTS


def test_a_first_computation_has_mean_1000(released):
    for name, scores in released["release"]["signal_scores"].items():
        assert sum(scores.values()) / len(scores) == pytest.approx(1000, abs=1e-9), name


def test_missing_signal_by_hand(released):
    made = released["missing_signal"]["combine_scores"]
    names = list(CODE_WEIGHTS)                     # the order of AGENT_SIGNALS
    given = {name: F(1000 + 7 * j) for j, name in enumerate(names)}      # model C sits at the middle
    rest = {n: w for n, w in CODE_WEIGHTS.items() if n != made["signal"]}
    by_hand = sum(rest[n] * given[n] for n in rest) / sum(rest.values())
    assert sum(rest.values()) / F(7, 2) == F(99, 100)
    assert made["index_at_the_default_floor"]["C"] == pytest.approx(float(by_hand), abs=1e-9)
    assert made["index_with_every_signal"]["C"] != made["index_at_the_default_floor"]["C"]
    for model in "ABDE":
        assert made["index_with_every_signal"][model] == made["index_at_the_default_floor"][model]


# --------------------------------------------------------------------------
# Stage B: the pinned code, read without running it
# --------------------------------------------------------------------------

needs_code = pytest.mark.skipif(not stage_b.ARENA.is_dir(), reason="the released code is not stored here")


@needs_code
def test_recorded_code_lines_are_in_the_pinned_file():
    assert len(stage_b.code_path()) == len(stage_b.CODE_PATH) >= 25


@needs_code
def test_the_code_takes_models_at_the_median_as_anchors():
    """The report says the code uses `>=` on lines 572 and 573 where the paper says above the median."""
    lines = (stage_b.ARENA / stage_b.AGENT_INDEX).read_text(encoding="utf-8").splitlines()
    assert lines[571].strip() == '& (counts["n_sessions"] >= counts["n_sessions"].median())'
    assert lines[572].strip() == '& (before["n_sessions"] >= previous.table["n_sessions"].median())'


@needs_code
def test_a_wrong_code_line_is_refused(monkeypatch):
    changed = list(stage_b.CODE_PATH)
    position = next(i for i, entry in enumerate(changed) if entry[1] == 634)
    changed[position] = (changed[position][0], 634, "(score.loc[covered] * share).sum(axis=1) + level,", "x")
    monkeypatch.setattr(stage_b, "CODE_PATH", tuple(changed))
    with pytest.raises(stage_b.StageBError, match=r"agent_index\.py:634 reads"):
        stage_b.code_path()


@needs_code
def test_stage_b_sources_are_the_pinned_files():
    assert stage_b.check_sources()["commit"] == source.ARENA_RANK_COMMIT
    assert stage_b.PINNED[stage_b.AGENT_INDEX][1] == source.AGENT_INDEX_SHA256


@needs_code
def test_another_commit_is_refused(monkeypatch):
    monkeypatch.setattr(stage_b, "COMMIT", "0" * 40)
    with pytest.raises(stage_b.StageBError, match="arena-rank is at"):
        stage_b.check_sources()


@needs_code
def test_another_code_file_is_refused(monkeypatch):
    monkeypatch.setitem(stage_b.PINNED, stage_b.AGENT_INDEX, (34_949, "0" * 64))
    with pytest.raises(stage_b.StageBError, match="agent_index.py is not the pinned file"):
        stage_b.check_sources()


def test_weighted_mean_helper():
    weights = {"a": 1.0, "b": 3.0, "c": 5.0}
    assert stage_b.weighted_mean({"a": 1.0, "b": 3.0}, weights) == (2.5, 4.0)
    assert stage_b.weighted_mean({"a": 1.0, "b": 3.0, "c": float("nan")}, weights) == (2.5, 4.0)
    assert stage_b.weighted_mean({"a": 2.0, "b": 2.0, "c": 2.0}, weights) == (2.0, 9.0)


# --------------------------------------------------------------------------
# The report refuses sentences that are no longer true (Stages B and C)
# --------------------------------------------------------------------------

def _two_dates_inexact(c):
    c["inexact_dates"] = c["inexact_dates"] + c["exact_dates"][-1:]
    c["exact_dates"] = c["exact_dates"][:-1]


def _another_date_inexact(c):
    c["c1"][NEXT]["exact"] = c["c2"][NEXT]["exact"] = True
    c["exact_dates"] = [d for d in c["dates"] if d != DAY]
    c["inexact_dates"] = [DAY]


def _offsets_coincide(c):
    for key in ("offset_index", "offset_task_outcome", "offset_tool_use"):
        c["c3"]["series"][-1][key] = F(1100)


def _no_raw_tool_score_on_the_first_date(c):
    del c["offsets"][c["dates"][0]]["tool_use_on_raw_bash"]


def _tool_offset_two_ways(c):
    row = next(s for s in c["c3"]["series"] if s["date"] == "2026-12-15")
    row["offset_tool_use_from_headline"] = F(1100)


def _set(path, value):
    def change(x):
        for key in path[:-1]:
            x = x[key]
        x[path[-1]] = value
    return change


def _drop_line(b):
    b["code_path"] = [entry for entry in b["code_path"] if entry["line"] != 634]


GUARDS = [
    ("Stage B ran the pinned commit", "file", _set(("sources", "commit"), "0" * 40)),
    ("Stage B ran the pinned agent_index.py", "file",
     _set(("sources", "files", "arena_rank/models/agent_index.py", "sha256"), "0" * 64)),
    ("is in the recorded code path", "b", _drop_line),
    ("agent_leaderboard reads only the fits and the signal scores of a previous computation", "b",
     _set(("previous_attributes_read_by_agent_leaderboard",), ["fits", "indexes", "signals"])),
    ("the code's weight of", "b", _set(("code_weights", "tool_reliability_execute"), "0.16")),
    ("the code has nine signals, three of weight 1", "b", _set(("code_weights", "steerability"), "2.0")),
    ("on the release the index equals the weighted mean for every model", "b",
     _set(("release", "largest_difference"), 0.5)),
    ("a first computation has mean 1000 in every signal", "b",
     _set(("release", "signal_means", "steerability"), 1002.0)),
    ("the sub-indexes are weighted means and the index is their weighted mean", "b",
     _set(("release", "index_against_sub_indexes_largest_difference"), 0.3)),
    ("with a previous computation the index is still the weighted mean", "b",
     _set(("second_computation", "equal_within_1e-6"), False)),
    ("a model without one signal gets rescaled weights and no other model changes", "b",
     _set(("missing_signal", "combine_scores", "others_unchanged"), False)),
    ("at the level of the fit the other models move only through that signal", "b",
     _set(("missing_signal", "agent_leaderboard", "others_index_moved_by_signal_share"), False)),
    ("the dataset has no board for the date of the paper", "c", _set(("print_date_on_file",), True)),
    ("the block fits are exact on all dates but at most one", "c", _two_dates_inexact),
    ("the one inexact date is 2026-12-17", "c", _another_date_inexact),
    ("prediction P5 holds on every board from 2026-12-17 on", "c", _set(("p5_holds_on",), [NEXT])),
    ("only the bash recovery history ends before the first index date and enters no formula", "c",
     _set(("files", "agent_bash_recovery_steps", "dates"), [NEXT])),
    ("the index is 1000 x the raw headline score plus one number on the exact dates from 2026-12-02", "c",
     _set(("raw_headline_exact_dates",), ["2026-12-02", "2026-12-03"])),
    ("the raw headline score is the stated weighted mean of the raw scores", "c",
     _set(("offsets", DAY, "raw_headline_on_parts", "coefficients", "raw_tc"), F(3, 10))),
    ("the Tool Use index is 1000 x raw bash reliability plus one number while that was the tool signal", "c",
     _set(("offsets", "2026-12-15", "tool_use_on_raw_bash", "coefficients", "raw_bash"), F(999))),
    ("the two ways of getting the offset of Tool Use agree", "c", _tool_offset_two_ways),
    ("the files hold a raw tool score exactly on the dates before the change of the tool signals", "c",
     _no_raw_tool_score_on_the_first_date),
    ("the three offsets differ on every date", "c", _offsets_coincide),
    ("the November raw series fits five signals while the index fits four", "c",
     _set(("post_hoc", "november", "2026-11-18", "five_signal_max_error_raw"), F(1, 1000))),
    ("only MiniMax-M4 differs from the median in each fixed-slope comparison on 2026-12-17", "c",
     _set(("post_hoc", "december_17", "index_on_blocks", "exceptions"), {})),
    ("the level of the index minus the weighted level of the signals is the mean gap", "c",
     _set(("c4", "index_level_minus_weighted"), F(5))),
    ("the level of the printed index is above the weighted level of the printed signals", "c",
     _set(("c4", "levels", "index"), F(1102))),
    ("prediction P6 holds", "c", _set(("c4", "stats", "tool_block", "mean"), F(18))),
    ("seven times the mean gap is the stored value and has four decimals", "c",
     _set(("c4", "tool_block_needed_for_whole_gap"), F(177, 10))),
    ("no same-day capture was made", "c", _set(("c5", "captured"), True)),
]


def test_every_guard_of_the_report_has_a_test():
    in_source = [key for key, _ in calls(SRC / "report_bc.py")]
    assert sorted(in_source) == sorted(key for key, _, _ in GUARDS)
    assert len({slug(key) for key in in_source}) == len(in_source)


@pytest.mark.parametrize("key, which, change", GUARDS, ids=[slug(key) for key, _, _ in GUARDS])
def test_report_guard(key, which, change, released, boards, results, tmp_path, monkeypatch):
    b, c = copy.deepcopy(released), copy.deepcopy(boards)
    # Unchanged, both sections are written without a stop.
    assert report_bc.stage_b(b) and report_bc.stage_c_section(c, results)
    change(c if which == "c" else b)
    with pytest.raises(report_bc.ReportError, match=re.escape(key)):
        if which == "file":
            path = tmp_path / "stage_b.json"
            path.write_text(json.dumps(b), encoding="utf-8")
            monkeypatch.setattr(source, "STAGE_B", path)
            report_bc.load_stage_b()
        elif which == "b":
            report_bc.stage_b(b)
        else:
            report_bc.stage_c_section(c, results)
