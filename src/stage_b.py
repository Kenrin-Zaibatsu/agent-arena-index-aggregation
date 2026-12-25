"""Stage B: the released estimator, read and run.

    .venv-stage-b/Scripts/python.exe -I -B src/stage_b.py

The second command of this project, in an environment of its own (the pinned
`arena-rank` with its requirements). It reads only files below `external/`,
checks each against its pin before use, and writes `results/stage_b.json`.
The one command (`src/build.py`) reads that file and does not import the
released code.

Nothing here is compared with Figure 10: the release is a sample of 10,000
sessions and cannot rebuild the paper's scores.
"""
from __future__ import annotations

import dataclasses
import hashlib
import inspect
import json
import math
import re
import sys
import warnings
from pathlib import Path

import pandas as pd

# An isolated script run (-I) does not put src/ on the import path.
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import source  # noqa: E402

ROOT = source.ROOT
EXTERNAL = ROOT / "external"
ARENA = EXTERNAL / "arena-rank"
RELEASE = EXTERNAL / "agent-arena-10k"
SESSIONS_FILE = RELEASE / "data" / "sessions" / "sessions-three-columns.parquet"
OUTCOMES_FILE = RELEASE / "data" / "outcomes" / "train-00000.parquet"
MANIFEST = source.EXTERNAL_MANIFEST
OUTPUT = source.STAGE_B

COMMIT = "281c1e91d56bfbaf6868a3846d09b4026d253d95"
PINNED = {
    "arena_rank/models/agent_index.py":
        (34_949, "c85d2b5ee7b4d6259aac5ef9ab90edd79bd2bf4e81dc9b436c79acb4e13e32eb"),
    "examples/example_utils.py":
        (28_736, "3c62dca0ca948f65f57c1079a121fd3f7973e7cf4c96c2037709eaa291803de6"),
    "examples/agent_arena.ipynb":
        (4_224, "a6c2430b77493ce4b727e69ee6ffc08391d6ebca705091474d3397113458d6b6"),
}
BOARDS_REVISION = "3d1ce1904b8452159035df739af7ec47b849c77b"
PRODUCTION_BOARD = (EXTERNAL / "leaderboard-dataset" / BOARDS_REVISION
                    / "agent_capability" / "full-00000-of-00001.parquet")
NOTEBOOK_PRODUCTION_DATE = "2026-12-12"
EQUAL = 1e-6          # pre-registration B2: "equal" is a difference below this
SECOND_CUT = "2026-10-31"

# Each entry: file, 1-based line, the line's text without its indent, what it shows.
# `code_path()` stops when a line is not the text given here.
AGENT_INDEX = "arena_rank/models/agent_index.py"
UTILS = "examples/example_utils.py"
CODE_PATH = (
    (AGENT_INDEX, 71, "INDEX_SCALE = 1000.0", "one index point is 1/1000 of sigma"),
    (AGENT_INDEX, 72, "INDEX_MEAN = 1000.0", "the level of a first computation"),
    (AGENT_INDEX, 101, "AGENT_SIGNALS: tuple[SignalConfig, ...] = (", "the nine signals and their weights, lines 101 to 111"),
    (AGENT_INDEX, 114, "COMPONENT_INDEXES: dict[str, tuple[str, ...]] = {", "the three sub-indexes, lines 114 to 118"),
    (AGENT_INDEX, 529, 'table.insert(5, "rank_best", 1 + (lower[None, :] > upper[:, None]).sum(axis=1))', "rank ranges: the best rank counts the entries whose interval lies entirely above"),
    (AGENT_INDEX, 530, 'table.insert(6, "rank_worst", len(table) - (upper[None, :] < lower[:, None]).sum(axis=1))', "the worst rank is counted over every entry of the table"),
    (AGENT_INDEX, 565, "if previous is None:", "index_scores: a first computation"),
    (AGENT_INDEX, 566, "anchor = np.ones(len(labels), dtype=bool)", "every entry is an anchor"),
    (AGENT_INDEX, 567, "level = INDEX_MEAN", "and the signal's level is 1000"),
    (AGENT_INDEX, 570, "anchor = (", "index_scores: a later computation, anchors are entries in both with at least the median number of sessions (lines 570 to 574)"),
    (AGENT_INDEX, 577, 'level = float(before.loc[anchor, "score"].mean())', "the signal's level is the mean previous score of its anchors"),
    (AGENT_INDEX, 579, "scale = INDEX_SCALE / fit.sigma", "the scale of one signal"),
    (AGENT_INDEX, 580, "contrasts = rows - rows[anchor].mean(axis=0)", "effects are taken relative to the anchors' mean"),
    (AGENT_INDEX, 592, "pd.Series(level + scale * contrasts @ fit.theta, index=labels),", "a signal score is level + scale x contrast"),
    (AGENT_INDEX, 606, "min_coverage: float = 0.99,", "combine_scores: the coverage floor"),
    (AGENT_INDEX, 622, "share = score.notna() * weight[present]", "weights of the signals that score an entry"),
    (AGENT_INDEX, 623, "coverage = share.sum(axis=1) / weight.sum()", "coverage of an entry"),
    (AGENT_INDEX, 624, "covered = coverage.index[coverage >= min_coverage]", "entries below the floor are left out"),
    (AGENT_INDEX, 625, "share = share.loc[covered].div(share.loc[covered].sum(axis=1), axis=0)", "weights rescaled over the signals an entry has"),
    (AGENT_INDEX, 634, "(score.loc[covered].fillna(0.0) * share).sum(axis=1),", "the index: the weighted mean of the signal scores, nothing added"),
    (AGENT_INDEX, 682, "sigma=before.sigma if before else None,", "agent_leaderboard: each signal keeps its own sigma"),
    (AGENT_INDEX, 687, "previous=previous.signals.get(config.name) if previous else None,", "each signal is anchored to its own previous scores"),
    (AGENT_INDEX, 691, "weights = {config.name: config.weight for config in signals if config.name in scores}", "weights by signal name"),
    (AGENT_INDEX, 692, 'groups = {"agent_arena": tuple(weights), **COMPONENT_INDEXES}', "the index and the sub-indexes are built the same way"),
    (AGENT_INDEX, 694, "name: combine_scores(", "each of them by combine_scores (lines 693 to 702)"),
    (UTILS, 609, 'sessions = pd.read_parquet(os.path.join(root, "data", "sessions"), columns=["session_id", "date", "model"])', "the notebook reads three columns of the sessions"),
    (UTILS, 632, '"""The production Agent Arena Index (`agent_capability`) from `lmarena-ai/leaderboard-dataset`.', "the authors name the configuration that holds the production index"),
    (UTILS, 674, "A single computation puts the mean of its models at 1000; production carries its level over from", "the helper's own description, lines 672 to 679"),
    (UTILS, 684, 'offset = both["index_score"].mean() - both["score"].mean()', "anchor_to_production: one offset, from index scores"),
    (UTILS, 686, 'return both.assign(**{c: both[c] + offset for c in ("score", "ci_lower", "ci_upper")})', "added to the release index and its interval; no signal is touched"),
)


class StageBError(RuntimeError):
    """A pinned file is not the pinned file, or a recorded line is not in the code."""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_sources() -> dict:
    manifest = MANIFEST.read_bytes()
    if hashlib.sha256(manifest).hexdigest() != source.EXTERNAL_MANIFEST_SHA256:
        raise StageBError("external/MANIFEST.tsv is not the pinned list")
    head = (ARENA / ".git" / "HEAD").read_text(encoding="ascii").strip()
    if head != COMMIT:
        raise StageBError(f"arena-rank is at {head}, pinned {COMMIT}")
    files = {}
    for name, (size, digest) in PINNED.items():
        path = ARENA / name
        if path.stat().st_size != size or sha256(path) != digest:
            raise StageBError(f"{name} is not the pinned file")
        files[name] = {"bytes": size, "sha256": digest}
    listed = {}
    for line in manifest.decode("utf-8").splitlines()[1:]:
        path, size, digest, _ = line.split("\t")
        listed[path] = (int(size), digest)
    for path in (OUTCOMES_FILE, SESSIONS_FILE, PRODUCTION_BOARD):
        key = path.relative_to(ROOT).as_posix()
        if key not in listed:
            raise StageBError(f"not in the manifest: {key}")
        if (path.stat().st_size, sha256(path)) != listed[key]:
            raise StageBError(f"not the file of the manifest: {key}")
        files[key] = {"bytes": listed[key][0], "sha256": listed[key][1]}
    return {"commit": head, "files": files}


def code_path() -> list[dict]:
    texts = {name: (ARENA / name).read_text(encoding="utf-8").splitlines() for name in (AGENT_INDEX, UTILS)}
    out = []
    for name, line, text, shows in CODE_PATH:
        found = texts[name][line - 1].strip()
        if found != text:
            raise StageBError(f"{name}:{line} reads {found!r}, recorded {text!r}")
        out.append({"file": name, "line": line, "text": text, "shows": shows})
    return out


def weighted_mean(scores: dict[str, float], weights: dict[str, float]) -> tuple[float, float]:
    """The weighted mean of the scores an entry has, and the weight they carry. Written here, not taken from the code."""
    have = [name for name in weights if name in scores and not math.isnan(scores[name])]
    carried = math.fsum(weights[name] for name in have)
    return math.fsum(weights[name] * scores[name] for name in have) / carried, carried


def compare(board, weights: dict[str, float], min_coverage: float) -> dict:
    """The index of every entry against the weighted mean of its own signal scores."""
    total = math.fsum(weights.values())
    by_signal = {name: board.signals[name].table["score"].to_dict() for name in board.signals}
    index = board.index.table
    rows = []
    for model in index.index:
        have = {name: by_signal[name][model] for name in by_signal if model in by_signal[name]}
        mean, carried = weighted_mean(have, weights)
        rows.append({
            "model": model,
            "index": float(index.at[model, "score"]),
            "weighted_mean_of_signals": mean,
            "difference": float(index.at[model, "score"]) - mean,
            "signals": len(have),
            "coverage": float(index.at[model, "coverage"]),
            "coverage_recomputed": carried / total,
        })
    every = sorted({model for table in by_signal.values() for model in table})
    blocks = {}
    for group, members in board.indexes.items():
        if group == "agent_arena":
            continue
        table = members.table
        worst = 0.0
        for model in table.index:
            have = {name: by_signal[name][model] for name in by_signal if model in by_signal[name]}
            own = {name: weights[name] for name in weights if name in COMPONENT_INDEXES[group]}
            worst = max(worst, abs(float(table.at[model, "score"]) - weighted_mean(have, own)[0]))
        blocks[group] = {"entries": int(len(table)), "largest_difference": worst}
    full = [r["model"] for r in rows if r["signals"] == len(weights)]
    from_blocks = 0.0
    for model in full:
        parts = {g: float(board.indexes[g].table.at[model, "score"]) for g in COMPONENT_INDEXES}
        own = {g: math.fsum(weights[s] for s in COMPONENT_INDEXES[g]) for g in COMPONENT_INDEXES}
        combined = math.fsum(own[g] * parts[g] for g in parts) / math.fsum(own.values())
        from_blocks = max(from_blocks, abs(combined - float(index.at[model, "score"])))
    return {
        "rows": rows,
        "entries_in_index": len(rows),
        "entries_left_out": [m for m in every if m not in set(index.index)],
        "largest_difference": max(abs(r["difference"]) for r in rows),
        "equal_within_1e-6": all(abs(r["difference"]) < EQUAL for r in rows),
        "signal_scores": {name: {m: float(v) for m, v in by_signal[name].items()} for name in by_signal},
        "signal_means": {name: float(board.signals[name].table["score"].mean()) for name in board.signals},
        "signal_entries": {name: int(len(board.signals[name].table)) for name in board.signals},
        "index_mean": float(index["score"].mean()),
        "sub_indexes": blocks,
        "entries_with_every_signal": len(full),
        "index_against_sub_indexes_largest_difference": from_blocks,
        "min_coverage": min_coverage,
    }


def notebook_signals():
    """Notebook cell 5 (zero-based): 20 observations per model in place of production's 30."""
    return tuple(dataclasses.replace(s, min_observations=20) if s.min_observations == 30 else s
                 for s in AGENT_SIGNALS)


def read_release_tables() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read only the two sample files checked by check_sources()."""
    # Notebook cell 3 (zero-based), after load_agent_release (example_utils.py:598-611).
    # Reading directories as in the example would include unlisted Parquet files.
    sessions = pd.read_parquet(SESSIONS_FILE, columns=["session_id", "date", "model"])
    outcomes = pd.read_parquet(OUTCOMES_FILE)
    return sessions, outcomes


def run_release() -> tuple[dict, dict]:
    sessions, outcomes = read_release_tables()
    observations = release_observations(outcomes, sessions)
    signals = notebook_signals()
    min_coverage = 0.99
    if len(sessions) < 5_000:
        raise StageBError("the release is smaller than the notebook's main path expects")
    weights = {s.name: s.weight for s in signals}

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        board = agent_leaderboard(observations, signals, min_coverage=min_coverage)
    first_run = compare(board, weights, min_coverage)
    first_run.update({
        "sessions": int(len(sessions)),
        "models": int(sessions["model"].nunique()),
        "observations": int(len(observations)),
        "first_day": str(pd.to_datetime(observations["day"]).min().date()),
        "last_day": str(pd.to_datetime(observations["day"]).max().date()),
        "warnings": sorted({str(w.message) for w in caught if issubclass(w.category, UserWarning)}),
    })

    # Notebook cell 7 (zero-based): `load_production_agent_index`, `join_production` and `anchor_to_production`
    # (example_utils.py:631-686), from the stored copy of the same file.
    production = pd.read_parquet(PRODUCTION_BOARD)
    production = production[(production["category"] == "overall")
                            & (production["leaderboard_publish_date"].astype(str) == NOTEBOOK_PRODUCTION_DATE)]
    table = board.index.table
    names = table.index.map(lambda name: {"Ergo 1.0": "Ergo"}.get(name, name)).str.lower()
    release = table[["score"]].set_index(names)
    prod = production.set_index(production["model_name"].str.lower())[["model_name", "index_score"]]
    both = release.join(prod, how="inner")
    first_run["production_board"] = {
        "date": NOTEBOOK_PRODUCTION_DATE,
        "models_on_that_board": int(len(production)),
        "models_in_both": int(len(both)),
        "release_models_not_on_it": sorted(table.index[~names.isin(prod.index)]),
        "offset": float(both["index_score"].mean() - both["score"].mean()),
        "pearson": float(both["score"].corr(both["index_score"])),
        "spearman": float(both["score"].corr(both["index_score"], method="spearman")),
    }

    # Added after freezing: the anchoring path. A first computation on the sessions up to a cut,
    # then one on all sessions with `previous` set, as a later production computation would run.
    early = observations[pd.to_datetime(observations["day"]) <= pd.Timestamp(SECOND_CUT)]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        first = agent_leaderboard(early, signals, min_coverage=min_coverage)
        second = agent_leaderboard(observations, signals, min_coverage=min_coverage, previous=first)
    later = compare(second, weights, min_coverage)
    anchors = {}
    for name, scores in second.signals.items():
        flagged = scores.table.index[scores.table["anchor"]]
        anchors[name] = {
            "anchors": int(len(flagged)),
            "entries": int(len(scores.table)),
            "mean_before": float(first.signals[name].table.loc[flagged, "score"].mean()),
            "mean_now": float(scores.table.loc[flagged, "score"].mean()),
        }
    later.update({
        "cut": SECOND_CUT,
        "entries_in_first_index": int(len(first.index.table)),
        "anchors": anchors,
        "signal_levels_differ": max(a["mean_now"] for a in anchors.values())
                                - min(a["mean_now"] for a in anchors.values()),
    })
    for block in (first_run, later):
        block["rows"] = sorted(block["rows"], key=lambda r: -r["index"])
    return first_run, later


def missing_signal() -> dict:
    """Pre-registration B3: one model without the process-control signal, on made-up numbers."""
    weights = {s.name: s.weight for s in AGENT_SIGNALS}
    names = list(weights)
    models = ["A", "B", "C", "D", "E"]
    lacking, signal = "C", "tool_reliability_process_control"

    def made_up(without: bool) -> dict:
        out = {}
        for j, name in enumerate(names):
            entries = [m for m in models if not (without and m == lacking and name == signal)]
            score = pd.Series({m: 1000.0 + 10.0 * (models.index(m) - 2) * (j + 1) + 7.0 * j for m in entries})
            influence = pd.DataFrame(0.5, index=[f"s{k}" for k in range(3)], columns=entries)
            out[name] = Scores(table=pd.DataFrame({"score": score}), influence=influence)
        return out

    full = combine_scores(made_up(False), weights).table
    cut = combine_scores(made_up(True), weights).table
    loose = combine_scores(made_up(True), weights, min_coverage=0.98).table
    given = {name: 1000.0 + 10.0 * 0 * (j + 1) + 7.0 * j for j, name in enumerate(names)}
    by_hand, carried = weighted_mean({n: v for n, v in given.items() if n != signal}, weights)
    total = math.fsum(weights.values())
    combine = {
        "models": models,
        "model_without_the_signal": lacking,
        "signal": signal,
        "weight_of_the_signal": weights[signal],
        "coverage_in_exact_arithmetic": "0.99",
        "coverage_as_computed_by_the_code": repr(float(loose.at[lacking, "coverage"])),
        "coverage_recomputed_here": repr(carried / total),
        "kept_at_the_default_floor": bool(lacking in cut.index),
        "index_with_every_signal": {m: float(full.at[m, "score"]) for m in models},
        "index_at_the_default_floor": {m: (float(cut.at[m, "score"]) if m in cut.index else None) for m in models},
        "index_at_floor_0.98": {m: float(loose.at[m, "score"]) for m in models},
        "by_hand_for_the_model": by_hand,
        "others_unchanged": all(full.at[m, "score"] == loose.at[m, "score"] for m in models if m != lacking),
        "model_changed": bool(full.at[lacking, "score"] != loose.at[lacking, "score"]),
    }

    # The same question one level down: observations instead of ready scores.
    rng = np.random.default_rng(20261224)
    days = pd.date_range("2026-12-01", periods=5)
    rate = {"A": 0.55, "B": 0.60, "C": 0.65, "D": 0.70, "E": 0.75}
    rows = []
    for name in names:
        for m in models:
            for k in range(50):
                for _ in range(5):
                    rows.append((name, f"{m}-{k}", days[k % 5], m, float(rng.random() < rate[m])))
    made = pd.DataFrame(rows, columns=["signal", "session_id", "day", "model", "y"])
    signals = tuple(dataclasses.replace(s, min_observations=30) for s in AGENT_SIGNALS)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        whole = agent_leaderboard(made, signals, min_coverage=0.98)
        partial = agent_leaderboard(made[~((made["signal"] == signal) & (made["model"] == lacking))],
                                    signals, min_coverage=0.98)
    others = [m for m in models if m != lacking]
    moved_signal = {m: float(partial.signals[signal].table.at[m, "score"] - whole.signals[signal].table.at[m, "score"])
                    for m in others}
    moved_index = {m: float(partial.index.table.at[m, "score"] - whole.index.table.at[m, "score"]) for m in models}
    share = weights[signal] / total
    fit = {
        "observations": int(len(made)),
        "min_coverage": 0.98,
        "index_with_every_signal": {m: float(whole.index.table.at[m, "score"]) for m in models},
        "index_without": {m: float(partial.index.table.at[m, "score"]) for m in models},
        "index_moved_by": moved_index,
        "signal_score_of_the_others_moved_by": moved_signal,
        "others_signal_moved_by_one_amount": max(moved_signal.values()) - min(moved_signal.values()) < EQUAL,
        "others_index_moved_by_signal_share": all(
            abs(moved_index[m] - share * moved_signal[m]) < EQUAL for m in others),
        "signal_mean_with": float(whole.signals[signal].table["score"].mean()),
        "signal_mean_without": float(partial.signals[signal].table["score"].mean()),
        "still_weighted_mean": compare(partial, weights, 0.98)["equal_within_1e-6"],
    }
    return {"combine_scores": combine, "agent_leaderboard": fit}


def main() -> int:
    sources = check_sources()
    module = Path(agent_index.__file__)
    if sha256(module) != PINNED[AGENT_INDEX][1]:
        raise StageBError("the imported agent_index.py is not the pinned file")
    read = sorted(set(re.findall(r"\bprevious\.(\w+)", inspect.getsource(agent_leaderboard))))
    first_run, later = run_release()
    result = {
        "sources": sources,
        "environment": {
            "python": ".".join(map(str, sys.version_info[:3])),
            "numpy": np.__version__, "pandas": pd.__version__, "jax": jax.__version__,
            "scipy": scipy.__version__, "pyarrow": pyarrow.__version__,
        },
        "code_path": code_path(),
        "previous_attributes_read_by_agent_leaderboard": read,
        "code_weights": {s.name: repr(s.weight) for s in AGENT_SIGNALS},
        "component_indexes": {k: list(v) for k, v in COMPONENT_INDEXES.items()},
        "release": first_run,
        "second_computation": later,
        "missing_signal": missing_signal(),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes((json.dumps(result, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    print(f"wrote {OUTPUT.relative_to(ROOT).as_posix()} ({OUTPUT.stat().st_size:,} bytes)")
    print(f"release: {first_run['entries_in_index']} entries, largest difference {first_run['largest_difference']:.3g}")
    print(f"second computation: {later['entries_in_index']} entries, largest difference {later['largest_difference']:.3g}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    import jax
    import numpy as np
    import pyarrow
    import scipy
    from arena_rank.models import agent_index
    from arena_rank.models.agent_index import (AGENT_SIGNALS, COMPONENT_INDEXES, Scores, agent_leaderboard,
                                               combine_scores, release_observations)
    raise SystemExit(main())
