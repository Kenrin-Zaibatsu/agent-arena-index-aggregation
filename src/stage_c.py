"""Stage C: the published boards of `lmarena-ai/leaderboard-dataset`.

The ten `agent*` files (split `full`) are read at one recorded revision. Each
file is checked against `external/MANIFEST.tsv`, and that list against its pin
in `source.py`, before a number is used. Every fit is least squares in
rational arithmetic on the published numbers, so a rebuild gives the same
digits on any machine.

Which file holds which board is not taken from its name. The authors' own
helper identifies the file of the headline index
(`examples/example_utils.py:632`). The other assignments are choices of this
audit, checked by the fits below. The choice does not make a fit exact: each
fit records in `exact` whether it matched, and exchanging the two equally
weighted raw scores of Task Outcome would fit as well.
"""
from __future__ import annotations

import math
from fractions import Fraction
from statistics import median

import pandas as pd

import keyed
import source

REVISION = "3d1ce1904b8452159035df739af7ec47b849c77b"
FOLDER = source.ROOT / "external" / "leaderboard-dataset" / REVISION

# name here -> (configuration, value column, keep only category "overall")
BOARDS = {
    "index": ("agent_capability", "index_score", True),
    "task_outcome": ("agent_task_outcome", "index_score", True),
    "tool_use": ("agent_tool_efficiency", "index_score", True),
    "raw_headline": ("agent", "score", False),
    "raw_tc": ("agent_task_outcome_explicit", "score", False),
    "raw_us": ("agent_praise_complaint", "score", False),
    "raw_st": ("agent_steerability", "score", False),
    "raw_bash": ("agent_bash_reliability", "score", False),
    "raw_hallucination": ("agent_tool_hallucination", "score", False),
}
ALL_CONFIGS = (
    "agent", "agent_bash_recovery_steps", "agent_bash_reliability", "agent_capability",
    "agent_praise_complaint", "agent_steerability", "agent_task_outcome",
    "agent_task_outcome_explicit", "agent_tool_efficiency", "agent_tool_hallucination",
)

W = Fraction(7, 2)                       # the nine weights add to 3.5
STATED = {"task_outcome": Fraction(2) / W, "tool_use": Fraction(1, 2) / W, "raw_st": Fraction(1000) / W}
NEW_SIGNALS_FROM = "2026-12-17"          # the six tool signals replace bash reliability
RAW_HEADLINE_FROM = "2026-12-02"         # agent.score includes tool hallucination on the two earlier dates
PRINT_DATE = "2026-12-16"                # findings as of this date on p. 10; Figure 10 itself has no date
# What was read on 2026-12-24 and cannot be recomputed from the stored files.
COMMIT_HISTORY = {
    "read_on": "2026-12-24",
    "board_of_2026_12_15_committed": "2026-12-16 04:04 to 04:05 UTC",
    "next_agent_commit": "2026-12-18 04:02 to 04:05 UTC, the board of 2026-12-17",
    "board_dated_2026_12_16": False,
}
C5_ATTEMPT = {
    "date": "2026-12-24",
    "addresses": ("arena.ai/leaderboard", "arena.ai/leaderboard/agent",
                  "arena.ai/leaderboard/agent/capability", "arena.ai/leaderboard/agent/tool-use"),
    "answer": "HTTP 403 with a check for automated visitors, to a plain request and in a browser",
    "captured": False,
}
COMPARE_DATE = "2026-12-17"
EXACT = Fraction(1, 10**6)               # a fit is called exact below this residual, in index points
P5 = {"task_outcome": Fraction(1, 1000), "tool_use": Fraction(1, 1000), "raw_st": Fraction(1),
      "residual": Fraction(1, 2)}


class StageCError(RuntimeError):
    """A board file is not the recorded file, or a board is not shaped as expected."""


def manifest() -> dict[str, tuple[int, str]]:
    path = source.EXTERNAL_MANIFEST
    if not path.is_file():
        raise StageCError(f"missing: {path}")
    if source.sha256(path) != source.EXTERNAL_MANIFEST_SHA256:
        raise StageCError("external/MANIFEST.tsv is not the pinned list")
    listed = {}
    for line in path.read_text(encoding="utf-8").splitlines()[1:]:
        name, size, digest, _ = line.split("\t")
        listed[name] = (int(size), digest)
    return listed


def load(folder=None) -> dict:
    """Every board by date: `values[name][date][model]` and the session counts beside them."""
    folder = FOLDER if folder is None else folder
    listed = manifest()
    frames = {}
    for config in ALL_CONFIGS:
        path = folder / config / "full-00000-of-00001.parquet"
        key = f"external/leaderboard-dataset/{REVISION}/{config}/full-00000-of-00001.parquet"
        if key not in listed:
            raise StageCError(f"not in the manifest: {key}")
        if not path.is_file() or (path.stat().st_size, source.sha256(path)) != listed[key]:
            raise StageCError(f"not the file of the manifest: {key}")
        frames[config] = pd.read_parquet(path)
    values: dict[str, dict[str, dict[str, Fraction]]] = {}
    sessions: dict[str, dict[str, dict[str, int]]] = {}
    half: dict[str, dict[str, Fraction]] = {}
    # Only the publish dates of the index board are read. The signal files go back to June 2026.
    index_dates = set(frames[BOARDS["index"][0]]["leaderboard_publish_date"].astype(str))
    for name, (config, column, overall) in BOARDS.items():
        frame = frames[config]
        if overall:
            frame = frame[frame["category"] == "overall"]
        values[name], sessions[name] = {}, {}
        for date, rows in frame.groupby(frame["leaderboard_publish_date"].astype(str)):
            if date not in index_dates:
                continue
            if not rows["model_name"].is_unique:
                raise StageCError(f"{config} {date}: a model is listed twice")
            if rows[column].isna().any():
                raise StageCError(f"{config} {date}: a score is missing")
            values[name][date] = {m: Fraction(float(v)) for m, v in zip(rows["model_name"], rows[column])}
            sessions[name][date] = {m: (None if pd.isna(n) else int(n))
                                    for m, n in zip(rows["model_name"], rows["session_count"])}
            if name == "index":
                half[date] = {m: (Fraction(float(u)) - Fraction(float(l))) / 2 for m, l, u in zip(
                    rows["model_name"], rows["index_score_ci_lower"], rows["index_score_ci_upper"])}
    files = {config: {"rows": int(len(frames[config])),
                      "dates": sorted(frames[config]["leaderboard_publish_date"].astype(str).unique()),
                      "columns": list(frames[config].columns)} for config in ALL_CONFIGS}
    return {"values": values, "sessions": sessions, "half_width": half, "files": files}


def solve(matrix: list[list[Fraction]], right: list[Fraction]) -> list[Fraction]:
    """Gaussian elimination in rational arithmetic."""
    n = len(right)
    rows = [list(matrix[i]) + [right[i]] for i in range(n)]
    for col in range(n):
        pivot = next((r for r in range(col, n) if rows[r][col] != 0), None)
        if pivot is None:
            raise StageCError("the columns of a fit are linearly dependent")
        rows[col], rows[pivot] = rows[pivot], rows[col]
        for r in range(n):
            if r != col and rows[r][col] != 0:
                factor = rows[r][col] / rows[col][col]
                rows[r] = [a - factor * b for a, b in zip(rows[r], rows[col])]
    return [rows[i][n] / rows[i][i] for i in range(n)]


def fit(target: dict[str, Fraction], columns: dict[str, dict[str, Fraction]]) -> dict:
    """Least squares of `target` on the columns and a constant, over the models all of them list."""
    models = sorted(set(target).intersection(*columns.values()))
    names = list(columns)
    if len(models) <= len(names) + 1:
        raise StageCError("too few models for a fit")
    design = [[columns[name][m] for name in names] + [Fraction(1)] for m in models]
    k = len(names) + 1
    gram = [[sum(row[i] * row[j] for row in design) for j in range(k)] for i in range(k)]
    moment = [sum(row[i] * target[m] for row, m in zip(design, models)) for i in range(k)]
    beta = solve(gram, moment)
    residual = {m: target[m] - sum(b * x for b, x in zip(beta, row)) for row, m in zip(design, models)}
    return {
        "models": len(models),
        "coefficients": dict(zip(names, beta[:-1])),
        "constant": beta[-1],
        "largest_residual": max(abs(r) for r in residual.values()),
        "residual": residual,
    }


def _public(result: dict) -> dict:
    return {key: value for key, value in result.items() if key != "residual"}


def c1(boards: dict, date: str) -> dict:
    """The index on the Task Outcome index, the Tool Use index and raw steerability."""
    v = boards["values"]
    result = fit(v["index"][date], {name: v[name][date] for name in ("task_outcome", "tool_use", "raw_st")})
    off = {name: abs(result["coefficients"][name] - STATED[name]) for name in STATED}
    return {
        **_public(result),
        "signals": "nine" if date >= NEW_SIGNALS_FROM else "four",
        "listed": {name: len(v[name][date]) for name in ("index", "task_outcome", "tool_use", "raw_st")},
        "off_stated": off,
        "exact": result["largest_residual"] < EXACT and all(o < EXACT for o in off.values()),
        "within_p5": all(off[name] <= P5[name] for name in STATED) and result["largest_residual"] < P5["residual"],
    }


def c2(boards: dict, date: str) -> dict:
    """The Task Outcome index on raw task completion and raw user satisfaction."""
    v = boards["values"]
    result = fit(v["task_outcome"][date], {name: v[name][date] for name in ("raw_tc", "raw_us")})
    off = {name: abs(result["coefficients"][name] - 500) for name in ("raw_tc", "raw_us")}
    return {**_public(result), "off_stated": off,
            "exact": result["largest_residual"] < EXACT and all(o < EXACT for o in off.values())}


def offsets(boards: dict, date: str) -> dict:
    """Added after freezing: each published index against the raw scores behind it.

    index = slope x raw headline + offset; raw headline on the three raw main signals and the Tool
    Use index; and, while bash reliability was the tool signal, the Tool Use index on its raw score.
    """
    v = boards["values"]
    headline = fit(v["index"][date], {"raw_headline": v["raw_headline"][date]})
    parts = fit(v["raw_headline"][date], {name: v[name][date] for name in ("raw_tc", "raw_us", "raw_st", "tool_use")})
    out = {
        "index_on_raw_headline": _public(headline),
        "raw_headline_on_parts": _public(parts),
        "raw_headline_is_this_date": date >= RAW_HEADLINE_FROM,
    }
    if date in v["raw_bash"]:
        out["tool_use_on_raw_bash"] = _public(fit(v["tool_use"][date], {"raw_bash": v["raw_bash"][date]}))
    return out


def november_comparison(boards: dict, date: str) -> dict:
    """Post hoc check of two different combinations on every shared model of a November board."""
    v = boards["values"]
    names = ("index", "raw_headline", "raw_tc", "raw_us", "raw_st", "raw_bash", "raw_hallucination")
    index, agent, tc, us, st, bash, hallucination = (v[name][date] for name in names)
    models = sorted(set(index).intersection(agent, tc, us, st, bash, hallucination))
    if not models:
        raise StageCError(f"no common models for November comparison on {date}")
    base = {m: tc[m] + us[m] + st[m] + bash[m] / 2 for m in models}
    errors = [agent[m] - (base[m] + hallucination[m]) / (W + 1) for m in models]
    shifts = [index[m] - 1000 * base[m] / W for m in models]
    return {
        "models": len(models),
        "five_signal_max_error_raw": max(map(abs, errors)),
        "four_signal_offset": sum(shifts) / len(shifts),
        "four_signal_offset_spread": max(shifts) - min(shifts),
    }


def fixed_slope_checks(boards: dict, date: str) -> dict:
    """Post hoc offsets at the stated slopes. All models stay in the original regressions."""
    v = boards["values"]
    index, task, tool, agent, tc, us, st = (v[name][date] for name in
        ("index", "task_outcome", "tool_use", "raw_headline", "raw_tc", "raw_us", "raw_st"))

    def describe(values: dict[str, Fraction]) -> dict:
        if not values:
            raise StageCError(f"no common models for a fixed-slope comparison on {date}")
        center = median(values.values())
        exceptions = {m: x for m, x in values.items() if abs(x - center) >= EXACT}
        return {"models": len(values), "median": center, "mean": sum(values.values()) / len(values),
                "exceptions": exceptions}

    return {
        "date": date,
        "index_on_blocks": describe({
            m: index[m] - (2 * task[m] + tool[m] / 2 + 1000 * st[m]) / W
            for m in sorted(set(index).intersection(task, tool, st))}),
        "task_outcome": describe({
            m: task[m] - 500 * (tc[m] + us[m]) for m in sorted(set(task).intersection(tc, us))}),
        "index_on_agent": describe({
            m: index[m] - 1000 * agent[m] for m in sorted(set(index).intersection(agent))}),
        "tool_use_implied": describe({
            m: tool[m] - 7000 * agent[m] + 2000 * (tc[m] + us[m] + st[m])
            for m in sorted(set(tool).intersection(agent, tc, us, st))}),
    }


def anchors(boards: dict, name: str, before: str, after: str) -> dict:
    """Added after freezing: the anchors of the released code's rule, and the change of their mean."""
    s0, s1 = boards["sessions"][name][before], boards["sessions"][name][after]
    v0, v1 = boards["values"][name][before], boards["values"][name][after]
    both = sorted(set(v0) & set(v1))

    def median_count(counts: dict) -> Fraction:
        ordered = sorted(counts.values())
        mid = len(ordered) // 2
        return Fraction(ordered[mid]) if len(ordered) % 2 else Fraction(ordered[mid - 1] + ordered[mid], 2)

    m0, m1 = median_count(s0), median_count(s1)
    chosen = [m for m in both if s0[m] >= m0 and s1[m] >= m1]
    change = sum(v1[m] - v0[m] for m in chosen) / len(chosen)
    return {"board": name, "from": before, "to": after, "in_both": len(both), "anchors": len(chosen),
            "mean_change_of_anchors": change}


def summary(values: list[Fraction]) -> dict:
    n = len(values)
    mean = sum(values) / n
    variance = sum((x - mean) ** 2 for x in values) / (n - 1)
    sd = math.sqrt(variance)
    return {"n": n, "mean": mean, "sd": sd, "se": sd / math.sqrt(n), "min": min(values), "max": max(values)}


def c4(boards: dict, data: dict, gaps: list[dict], fits_c1: dict, fits_c2: dict, extra: dict) -> dict:
    """The 20 printed models against the boards published one day later."""
    v = boards["values"]
    date = COMPARE_DATE
    printed = {row["model"]: row["cells"] for row in data["figure10"]}
    models = [row["model"] for row in data["figure10"]]
    missing = [m for m in models if any(m not in v[name][date] for name in
                                        ("index", "task_outcome", "tool_use", "raw_tc", "raw_us", "raw_st",
                                         "raw_headline"))]
    if missing:
        raise StageCError(f"printed models not on the boards of {date}: {', '.join(missing)}")
    tool = keyed.tool_weights()
    k = fits_c1[date]["constant"]
    c1_slopes = fits_c1[date]["coefficients"]
    gap = {r["model"]: r["g"] for r in gaps}

    def p(model: str, column: str) -> Fraction:
        return Fraction(printed[model][column][0])

    tool_mean = {m: sum(tool[s] * p(m, s) for s in keyed.TOOL_SIGNALS) / Fraction(1, 2) for m in models}
    board_offsets = {
        "index": extra[date]["index_on_raw_headline"]["constant"],
        "task_outcome": fits_c2[date]["constant"],
        "tool_use": -7000 * extra[date]["raw_headline_on_parts"]["constant"],
        "steerability_level_the_index_implies": W * k,
    }
    rows = []
    for m in models:
        d_index = p(m, keyed.INDEX_10) - v["index"][date][m]
        d_to = v["task_outcome"][date][m] - (p(m, "Task Completion") + p(m, "User Satisfaction")) / 2
        d_tu = v["tool_use"][date][m] - tool_mean[m]
        # The decomposition uses the stated weights and 3.5 times the unrestricted C1 intercept.
        # The actual C1 prediction uses the fitted slopes as well as that intercept.
        d_st = 1000 * v["raw_st"][date][m] + W * k - p(m, "Steerability")
        rebuilt = d_index + (2 * d_to + Fraction(1, 2) * d_tu + d_st) / W
        prediction = k + sum(beta * v[name][date][m] for name, beta in c1_slopes.items())
        rows.append({
            "model": m,
            "gap": gap[m],
            "index_print_minus_board": d_index,
            "task_outcome_block": d_to,
            "tool_block": d_tu,
            "steerability_block": d_st,
            "decomposition_remainder": gap[m] - rebuilt,
            "c1_residual": v["index"][date][m] - prediction,
            "tc_print_minus_1000_raw": p(m, "Task Completion") - 1000 * v["raw_tc"][date][m],
            "us_print_minus_1000_raw": p(m, "User Satisfaction") - 1000 * v["raw_us"][date][m],
            "st_print_minus_1000_raw": p(m, "Steerability") - 1000 * v["raw_st"][date][m],
            "index_print_minus_1000_raw": p(m, keyed.INDEX_10) - 1000 * v["raw_headline"][date][m],
            "tools_print_minus_1000_raw": tool_mean[m] - (v["tool_use"][date][m] - board_offsets["tool_use"]),
            "half_width_print": printed[m][keyed.INDEX_10][1],
            "half_width_board": boards["half_width"][date][m],
        })
    keys = ("gap", "index_print_minus_board", "task_outcome_block", "tool_block", "steerability_block",
            "decomposition_remainder", "c1_residual", "tc_print_minus_1000_raw", "us_print_minus_1000_raw",
            "st_print_minus_1000_raw",
            "index_print_minus_1000_raw", "tools_print_minus_1000_raw")
    stats = {key: summary([row[key] for row in rows]) for key in keys}
    mean_gap = stats["gap"]["mean"]
    share = {
        "index_print_minus_board": stats["index_print_minus_board"]["mean"],
        "task_outcome_block": 2 * stats["task_outcome_block"]["mean"] / W,
        "tool_block": Fraction(1, 2) * stats["tool_block"]["mean"] / W,
        "steerability_block": stats["steerability_block"]["mean"] / W,
        "decomposition_remainder": stats["decomposition_remainder"]["mean"],
    }
    slopes = {}
    for label, column, raw in (("Task Completion", "Task Completion", "raw_tc"),
                               ("User Satisfaction", "User Satisfaction", "raw_us"),
                               ("Steerability", "Steerability", "raw_st")):
        result = fit({m: p(m, column) for m in models}, {"raw": {m: v[raw][date][m] for m in models}})
        slopes[label] = {"slope": result["coefficients"]["raw"], "constant": result["constant"],
                         "largest_residual": result["largest_residual"]}
    needed = mean_gap * W / Fraction(1, 2)
    # The level of a printed column: its printed score minus 1000 x the raw score one day later.
    levels = {
        "index": stats["index_print_minus_1000_raw"]["mean"],
        "Task Completion": stats["tc_print_minus_1000_raw"]["mean"],
        "User Satisfaction": stats["us_print_minus_1000_raw"]["mean"],
        "Steerability": stats["st_print_minus_1000_raw"]["mean"],
        "tools": stats["tools_print_minus_1000_raw"]["mean"],
    }
    weighted = (levels["Task Completion"] + levels["User Satisfaction"] + levels["Steerability"]
                + Fraction(1, 2) * levels["tools"]) / W
    return {
        "levels": levels, "weighted_level_of_signals": weighted,
        "index_level_minus_weighted": levels["index"] - weighted,
        "date": date, "print_date": PRINT_DATE, "rows": rows, "stats": stats, "share_of_gap": share,
        "share_total": sum(share.values()), "mean_gap": mean_gap,
        "tool_block_needed_for_whole_gap": needed,
        "slopes_of_print_on_raw": slopes,
        "board_offsets": board_offsets,
        "half_width_largest_difference": max(abs(Fraction(r["half_width_print"]) - r["half_width_board"])
                                             for r in rows),
    }


def run(data: dict, a: dict) -> dict:
    boards = load()
    dates = sorted(boards["values"]["index"])
    fits_c1 = {date: c1(boards, date) for date in dates}
    fits_c2 = {date: c2(boards, date) for date in dates}
    extra = {date: offsets(boards, date) for date in dates}

    series = []
    for date in dates:
        e = extra[date]
        is_raw = e["raw_headline_is_this_date"]
        d_tool = -7000 * e["raw_headline_on_parts"]["constant"] if is_raw else None
        if "tool_use_on_raw_bash" in e:
            d_tool_direct = e["tool_use_on_raw_bash"]["constant"]
        else:
            d_tool_direct = None
        d_index = e["index_on_raw_headline"]["constant"] if is_raw else None
        d_to = fits_c2[date]["constant"]
        k = fits_c1[date]["constant"]
        best_tool = d_tool_direct if d_tool_direct is not None else d_tool
        identity = (None if d_index is None
                    else k - (d_index - (2 * d_to + Fraction(1, 2) * best_tool) / W))
        series.append({
            "date": date, "signals": fits_c1[date]["signals"], "constant_c1": k,
            "offset_index": d_index, "offset_task_outcome": d_to,
            "offset_tool_use": best_tool, "offset_tool_use_from_headline": d_tool,
            "steerability_level_implied": W * k,
            "c1_constant_minus_offsets": identity,
        })
    steps = []
    for before, after in zip(series, series[1:]):
        steps.append({
            "from": before["date"], "to": after["date"],
            **{key: (None if before[key] is None or after[key] is None else after[key] - before[key])
               for key in ("constant_c1", "offset_index", "offset_task_outcome", "offset_tool_use")},
        })
    kept = [anchors(boards, name, before, after)
            for name in ("index", "task_outcome", "tool_use")
            for before, after in zip(dates, dates[1:])]

    from_new = [d for d in dates if d >= NEW_SIGNALS_FROM]
    exact_dates = [d for d in dates if fits_c1[d]["exact"] and fits_c2[d]["exact"]]
    raw_exact = [d for d in dates if extra[d]["raw_headline_is_this_date"]
                 and extra[d]["index_on_raw_headline"]["largest_residual"] < EXACT
                 and abs(extra[d]["index_on_raw_headline"]["coefficients"]["raw_headline"] - 1000) < EXACT]
    return {
        "revision": REVISION,
        "commit_history": COMMIT_HISTORY,
        "c5": C5_ATTEMPT,
        "files": boards["files"],
        "dates": dates,
        "print_date_on_file": PRINT_DATE in dates,
        "c1": fits_c1, "c2": fits_c2, "offsets": extra, "c3": {"series": series, "steps": steps},
        "c4": c4(boards, data, a["gaps"], fits_c1, fits_c2, extra),
        "post_hoc": {
            "november": {d: november_comparison(boards, d) for d in dates if d.startswith("2026-11-")},
            "december_17": fixed_slope_checks(boards, COMPARE_DATE),
        },
        "anchors": kept,
        "dates_from_new_signals": from_new,
        "p5_holds_on": [d for d in from_new if fits_c1[d]["within_p5"]],
        "exact_dates": exact_dates,
        "inexact_dates": [d for d in dates if d not in exact_dates],
        "raw_headline_exact_dates": raw_exact,
    }
