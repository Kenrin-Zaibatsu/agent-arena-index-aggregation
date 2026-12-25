"""The parts of `results/RESULTS.md` on Stage B, Stage C and the three explanations.

Stage B's numbers come from `results/stage_b.json`, written by the second
command. Stage C's come from `stage_c.run`. As in `report.py`, every number is
filled in from the results and `_require` stops the build when a sentence
would no longer be true of them.
"""
from __future__ import annotations

import json
from fractions import Fraction
from itertools import combinations

import keyed
import source
import stage_c
from wording import ReportError, _d, _require, _signed, _up

# Table 4 name -> the signal's name in the released code.
CODE_NAMES = {
    "Read efficiency": "read_efficiency",
    "Write/manage": "tool_reliability_write_manage",
    "Execute": "tool_reliability_execute",
    "Build/test": "tool_reliability_build_test",
    "Process control": "tool_reliability_process_control",
    "Web retrieval": "tool_reliability_web_retrieval",
}
MAIN_CODE_NAMES = ("task_outcome_explicit", "praise_complaint", "steerability")
EQUAL = 1e-6
TINY = "0.000001"            # EQUAL and stage_c.EXACT, as the report writes them
TRILLIONTH = 1e-12
OFFSETS = (("offset_index", "the index"), ("offset_task_outcome", "Task Outcome"),
           ("offset_tool_use", "Tool Use"))
POST = ("the team's post “New tool use signals” of 2026-12-16 (`arena.ai/blog/new-tool-use-signals`, "
        "read on 2026-12-24)")


def load_stage_b() -> dict:
    """Reads what the second command wrote and checks that it ran the pinned code."""
    if not source.STAGE_B.is_file():
        raise ReportError("results/stage_b.json is missing: run src/stage_b.py in its environment first")
    b = json.loads(source.STAGE_B.read_text(encoding="utf-8"))
    _require(b["sources"]["commit"] == source.ARENA_RANK_COMMIT, "Stage B ran the pinned commit")
    pinned = b["sources"]["files"]["arena_rank/models/agent_index.py"]["sha256"]
    _require(pinned == source.AGENT_INDEX_SHA256, "Stage B ran the pinned agent_index.py")
    return b


def _sci(x: float) -> str:
    return f"{x:.1e}".replace("e-", " × 10^−").replace("^−0", "^−") if x else "0"


def _code(text: str) -> str:
    return f"`` {text} ``" if "`" in text else f"`{text}`"


def _residual(x) -> str:
    return "below 0.000001" if float(x) < EQUAL else _d(x, 3)


def _line(b: dict, file: str, line: int) -> dict:
    found = [e for e in b["code_path"] if e["file"].endswith(file) and e["line"] == line]
    _require(len(found) == 1, f"{file}:{line} is in the recorded code path")
    return found[0]


def stage_b(b: dict) -> list[str]:
    out: list[str] = []
    w = out.append
    rel, later, miss = b["release"], b["second_computation"], b["missing_signal"]

    w("## 8. The released code (Stage B)")
    w("")
    w(f"The authors' package `arena-rank` was fetched at commit `{b['sources']['commit']}` of "
      f"2026-12-18, the commit that added the Agent Arena Index. Its file "
      f"`arena_rank/models/agent_index.py` is pinned by size and hash (§13). "
      f"It was read, and then run by a second command in a Python environment of its own "
      f"(`src/stage_b.py`, which writes `results/stage_b.json`). Nothing in this section is "
      f"compared with Figure 10: the public release is a sample of 10,000 sessions and cannot "
      f"rebuild the paper's scores.")
    w("")
    w("**How the code sets a level and combines signals.** After importing the package, the "
      "script verifies the manifest hash before parsing it and checks the input files before "
      "fitting. The example helper reads directories. This audit opens only the two verified "
      "sample files and the verified production history for the comparison. After the run it checks "
      "each line below against the package source, stopping if a line is absent. In the table, "
      "“contrast” stands for a model's effect minus the mean effect of the anchors.")
    w("")
    w("| Where | Line of code | What it shows |")
    w("|---|---|---|")
    for e in b["code_path"]:
        w(f"| `{e['file'].rsplit('/', 1)[-1]}:{e['line']}` | {_code(e['text'])} | {e['shows']} |")
    w("")
    for file, line in (("agent_index.py", 567), ("agent_index.py", 577), ("agent_index.py", 687),
                       ("agent_index.py", 634), ("agent_index.py", 530)):
        _line(b, file, line)
    _require(b["previous_attributes_read_by_agent_leaderboard"] == ["fits", "signals"],
             "agent_leaderboard reads only the fits and the signal scores of a previous computation")
    w("- A signal gets its level in `index_scores`: 1000 at a first computation (line 567), and at "
      "a later one the mean previous score of that signal's anchors (line 577). This keeps the "
      "mean score of the anchors, as §3.2 of the paper describes. One detail differs: the paper "
      "takes the models with “above-median” numbers of sessions in both computations (p. 7), and "
      "the code also takes a model exactly at the median (`>=`, lines 572 and 573).")
    w("- `agent_leaderboard` hands each signal its own previous scores (line 687). Of a previous "
      "computation it reads two attributes, the signal fits and the signal scores, and no other; "
      "this was found by reading the source of the function at this commit. It does not read a "
      "previous index, so in this function no index carries a level of its own.")
    w("- `combine_scores` returns the weighted mean of the signal scores (line 634) and adds "
      "nothing. The three sub-indexes come from the same function with the same weights.")
    w("- A rank range is counted over every entry of the table the function is given (lines 529 "
      "and 530).")
    w("")
    w("| Table 4 | Weight | Name in the code | Weight in the code |")
    w("|---|---:|---|---:|")
    for name, value in keyed.TABLE4:
        code = b["code_weights"][CODE_NAMES[name]]
        _require(Fraction(code) == Fraction(value), f"the code's weight of {name} equals Table 4")
        w(f"| {name} | {value} | `{CODE_NAMES[name]}` | {code} |")
    w("")
    _require(all(Fraction(b["code_weights"][n]) == 1 for n in MAIN_CODE_NAMES)
             and len(b["code_weights"]) == 9, "the code has nine signals, three of weight 1")
    w("The six tool weights of the code equal Table 4, matched by name. Task completion, user "
      "satisfaction and steerability have weight 1.0. The default list of signals at this commit "
      "holds these nine and no other; the function also accepts another list.")
    w("")

    _require(rel["equal_within_1e-6"] and rel["largest_difference"] < TRILLIONTH
             and rel["entries_in_index"] == rel["entries_with_every_signal"] == rel["models"]
             and not rel["entries_left_out"], "on the release the index equals the weighted mean for every model")
    _require(all(abs(m - 1000) < EQUAL for m in rel["signal_means"].values())
             and abs(rel["index_mean"] - 1000) < EQUAL, "a first computation has mean 1000 in every signal")
    _require(all(s["largest_difference"] < EQUAL for s in rel["sub_indexes"].values())
             and rel["index_against_sub_indexes_largest_difference"] < EQUAL,
             "the sub-indexes are weighted means and the index is their weighted mean")
    w(f"**Run on the release.** The steps of the authors' notebook were run on the release "
      f"`lmarena-ai/agent-arena-10k`: {rel['sessions']:,} sessions of {rel['models']} models, "
      f"{rel['observations']:,} observations from {rel['first_day']} to {rel['last_day']}, with "
      f"the notebook's setting: a model needs at least 20 observations on a signal where the "
      f"code's default is 30, and steerability keeps its own minimum of 200. The coverage "
      f"floor is the code's default, {rel['min_coverage']}. All "
      f"{rel['entries_in_index']} models are scored on all nine signals. For each model the "
      f"index was compared with the weighted mean of that model's nine signal scores: a second "
      f"summation, in this audit's script, of the scores the code returned, with the code's "
      f"weights. The largest difference is {_sci(rel['largest_difference'])} index points, less "
      f"than a trillionth of a point. The mean score is 1000 in every signal and "
      f"in the index. Each sub-index equals the weighted mean of its signals, and the index "
      f"equals (2 × Task Outcome + Steering + 0.5 × Tool Use) / 3.5, to "
      f"{_sci(rel['index_against_sub_indexes_largest_difference'])}.")
    w("")
    kept = max(abs(a["mean_now"] - a["mean_before"]) for a in later["anchors"].values())
    counts = sorted(a["anchors"] for a in later["anchors"].values())
    _require(later["equal_within_1e-6"] and kept < EQUAL, "with a previous computation the index is still the weighted mean")
    w(f"**With a previous computation.** A check added after the tests were fixed: a first "
      f"computation on the sessions up to {later['cut']} ({later['entries_in_first_index']} "
      f"models), then a second on all sessions with the first handed in as the previous one. "
      f"Each signal keeps the mean score of its own anchors ({counts[0]} to {counts[-1]} anchors "
      f"per signal). The index is again the weighted mean of the signal scores for all "
      f"{later['entries_in_index']} models, to {_sci(later['largest_difference'])}. Anchoring "
      f"as this code does it adds no level to the index.")
    w("")
    prod = rel["production_board"]
    w(f"**The notebook's comparison with production.** The notebook's last step sets the release "
      f"index beside the production board of {prod['date']}. Its helper `anchor_to_production` "
      f"works out one offset from index scores (`example_utils.py:684`) and adds it to the "
      f"release index and to the two ends of its interval (line 686). It moves no signal. The "
      f"helper was not imported here (§11); this audit's script does the matching and the "
      f"arithmetic itself: it matches the models by name and works out the offset and the two "
      f"correlations, and applies the offset to no score. In this run "
      f"{prod['models_in_both']} models are on both boards, the offset is "
      f"{_signed(prod['offset'], 1)} points, and the correlation is {_d(prod['pearson'], 3)} "
      f"(Pearson) and {_d(prod['spearman'], 3)} (Spearman). The paper gives 0.862 and 0.876 on "
      f"p. 16 without naming the board or the models; that claim is outside this audit. The "
      f"helper's own comment says that a single computation has mean 1000 while production "
      f"keeps a level from its earlier computations (lines 674 and 675). This comment was read "
      f"before Stage B was run and counts as known in advance.")
    w("")
    cmb, fit = miss["combine_scores"], miss["agent_leaderboard"]
    lack = cmb["model_without_the_signal"]
    others = [m for m in cmb["models"] if m != lack]
    _require(cmb["kept_at_the_default_floor"] and cmb["others_unchanged"] and cmb["model_changed"]
             and abs(cmb["index_at_the_default_floor"][lack] - cmb["by_hand_for_the_model"]) < EQUAL,
             "a model without one signal gets rescaled weights and no other model changes")
    _require(fit["others_index_moved_by_signal_share"] and fit["still_weighted_mean"],
             "at the level of the fit the other models move only through that signal")
    moved = [fit["signal_score_of_the_others_moved_by"][m] for m in others]
    moved_index = [fit["index_moved_by"][m] for m in others]
    w(f"**A model that lacks one signal.** Made-up numbers, five models, model {lack} without "
      f"the process-control signal (weight {cmb['weight_of_the_signal']}). Its coverage is 0.99 "
      f"in exact arithmetic and {cmb['coverage_as_computed_by_the_code']} as the code computes "
      f"it, so the model stays above the code's floor of 0.99. Its index becomes the weighted "
      f"mean of the eight signals it has, with the weights rescaled: "
      f"{_d(cmb['index_with_every_signal'][lack])} with every signal, "
      f"{_d(cmb['index_at_the_default_floor'][lack])} without, which is the value worked out by "
      f"hand. The four other models keep their index exactly. A second made-up example goes "
      f"through the fit itself: {fit['observations']:,} observations fitted by "
      f"`agent_leaderboard`, with a coverage floor of {fit['min_coverage']} and a minimum of 30 "
      f"observations for every signal. There the model's index moves by "
      f"{_signed(fit['index_moved_by'][lack])}, and the other models' score on that signal "
      f"moves by {_signed(min(moved))} to {_signed(max(moved))}, because the signal is centred "
      f"and scaled again without the model. Their index moves by a hundredth of that "
      f"({_signed(min(moved_index), 3)} to {_signed(max(moved_index), 3)}). All 20 rows of "
      f"Figure 10 print nine signal scores. Whether this branch was taken when the published "
      f"boards were computed was not observed.")
    w("")
    w("**What this says about Figure 10.** For a model that has all nine signal scores, the "
      "released program returns an index that equals the weighted mean of those scores before "
      "any rounding for display, and its weights are those of Table 4. A table printed from one "
      "run of it would show gaps within rounding for such models. The run here used a sample and the notebook's settings "
      "and cannot reproduce Figure 10, and how the published boards were computed was not "
      "observed.")
    w("")
    return out


def _dash(x, places: int = 2) -> str:
    return "—" if x is None else _d(x, places)


def _spread(c: dict) -> dict[str, float]:
    """Highest minus lowest of the three offsets, on the dates where all three come from matching fits."""
    series = {s["date"]: s for s in c["c3"]["series"]}
    return {d: max(float(series[d][k]) for k, _ in OFFSETS) - min(float(series[d][k]) for k, _ in OFFSETS)
            for d in c["raw_headline_exact_dates"]}


def _closest(c: dict) -> tuple[str, str, str, float]:
    """The date and the two offsets that are nearest to each other."""
    series = {s["date"]: s for s in c["c3"]["series"]}
    return min(((d, first[1], second[1], abs(float(series[d][first[0]]) - float(series[d][second[0]])))
                for d in c["raw_headline_exact_dates"] for first, second in combinations(OFFSETS, 2)),
               key=lambda item: item[3])


def _board_diagnostics(c: dict) -> list[str]:
    """Checks added after the initial review. Keep all models in the fits above."""
    nov = c["post_hoc"]["november"]
    _require(sorted(nov) == ["2026-11-18", "2026-11-22"]
             and all(r["models"] == c["c1"][d]["listed"]["index"] == c["c1"][d]["models"]
                     and r["five_signal_max_error_raw"] < Fraction(3, 10**17)
                     and r["four_signal_offset_spread"] < Fraction(3, 10**13)
                     for d, r in nov.items()),
             "the November raw series fits five signals while the index fits four")
    dec = c["post_hoc"]["december_17"]
    day = dec["date"]
    comparisons = (
        ("Index minus the weighted blocks", "index_on_blocks", c["c1"][day]),
        ("Task Outcome minus 500 × (raw task completion + raw user satisfaction)",
         "task_outcome", c["c2"][day]),
        ("Index minus 1000 × the raw headline score", "index_on_agent", c["offsets"][day]["index_on_raw_headline"]),
        ("Implied Tool Use offset", "tool_use_implied", c["offsets"][day]["raw_headline_on_parts"]),
    )
    exception = "MiniMax-M4"
    _require(day == "2026-12-17" and all(
        dec[key]["models"] == fit["models"] and set(dec[key]["exceptions"]) == {exception}
        and abs(dec[key]["exceptions"][exception] - dec[key]["median"]) >= stage_c.EXACT
        for _, key, fit in comparisons),
        "only MiniMax-M4 differs from the median in each fixed-slope comparison on 2026-12-17")
    out = [
        "**Two checks added after review.** Both use the same stored boards and leave all models "
        "in the fits above.",
        "",
        "**18 and 22 November 2026.** On these dates the file `agent` and the index follow "
        "different combinations. Let R be the sum of raw task completion, user satisfaction "
        "and steerability, plus half of raw bash reliability. In every row, `agent.score` equals "
        "(R + raw tool hallucination) / 4.5 to within 3 × 10^−17 raw units. The index follows "
        "1000 × R / 3.5 plus a constant. The largest and smallest values of that difference "
        "on each date are less than 3 × 10^−13 points apart. This accounts for the poor match "
        "with `agent.score` on these two dates. The table above leaves the corresponding "
        "offsets blank because its comparison uses that file directly.",
        "",
        "| Date | Models | Mean of index minus 1000 × R / 3.5 |",
        "|---|---:|---:|",
    ]
    for d, row in sorted(nov.items()):
        out.append(f"| {d} | {row['models']} | {_d(row['four_signal_offset'], 6)} |")
    out.extend([
        "",
        f"**17 December 2026.** With the slopes fixed at the stated values, {exception} is "
        f"the only model at least {TINY} point from the median in each comparison. The first "
        "row uses (2 × Task Outcome + 0.5 × Tool Use + 1000 × raw steerability) / 3.5. "
        "The last row uses Tool Use minus 7000 × the raw headline score plus 2000 × the sum "
        "of raw task completion, user satisfaction and steerability. These comparisons share "
        "inputs. They locate the discrepancy without identifying a cause or a faulty input.",
        "",
        f"| Difference in index points | Within {TINY} of median | Median | {exception} |",
        "|---|---:|---:|---:|",
    ])
    for label, key, _ in comparisons:
        row = dec[key]
        out.append(f"| {label} | {row['models'] - 1} of {row['models']} | "
                   f"{_d(row['median'], 6)} | {_d(row['exceptions'][exception], 6)} |")
    out.append("")
    return out


def stage_c_section(c: dict, a: dict) -> list[str]:
    out: list[str] = []
    w = out.append
    dates = c["dates"]
    n = len(dates)
    exact, inexact = c["exact_dates"], c["inexact_dates"]
    size = sum(1 for _ in stage_c.ALL_CONFIGS)

    w("## 9. The published boards (Stage C)")
    w("")
    history = c["commit_history"]
    _require(not c["print_date_on_file"] and not history["board_dated_2026_12_16"],
             "the dataset has no board for the date of the paper")
    w(f"The team publishes its leaderboards as a dataset, `lmarena-ai/leaderboard-dataset`. The "
      f"{size} files of split `full` whose configuration name begins with `agent` were stored at "
      f"revision `{c['revision']}` (the head on 2026-12-24) and are listed with their hashes in "
      f"`external/MANIFEST.tsv`. The formulas use {len(stage_c.BOARDS)} of the {size} files. "
      f"The manifest also lists {size} files of split `latest`, which the build does not read. "
      f"The index board has {n} "
      f"publish dates, from {dates[0]} to {dates[-1]}. There is no board dated "
      f"{stage_c.PRINT_DATE}, the date as of which the paper gives its findings (p. 10). "
      f"Figure 10 itself has no date. The public commit history, read on {history['read_on']}, "
      f"also shows no board dated {stage_c.PRINT_DATE}. The commits for the board of "
      f"2026-12-15 ran from {history['board_of_2026_12_15_committed']}. The next commits "
      f"were for the board of 2026-12-17, on {history['next_agent_commit'].split(',')[0]}.")
    w("")
    w("| Board | File | Column | Unit |")
    w("|---|---|---|---|")
    label = {"index": "Agent Arena Index", "task_outcome": "Task Outcome index", "tool_use": "Tool Use index",
             "raw_headline": "Raw headline score from 2026-12-02, five-signal score in November",
             "raw_tc": "Raw task completion",
             "raw_us": "Raw user satisfaction", "raw_st": "Raw steerability",
             "raw_bash": "Raw bash reliability (to 2026-12-15)",
             "raw_hallucination": "Raw tool hallucination (November check only)"}
    for name, (config, column, _) in stage_c.BOARDS.items():
        unit = "index points" if column == "index_score" else "raw; 1 raw unit is 1000 index points"
        w(f"| {label[name]} | `{config}` | `{column}` | {unit} |")
    w("")
    w("For the three files of index scores only the category `overall` is read. “Raw” means the "
      "column `score` of a signal file; the column named `raw_score` in other files is not used. "
      "Which file holds which board is not taken from the file names alone. The authors' own "
      "helper names `agent_capability` as the production index (`example_utils.py:632`). The "
      "other assignments are this audit's choice, checked by the fits below. They are not the "
      "only ones that would fit: exchanging the two equally weighted raw scores of Task Outcome "
      "would fit as well. In these files the six tool signals do not appear one by one. Every "
      "fit is least squares on the stored numbers, solved in rational arithmetic, over the "
      f"models that are in every file of that fit on that date, so two fits of one date can "
      f"cover different numbers of models. A fit is said to match when its largest "
      f"residual and the distance of every coefficient from the stated value are below {TINY}. "
      f"“Exact” and “exactly”, below, mean matching in this sense: a statement about the stored "
      f"numbers to that tolerance, and not about how the boards were produced.")
    w("")

    w("**The index against its three blocks.** The files hold steerability as a raw score. If "
      "a steerability score is 1000 × that raw score plus a level, the stated weights imply "
      "index = (2 × Task Outcome + 0.5 × Tool Use + 1000 × raw steerability) / 3.5 + one "
      "constant, so the coefficients should be 2/3.5 = 0.571429, 0.5/3.5 = 0.142857 and, for "
      "raw steerability, 1000/3.5 = 285.714. The constant is fitted and has no stated value.")
    w("")
    w("| Date | Signals | Models | Task Outcome | Tool Use | Raw steerability | Constant | Largest residual |")
    w("|---|---|---:|---:|---:|---:|---:|---:|")
    for date in dates:
        f = c["c1"][date]
        co = f["coefficients"]
        w(f"| {date} | {f['signals']} | {f['models']} | {_d(co['task_outcome'], 6)} | "
          f"{_d(co['tool_use'], 6)} | {_d(co['raw_st'], 3)} | {_d(f['constant'], 3)} | "
          f"{_residual(f['largest_residual'])} |")
    w("")
    _require(len(exact) + len(inexact) == n and len(exact) >= n - 1
             and all(c["c1"][d]["exact"] and c["c2"][d]["exact"] for d in exact),
             "the block fits are exact on all dates but at most one")
    sentence = (f"On {len(exact)} of the {n} dates the fit matches: the three coefficients are "
                f"the stated ones to within {TINY} and one constant is left over, the same for "
                f"every model of that date.")
    if inexact:
        _require(inexact == ["2026-12-17"], "the one inexact date is 2026-12-17")
        f = c["c1"][inexact[0]]
        off = [abs(float(f["coefficients"][k]) - float(stage_c.STATED[k]))
               for k in ("task_outcome", "tool_use", "raw_st")]
        sentence += (f" The exception is {inexact[0]}, the first board after the change of the "
                     f"tool signals: the largest residual is {_d(f['largest_residual'], 3)} "
                     f"points, and the three coefficients differ from the stated ones by "
                     f"{_sci(off[0])}, {_sci(off[1])} and {_sci(off[2])} in size. The files of "
                     f"that date agree less closely with each other. Why is not known.")
    w(sentence)
    w("")
    new = c["dates_from_new_signals"]
    _require(c["p5_holds_on"] == new and len(new) >= 1, "prediction P5 holds on every board from 2026-12-17 on")
    before = [d for d in dates if d < stage_c.NEW_SIGNALS_FROM]
    unused = sorted(set(c["files"]) - {config for config, _, _ in stage_c.BOARDS.values()})
    _require(unused == ["agent_bash_recovery_steps"] and c["files"][unused[0]]["dates"][-1] < dates[0],
             "only the bash recovery history ends before the first index date and enters no formula")
    w(f"Up to {before[-1]} the count of four in the table takes bash reliability as the one tool "
      f"signal. The files support that: on the {len(before)} dates of the table up to {before[-1]} "
      f"the Tool Use index is 1000 × raw bash reliability plus one number, to within {TINY} "
      f"(below). The only file outside the formulas is `{unused[0]}`. Its last board is dated "
      f"{c['files'][unused[0]]['dates'][-1]}. {POST[0].upper() + POST[1:]} says that the Tool Use "
      f"Index is now a weighted combination of six new signals. The count of "
      f"nine from 2026-12-17 on in the table is taken from that post and the paper; it is not "
      f"measured from the files. The fitted coefficients match the stated ones on the dates of "
      f"both periods, {inexact[0] if inexact else 'none'} excepted. Prediction P5 (coefficients "
      f"within 0.001, 0.001 and 1 of the stated values, residuals under 0.5) holds on all "
      f"{len(new)} boards from 2026-12-17 on; {len([d for d in new if d in exact])} of them "
      f"also match to within {TINY}.")
    w("")

    w("**The Task Outcome index against its two signals.** Equal weights imply 500 × raw task "
      "completion + 500 × raw user satisfaction + one constant.")
    w("")
    w("| Date | Models | Raw task completion | Raw user satisfaction | Constant | Largest residual |")
    w("|---|---:|---:|---:|---:|---:|")
    for date in dates:
        f = c["c2"][date]
        w(f"| {date} | {f['models']} | {_d(f['coefficients']['raw_tc'], 3)} | "
          f"{_d(f['coefficients']['raw_us'], 3)} | {_d(f['constant'], 3)} | "
          f"{_residual(f['largest_residual'])} |")
    w("")

    raw_exact = c["raw_headline_exact_dates"]
    series = {s["date"]: s for s in c["c3"]["series"]}
    old = [d for d in dates if not c["offsets"][d]["raw_headline_is_this_date"]]
    _require(len(raw_exact) >= 10 and all(d in exact for d in raw_exact),
             "the index is 1000 x the raw headline score plus one number on the exact dates from 2026-12-02")
    parts_ok = all(
        max(abs(float(c["offsets"][d]["raw_headline_on_parts"]["coefficients"][k]) - 1 / 3.5)
            for k in ("raw_tc", "raw_us", "raw_st")) < 1e-9
        and abs(float(c["offsets"][d]["raw_headline_on_parts"]["coefficients"]["tool_use"]) * 1000 - 0.5 / 3.5) < 1e-9
        and float(c["offsets"][d]["raw_headline_on_parts"]["largest_residual"]) < 1e-9
        for d in raw_exact)
    _require(parts_ok, "the raw headline score is the stated weighted mean of the raw scores")
    bash = [d for d in dates if "tool_use_on_raw_bash" in c["offsets"][d]]
    _require(all(abs(float(c["offsets"][d]["tool_use_on_raw_bash"]["coefficients"]["raw_bash"]) - 1000) < EQUAL
                 and float(c["offsets"][d]["tool_use_on_raw_bash"]["largest_residual"]) < EQUAL for d in bash),
             "the Tool Use index is 1000 x raw bash reliability plus one number while that was the tool signal")
    two_ways = [d for d in raw_exact if d in bash]
    _require(len(two_ways) >= 5 and all(
        abs(float(series[d]["offset_tool_use"]) - float(series[d]["offset_tool_use_from_headline"])) < EQUAL
        for d in two_ways), "the two ways of getting the offset of Tool Use agree")
    _require(bash == [d for d in dates if d < stage_c.NEW_SIGNALS_FROM],
             "the files hold a raw tool score exactly on the dates before the change of the tool signals")
    w("**One offset per board.** An analysis added after the tests were fixed. From "
      f"{raw_exact[0]} the audit uses `agent.score` as the raw headline score. In November it "
      f"matches a combination of five signals, as shown below. Three things hold to within {TINY} on every "
      f"date named. On the {len(raw_exact)} matching dates from {raw_exact[0]} on, the index is "
      "1000 × the raw headline score plus one number. On the same dates the raw headline score "
      "is (raw task completion + raw user satisfaction + raw steerability) / 3.5 + the Tool Use "
      f"index / 7000 + one number. And on the {len(bash)} dates to {bash[-1]} the Tool Use index "
      f"is 1000 × raw bash reliability plus one number. On the {len(two_ways)} dates where the "
      "last two both hold, they give the raw headline score as (raw task completion + raw user "
      "satisfaction + raw steerability + 0.5 × raw bash reliability) / 3.5 with nothing added. "
      "With the table above for Task Outcome, each of the three published indexes is then 1000 × "
      "a weighted mean of raw scores plus a number of its own, called its offset here. An offset "
      "is a fitted number. The files do not say how it comes about.")
    w("")
    w("| Date | Offset of the index | Offset of Task Outcome | Offset of Tool Use | Offset of Tool Use taken from | 3.5 × constant of the first table |")
    w("|---|---:|---:|---:|---|---:|")
    for date in dates:
        s = series[date]
        basis = "raw bash reliability" if date in bash else "raw headline score (implied)"
        if date in inexact:
            basis += "; this row is approximate"
        w(f"| {date} | {_dash(s['offset_index'])} | {_d(s['offset_task_outcome'])} | "
          f"{_dash(s['offset_tool_use'])} | {basis} | {_d(s['steerability_level_implied'])} |")
    w("")
    w(f"To {bash[-1]} the offset of Tool Use is read off the raw bash reliability score. From "
      f"{stage_c.NEW_SIGNALS_FROM} on the files hold no raw tool score, and the offset is the one "
      f"that the raw headline score implies: −7000 × the number left over in the second relation "
      f"above, on the assumption that the raw headline score is still the weighted mean of raw "
      f"scores with nothing added. On the {len(two_ways)} dates where both ways are open they "
      f"give the same number.")
    if inexact:
        odd = inexact[0]
        w("")
        w(f"The row of {odd} is approximate. Its fits do not match: the largest residual is "
          f"{_d(c['c2'][odd]['largest_residual'], 3)} points for Task Outcome on its two raw "
          f"scores, with fitted coefficients of "
          f"{_d(c['c2'][odd]['coefficients']['raw_tc'], 3)} and "
          f"{_d(c['c2'][odd]['coefficients']['raw_us'], 3)}, and "
          f"{_d(c['offsets'][odd]['index_on_raw_headline']['largest_residual'], 3)} points for "
          f"the index on the raw headline score. Its first two numbers are intercepts of fitted "
          f"lines and its third is −7000 × an intercept, as said above; they are not offsets "
          f"that hold for every model of that date.")
    w("")
    spread = _spread(c)
    widest = max(spread, key=spread.get)
    near = _closest(c)
    _require(min(spread.values()) > 0.5, "the three offsets differ on every date")
    steps = [s for s in c["c3"]["steps"] if s["offset_index"] is not None and s["offset_tool_use"] is not None
             and s["from"] in exact and s["to"] in exact]
    apart = max(steps, key=lambda s: max(float(s[k]) for k in ("offset_index", "offset_task_outcome", "offset_tool_use"))
                - min(float(s[k]) for k in ("offset_index", "offset_task_outcome", "offset_tool_use")))
    w(f"On the {len(raw_exact)} dates where all three come from matching fits, the highest of "
      f"the three offsets is {_d(min(spread.values()), 1)} to {_d(max(spread.values()), 1)} "
      f"points above the lowest of the same date (most on {widest}). Two of the three can be "
      f"close: on {near[0]} the offsets of {near[1]} and {near[2]} differ by {_d(near[3])}. "
      f"They also change by different amounts between the same two dates: from {apart['from']} "
      f"to {apart['to']} the offset of the index changes by {_signed(apart['offset_index'])}, "
      f"that of Task Outcome by {_signed(apart['offset_task_outcome'])} and that of Tool Use by "
      f"{_signed(apart['offset_tool_use'])}. The last column takes 3.5 times the intercept "
      f"of the first fit (C1), with all slopes fitted. On matching dates it gives the level "
      f"a steering index would need for the headline index to be the stated weighted mean "
      f"of three index-scale blocks. No steering index is among the files read here. "
      f"On {len(old)} dates "
      f"({', '.join(old)}) a straight line from the `score` column of file `agent` to the index "
      f"leaves largest residuals of about "
      f"{' and '.join(_d(c['offsets'][d]['index_on_raw_headline']['largest_residual'], 0) for d in old)} "
      f"points, so the offset table leaves those two cells blank.")
    w("")
    change = next(s for s in c["c3"]["steps"] if s["to"] == stage_c.NEW_SIGNALS_FROM)
    after = [d for d in dates if d > stage_c.NEW_SIGNALS_FROM and d in exact]
    w(f"At the change of the tool signals ({change['from']} to {change['to']}) the constant of "
      f"the first table steps by {_signed(change['constant_c1'])} and the offset of Tool Use by "
      f"{_signed(change['offset_tool_use'])}. That step goes from an offset read off a raw tool "
      f"score to an implied one, and to the date whose fits do not match, so it is approximate. "
      f"{POST[0].upper() + POST[1:]} says: “The contribution of the Tool Use Index to the "
      f"aggregate Agent Arena Index has not changed.” The fitted coefficient of the Tool Use "
      f"index is {_d(stage_c.STATED['tool_use'], 6)} on the dates before the change and on the "
      f"{len(after)} dates from {after[0]} on, and "
      f"{_d(c['c1'][stage_c.NEW_SIGNALS_FROM]['coefficients']['tool_use'], 6)} on "
      f"{stage_c.NEW_SIGNALS_FROM}. As far as the weight of the tool group goes, the files are "
      f"consistent with that sentence. They do not show how the boards are produced.")
    w("")
    out.extend(_board_diagnostics(c))

    c4 = c["c4"]
    st = c4["stats"]
    fixed = c["post_hoc"]["december_17"]["index_on_blocks"]["mean"]
    fitted = c["c1"][c4["date"]]["constant"]
    w(f"**The steering level on {c4['date']}.** The last column of the offsets table "
      f"uses the same convention throughout. The fitted C1 intercept is {_d(fitted, 6)}, "
      f"giving a hypothetical steering level of {_d(stage_c.W * fitted)}. Fixing the slopes "
      f"at the stated values and fitting only an intercept would use the mean of the first "
      f"row’s differences, {_d(fixed, 6)}, giving {_d(stage_c.W * fixed)} instead. Neither "
      f"level was observed.")
    w("")
    w(f"**The 20 printed models against the boards of {c4['date']}.** The paper gives its "
      f"findings as of {c4['print_date']} (p. 10); Figure 10 carries no date of its own. The "
      f"files hold no board for that date, so this comparison uses the boards of the next day, "
      f"which is also the date whose files do not match each other. It is exploratory: a lead "
      f"and not a result, and it cannot locate the source of the gap. For each printed column "
      f"the table gives the printed score minus 1000 × the raw score of {c4['date']}. For the "
      f"tools, the printed score is the Table 4 mean of the six printed tool columns, and 1000 × "
      f"the raw score is implied. The calculation subtracts the fitted offset "
      f"({_d(c4['board_offsets']['tool_use'])} in the table of three indexes) from the Tool Use "
      f"index of {c4['date']} because the files hold no raw tool score for that date. It uses "
      f"the fit over all models, including MiniMax-M4.")
    w("")
    w("| Row | Model | Index | Task completion | User satisfaction | Steerability | Tools (implied) |")
    w("|---:|---|---:|---:|---:|---:|---:|")
    for i, r in enumerate(c4["rows"], start=1):
        w(f"| {i} | {r['model']} | {_d(r['index_print_minus_1000_raw'], 1)} | "
          f"{_d(r['tc_print_minus_1000_raw'], 1)} | {_d(r['us_print_minus_1000_raw'], 1)} | "
          f"{_d(r['st_print_minus_1000_raw'], 1)} | {_d(r['tools_print_minus_1000_raw'], 1)} |")
    keys = ("index_print_minus_1000_raw", "tc_print_minus_1000_raw", "us_print_minus_1000_raw",
            "st_print_minus_1000_raw", "tools_print_minus_1000_raw")
    w("| | **Mean** | " + " | ".join(f"**{_d(st[k]['mean'], 2)}**" for k in keys) + " |")
    w("| | Standard deviation | " + " | ".join(_d(st[k]["sd"], 2) for k in keys) + " |")
    w("| | Standard deviation ÷ √20 | " + " | ".join(_d(st[k]["se"], 2) for k in keys) + " |")
    w("")
    lv = c4["levels"]
    _require(_d(c4["index_level_minus_weighted"]) == _d(c4["mean_gap"]),
             "the level of the index minus the weighted level of the signals is the mean gap")
    _require(float(lv["index"]) > float(c4["weighted_level_of_signals"]) + 1,
             "the level of the printed index is above the weighted level of the printed signals")
    single = [float(r[k]) for r in c4["rows"] for k in keys]
    w(f"The means of the five columns run from {_d(min(float(x) for x in lv.values()), 1)} "
      f"to {_d(max(float(x) for x in lv.values()), 1)}, and the single values from "
      f"{_d(min(single), 1)} to {_d(max(single), 1)}. The implied tool score is made from the "
      f"raw headline score, so 1000 × the raw headline score of {c4['date']} is the stated "
      f"weighted mean of 1000 × the three raw scores and that implied tool score, up to the "
      f"misfit of the files of that date. If the printed index were likewise the weighted mean "
      f"of the printed scores, the mean of the index column would be the weighted mean of the "
      f"other four column means, {_d(c4['weighted_level_of_signals'])}, up to that misfit. It is "
      f"{_d(lv['index'])}. The difference of the unrounded means is about "
      f"{_d(c4['index_level_minus_weighted'], 4)} points. The mean gap of §3 is about "
      f"{_d(c4['mean_gap'], 4)}. Both round to {_d(c4['mean_gap'])}; they agree largely by "
      f"construction. These are means over 20 "
      f"selected models, set against the scores of another day. The two rows under the means "
      f"describe the 20 values; they are not the errors of an estimate.")
    w("")
    tb = st["tool_block"]
    _require(float(tb["mean"]) < 5 and tb["sd"] <= 5 and float(c4["tool_block_needed_for_whole_gap"]) > 3 * float(tb["mean"]),
             "prediction P6 holds")
    need, gap_mean = Fraction(c4["tool_block_needed_for_whole_gap"]), Fraction(c4["mean_gap"])
    _require(need == 7 * gap_mean and (need * 10 ** 4).denominator == 1,
             "seven times the mean gap is the stored value and has four decimals")
    w(f"The Tool Use index of {c4['date']} minus the Table 4 mean of the printed tool columns is "
      f"{_d(tb['mean'])} on average over the 20 models (standard deviation {_d(tb['sd'])}; from "
      f"{_d(tb['min'])} to {_d(tb['max'])}), so it is not the same for every model. Prediction "
      f"P6 named two thresholds, a mean under 5 and a standard deviation not above 5, and both "
      f"are met. If the whole mean gap of §3 were put down to the tool group alone, with "
      f"everything else as stated, this mean would have to be 7 × the mean gap, about "
      f"{_d(need, 1)} points (7 × {gap_mean.numerator}/{gap_mean.denominator} = "
      f"{_d(need, 4)}); that is arithmetic on the mean gap and "
      f"not a requirement on the board of the next day. The steerability column of the table "
      f"above (the printed score minus 1000 × the raw score of {c4['date']}) averages "
      f"{_d(st['steerability_block']['mean'])} points below the hypothetical level in "
      f"the last column of the offsets table for {c4['date']} (standard deviation "
      f"{_d(st['steerability_block']['sd'])}). The printed ± of the index differs from half the "
      f"width of the published interval of {c4['date']} by up to "
      f"{_up(c4['half_width_largest_difference'], 2)}.")
    w("")
    w(f"In `results/stage_c.json`, `c4.rows` gives two differences for the {len(c4['rows'])} "
      f"printed models. The field `c1_residual` is the published index minus the prediction "
      f"using all three fitted slopes and the fitted intercept (mean "
      f"{_signed(st['c1_residual']['mean'], 6)} points). The field `decomposition_remainder` "
      f"uses the stated slopes and the same fitted intercept (mean "
      f"{_signed(st['decomposition_remainder']['mean'], 6)} points). Only the latter enters "
      f"`share_of_gap`, where it makes the contributions sum to the mean gap.")
    w("")

    att = c["c5"]
    _require(not att["captured"], "no same-day capture was made")
    w(f"**The same-day check could not be made.** The pre-registration allowed one attempt to "
      f"find public leaderboard pages that show per-signal index scores as Figure 10 does. On "
      f"{att['date']} four addresses ({', '.join('`' + x + '`' for x in att['addresses'])}) "
      f"answered with HTTP 403 and a check for automated visitors, both to a plain request and "
      f"in a browser. The check was not worked around, and no page was captured. A saved copy "
      f"of a leaderboard page that shows the index and the nine signal scores for the same "
      f"board, category and models as a board in the dataset would allow this check, as far as "
      f"the precision of the page goes.")
    w("")
    moves = [abs(float(x["mean_change_of_anchors"])) for x in c["anchors"] if x["to"] != stage_c.NEW_SIGNALS_FROM]
    at_change = [abs(float(x["mean_change_of_anchors"])) for x in c["anchors"] if x["to"] == stage_c.NEW_SIGNALS_FROM]
    w(f"**Does a board keep the mean of its anchors?** Added after the tests were fixed. §3.2 "
      f"and the released code keep the mean score of the anchors from one computation to the "
      f"next. Which models were the anchors is not in the files read here. As a stand-in, the "
      f"code's rule (models on both boards with at least the median number of sessions on each; "
      f"the paper says above the median) was applied to the published session counts. The mean "
      f"score of those models changes, in size, by {_d(min(moves), 3)} to {_d(max(moves), 2)} "
      f"points between two consecutive boards of the index, of Task Outcome and of Tool Use, "
      f"and by {_d(min(at_change), 1)} to {_d(max(at_change), 1)} at the change of the tool "
      f"signals. It is small and not zero. The published boards neither confirm nor contradict "
      f"the rule: the stand-in need not be the anchor set that was used, and computations may "
      f"happen between publish dates.")
    w("")
    return out


def verdict(a: dict, b: dict, c: dict, n_rows: int) -> list[str]:
    out: list[str] = []
    w = out.append
    a3, a7 = a["a3"], a["a7"]
    exact = c["exact_dates"]
    raw_exact = c["raw_headline_exact_dates"]
    c4 = c["c4"]
    spread = _spread(c)
    tb = c4["stats"]["tool_block"]
    w("## 10. The three readings of the gap")
    w("")
    w("Under the pre-registration, ruling out a reading for a particular board requires a "
      f"fit to the full-precision values on that date that matches to within {TINY} (§9). "
      "No such board was available for the date the paper names. The whole-number labels "
      "of Figure 10 alone permit all three explanations. The separate check of the plotted "
      "positions in Figure 8 depends on assumptions about drawing accuracy and about how "
      "the signals were rounded (§4.1).")
    w("")
    w(f"**Other weights.** For the boards of the {len(exact)} matching dates, the fitted "
      f"coefficients of the three main signals and of the tool group as a whole equal those "
      f"implied by the weights 1, 1, 1 and 0.5 out of 3.5, to within {TINY}. Other weights for "
      f"these four are ruled out for those boards in the sense fixed above, which is to within "
      f"{TINY} in the fitted coefficients and no finer. The six weights "
      f"inside the Tool Use index could not be checked on the boards, because the six tool "
      f"signals do not appear one by one in the files read. For the whole-number labels alone, "
      f"rounding of Table 4 cannot close the gap (§4), and tool weights that could are far "
      f"from Table 4. One day "
      f"apart, the mean difference of the tool group times its share "
      f"({_d(tb['mean'])} × 0.5 / 3.5) is {_d(c4['share_of_gap']['tool_block'])} of the "
      f"{_d(c4['mean_gap'])} points. That is an average across two dates, not a measurement of "
      f"the tool group's part in the gap.")
    w("")
    w(f"**A scale factor.** For the boards of the {len(exact)} matching dates, the same fits "
      f"leave no scale factor between the index and its published groups, to within {TINY}. "
      f"On {len(raw_exact)} of those dates ({raw_exact[0]} to {raw_exact[-1]}) the index is "
      f"also 1000 × the raw headline score plus one number. §3.2 of the paper writes a "
      f"per-signal score as 1000/σ × (an estimated effect plus an offset). If the stored raw "
      f"scores are those effects divided by σ, the index and the weighted mean of the "
      f"per-signal scores are on one scale on those boards and differ by a constant only. That "
      f"“if” is an assumption about the files. The whole-number labels allow fits with or "
      f"without a scale factor (§4).")
    w("")
    w(f"**A level constant.** The planned test needs the index and its per-signal scores "
      f"on the same day (§9). For the whole-number labels alone, a common addition between "
      f"{_d(a3['low'])} and {_d(a3['high'])} passes the test for all "
      f"{n_rows} rows. On the published boards each of the three published indexes has a "
      f"fitted offset of its own, and on the {len(raw_exact)} dates where all three come from "
      f"matching fits the highest is {_d(min(spread.values()), 1)} to "
      f"{_d(max(spread.values()), 1)} points above the lowest. §3.2 of the paper describes an "
      f"offset for each signal, set from that signal's anchor set, and describes none for the "
      f"index. The released program adds none to the index (§8). The offsets of three combined "
      f"indexes do not measure the levels of nine signal scores. The checks cannot establish "
      f"the offsets on the day of Figure 10. Only the maintainers can confirm how the level of "
      f"the printed index was set.")
    w("")
    w("**The seven predictions.**")
    w("")
    w("| # | Prediction | Seen before? | Outcome |")
    w("|---|---|---|---|")
    rel = b["release"]
    new = c["dates_from_new_signals"]
    w(f"| P1 | No printed row fits the stated weighted average; one constant in 2.15 to 3.00 fits "
      f"all 20 | yes | Holds: {len(a['a1']['fits'])} of {n_rows} rows fit; the constant's range is "
      f"{_d(a3['low'])} to {_d(a3['high'])} |")
    w(f"| P2 | The Alignment Index fits in all 20 rows | yes | Holds: {len(a7['fits'])} of "
      f"{len(a7['rows'])} within 1 |")
    w("| P3 | Rounding of the printed tool weights cannot remove the gap | yes | Holds: no "
      "solution within ±0.0005 or ±0.005 |")
    w(f"| P4 | The released code returns an index equal to the weighted mean of its signal scores "
      f"| the code had been read, not run | Holds: largest difference "
      f"{_sci(rel['largest_difference'])} over {rel['entries_in_index']} models |")
    w(f"| P5 | On every board from 2026-12-17 on, the block coefficients are the stated ones "
      f"within tolerance | the board of 12-17 only | Holds on {len(c['p5_holds_on'])} of "
      f"{len(new)} boards; matching to within {TINY} on {len([d for d in new if d in exact])} |")
    w(f"| P6 | The Tool Use index differs from the Table 4 mean of the printed tool signals by a "
      f"small constant | yes | Its two thresholds are met one day apart: mean {_d(tb['mean'])} "
      f"(under 5), standard deviation {_d(tb['sd'])} (not above 5). The difference is not the "
      f"same for every model: {_d(tb['min'])} to {_d(tb['max'])} |")
    w("| P7 | The gap is a level constant, the same for every model on a given board | no | Not "
      "tested: the same-day check could not be made (§9) |")
    w("")
    return out


def departures() -> list[str]:
    return [
        "- **Stage B: the notebook's helper file was not imported.** It needs plotting packages "
        "that are not among the package's requirements. Its data steps were repeated in "
        "`src/stage_b.py`, with the lines they come from.",
        "- **Stage B: the sessions were not downloaded whole.** The notebook reads three columns "
        "of the session files. Those three columns were read from the eight files by range "
        "requests and stored as one local file; the manifest holds the hash of that local file.",
        "- **Stage B: two checks were added.** A second computation with a previous one handed "
        "in, and a second missing-signal example that goes through the fit itself, on "
        "made-up observations.",
        "- **Stage B: the notebook had been read before the run.** While the downloads were "
        "sized, the text of the notebook and of its helper was read, including the comment that "
        "production keeps a level from earlier computations.",
        "- **Stage C: the least-squares fits are solved in rational arithmetic.** The "
        "pre-registration says ordinary least squares. The same estimator is solved in rational "
        "arithmetic, so that a rebuild gives the same digits. The fit of 2026-12-17 still does "
        "not match.",
        "- **Stage C additions to the initial analysis.** The offsets of the three published indexes "
        "against the raw scores, the look at the dataset's commit history for a board of "
        "2026-12-16, and the anchors' mean between consecutive boards.",
        "- **Stage C checks added after review.** To examine the discrepancies in §9, the "
        "audit compared four and five signals on the November boards and checked model by model "
        "which offsets differ at the stated slopes on 2026-12-17. All original fits retain "
        "every matched model. The revised C4 data distinguish the remainder of the gap "
        "calculation (formerly called `fit_residual`) from the residual of the fitted C1 "
        "equation.",
        "- **Stage C: more boards than planned.** The plan saw the boards to 2026-12-17. The "
        "revision stored here runs to 2026-12-23, and P5 was assessed on all five boards from "
        "2026-12-17 on.",
        "- **Stage C: no same-day capture.** The one attempt met a check for automated visitors "
        "and was stopped there.",
        "- **What would explain a level constant.** The pre-registration asked for a statement "
        "about separate anchoring if a level constant were the sole remaining explanation. "
        "Several readings are still possible. The checks do not establish that the published "
        "boards were anchored separately.",
    ]


def closing(a: dict, b: dict, c: dict) -> list[str]:
    exact = c["exact_dates"]
    raw_exact = c["raw_headline_exact_dates"]
    spread = _spread(c)
    return [
        f"- For a model that has all nine signal scores, the released program returns an index "
        f"equal to the weighted mean of those scores before any rounding for display, with the "
        f"weights of Table 4 (on the public sample, where every model has all nine, the largest "
        f"difference is {_sci(b['release']['largest_difference'])} points). How the published "
        f"boards were computed was not observed.",
        f"- On {len(exact)} of {len(c['dates'])} published board dates the index follows its "
        f"published groups with the stated weights of the three main signals and of the tool "
        f"group, to within {TINY}. Other weights for these and a scale factor are ruled out for "
        f"those boards to within {TINY} in the fitted coefficients and no finer; they are not "
        f"ruled out for the board of {c['inexact_dates'][0]} or for the day of Figure 10.",
        f"- Each of the three published indexes has a fitted offset of its own. On the "
        f"{len(raw_exact)} dates where all three come from matching fits, the highest is "
        f"{_d(min(spread.values()), 1)} to {_d(max(spread.values()), 1)} points above the "
        f"lowest. This does not show how the level of the printed index was set.",
        "- Two checks were unavailable. The board files omit the six individual tool signals, "
        "so their weights could not be verified there. The public pages presented a check for "
        "automated visitors, preventing a comparison of the index and its signal scores on "
        "the same board. The cause of the Figure 10 gap remains open.",
    ]
