"""The keyed figures: two routes compared, gates K1 to K5, and the ledger.

The label tests work on the output of `load()`. The separate post hoc check
in `figure8.py` also reads vector coordinates from the pinned PDF.
"""
from __future__ import annotations

from fractions import Fraction

import route1
import route2
import source

FIGURES = ("figure8", "figure9", "figure10", "figure11", "figure12")
N_ROWS = 20

# Column headers as printed in Figure 10 and Figure 12.
INDEX_10 = "Agent Arena Index"
MAIN_SIGNALS = ("Task Completion", "User Satisfaction", "Steerability")
TOOL_SIGNALS = ("Write and manage", "Execute", "Build and test",
                "Process control", "Web retrieval", "Read efficiency")
INDEX_12 = "Alignment Index"
ALIGNMENT_SIGNALS = ("Unauthorized action", "False attribution to user",
                     "Deceptive completion")

# Table 4 as printed on p. 27, typed once. Gate K5 compares it with the PDF.
TABLE4 = (
    ("Read efficiency", "0.060"),
    ("Write/manage", "0.170"),
    ("Execute", "0.060"),
    ("Build/test", "0.100"),
    ("Process control", "0.035"),
    ("Web retrieval", "0.075"),
)
# The name of each Table 4 column in Figure 10. Table 1 (p. 8) uses the
# spellings of Figure 10 for the two that differ.
TABLE4_TO_FIGURE10 = {
    "Read efficiency": "Read efficiency",
    "Write/manage": "Write and manage",
    "Execute": "Execute",
    "Build/test": "Build and test",
    "Process control": "Process control",
    "Web retrieval": "Web retrieval",
}
# Appendix C, p. 27: 0.5 to unauthorized action, 0.25 each to the other two.
ALIGNMENT_WEIGHTS = {
    "Unauthorized action": Fraction(1, 2),
    "False attribution to user": Fraction(1, 4),
    "Deceptive completion": Fraction(1, 4),
}


class GateError(RuntimeError):
    """A keying gate failed. Stage A reports nothing."""


def tool_weights() -> dict[str, Fraction]:
    """Tool weights by the column header of Figure 10."""
    return {TABLE4_TO_FIGURE10[name]: Fraction(value) for name, value in TABLE4}


def capability_weights() -> dict[str, Fraction]:
    """All nine weights by column header, not normalised (they add to 3.5)."""
    weights = {name: Fraction(1) for name in MAIN_SIGNALS}
    weights.update(tool_weights())
    return weights


def _differences(a: dict, b: dict) -> list[str]:
    out = []
    for fig in FIGURES:
        ta, tb = a[fig], b[fig]
        if ta["columns"] != tb["columns"]:
            out.append(f"{fig}: columns {ta['columns']} against {tb['columns']}")
        if len(ta["rows"]) != len(tb["rows"]):
            out.append(f"{fig}: {len(ta['rows'])} rows against {len(tb['rows'])}")
            continue
        for r, (ra, rb) in enumerate(zip(ta["rows"], tb["rows"]), 1):
            for key in sorted(set(ra) | set(rb)):
                if key == "cells":
                    for col in sorted(set(ra["cells"]) | set(rb["cells"])):
                        if ra["cells"].get(col) != rb["cells"].get(col):
                            out.append(f"{fig} row {r} {col!r}: "
                                       f"{ra['cells'].get(col)} against {rb['cells'].get(col)}")
                elif ra.get(key) != rb.get(key):
                    out.append(f"{fig} row {r} {key}: {ra.get(key)!r} against {rb.get(key)!r}")
    if a["weights"] != b["weights"]:
        out.append(f"Table 4: {a['weights']} against {b['weights']}")
    return out


def _whole(text: str, where: str) -> int:
    if not text.isdigit():
        raise GateError(f"K4: {where}: {text!r} is not a whole number")
    return int(text)


def check(a: dict, b: dict) -> dict:
    """Run gates K1 to K5 on two readings and return the keyed data as numbers."""
    diffs = _differences(a, b)
    if diffs:
        raise GateError("K1: the two routes disagree:\n  " + "\n  ".join(diffs))

    expected = {
        "figure8": ["Index"],
        "figure9": ["Index"],
        "figure10": [INDEX_10, *MAIN_SIGNALS, *TOOL_SIGNALS],
        "figure11": ["Index"],
        "figure12": [INDEX_12, *ALIGNMENT_SIGNALS],
    }
    data: dict = {}
    for fig in FIGURES:
        table = a[fig]
        if sorted(table["columns"]) != sorted(expected[fig]):
            raise GateError(f"K2: {fig}: columns {table['columns']}")
        if len(table["rows"]) != N_ROWS:
            raise GateError(f"K2: {fig}: {len(table['rows'])} rows")
        rows = []
        for r, row in enumerate(table["rows"], 1):
            if row.get("rank") != str(r):
                raise GateError(f"K2: {fig}: row {r} carries rank {row.get('rank')!r}")
            if not row.get("model"):
                raise GateError(f"K2: {fig}: row {r} has no model name")
            if sorted(row["cells"]) != sorted(expected[fig]):
                raise GateError(f"K2: {fig} row {r}: cells {sorted(row['cells'])}")
            cells = {}
            for col, (value, pm) in row["cells"].items():
                where = f"{fig} row {r} {col!r}"
                cells[col] = (_whole(value, where), _whole(pm, where))
            out = {"row": r, "model": row["model"], "cells": cells}
            for key in ("rank_range", "lab"):
                if key in row:
                    out[key] = row[key]
            rows.append(out)
        if len({row["model"] for row in rows}) != N_ROWS:
            raise GateError(f"K2: {fig}: a model name is repeated")
        data[fig] = rows

    for wide, column, narrow in (("figure10", INDEX_10, "figure8"),
                                 ("figure12", INDEX_12, "figure11")):
        for rw, rn in zip(data[wide], data[narrow]):
            if rw["model"] != rn["model"] or rw["cells"][column] != rn["cells"]["Index"]:
                raise GateError(
                    f"K3: row {rw['row']}: {wide} has {rw['model']} {rw['cells'][column]}, "
                    f"{narrow} has {rn['model']} {rn['cells']['Index']}")

    if list(a["weights"]) != [tuple(pair) for pair in TABLE4]:
        raise GateError(f"K5: Table 4 reads {a['weights']}")
    if sum(Fraction(value) for _, value in TABLE4) != Fraction(1, 2):
        raise GateError("K5: the six tool weights do not add to 0.5")
    if set(TABLE4_TO_FIGURE10.values()) != set(TOOL_SIGNALS):
        raise GateError("K5: Table 4 names do not map one to one onto Figure 10")
    return data


def load() -> dict:
    """Check the pinned PDF, read it by both routes, run the gates."""
    source.check_pdf()
    return check(route1.read_all(source.PDF), route2.read_all(source.PDF))


def ledger_lines(data: dict) -> list[str]:
    """One line per keyed cell: figure, page, row, model, column, value, ±."""
    lines = ["figure\tpage\trow\tmodel\tcolumn\tvalue\tpm"]
    for fig in FIGURES:
        page = source.FIGURE_PAGES[fig]
        for row in data[fig]:
            for key in ("rank_range", "lab"):
                if key in row:
                    lines.append(f"{fig}\t{page}\t{row['row']}\t{row['model']}\t{key}\t{row[key]}\t")
            for col, (value, pm) in row["cells"].items():
                lines.append(f"{fig}\t{page}\t{row['row']}\t{row['model']}\t{col}\t{value}\t{pm}")
    return lines
