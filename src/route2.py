"""Route 2: read the four figures with pypdf, by reading order.

pypdf returns the text of a page line by line in the order of the file. A
column of a figure is a header followed by twenty lines "value ± half-width".
Positions on the page play no part.
"""
from __future__ import annotations

import re
from pathlib import Path

import pypdf

N_ROWS = 20
CELL = re.compile(r"^(\S+) ± (\S+)$")
LABEL = re.compile(r"^(\d+) (.+)$")


class KeyingError(RuntimeError):
    pass


def _lines(page) -> list[str]:
    return [line.strip() for line in page.extract_text().split("\n") if line.strip()]


def _between(lines: list[str], start_after: str | None, stop_before: str) -> list[str]:
    begin = 0
    if start_after is not None:
        hits = [i for i, line in enumerate(lines) if line.startswith(start_after)]
        if len(hits) != 1:
            raise KeyingError(f"{start_after!r} found {len(hits)} times")
        begin = hits[0] + 1
    hits = [i for i, line in enumerate(lines) if line.startswith(stop_before)]
    if len(hits) != 1:
        raise KeyingError(f"{stop_before!r} found {len(hits)} times")
    return lines[begin:hits[0]]


def _value_blocks(lines: list[str]) -> list[tuple[str, list[tuple[str, str]]]]:
    """(header, 20 cells) for every run of 20 cell lines, in order."""
    blocks = []
    header: list[str] = []
    i = 0
    while i < len(lines):
        if CELL.match(lines[i]):
            run = []
            while i < len(lines) and CELL.match(lines[i]):
                run.append(CELL.match(lines[i]).groups())
                i += 1
            if len(run) != N_ROWS:
                raise KeyingError(f"a column has {len(run)} cells: {' '.join(header)!r}")
            blocks.append((" ".join(header), run))
            header = []
        else:
            header.append(lines[i])
            i += 1
    return blocks


def read_breakdown(lines: list[str]) -> dict:
    """Figures 10 and 12: twenty 'rank model' lines, then the columns."""
    labels = []
    for line in lines[:N_ROWS]:
        m = LABEL.match(line)
        if not m:
            raise KeyingError(f"not a 'rank model' line: {line!r}")
        labels.append(m.groups())
    blocks = _value_blocks(lines[N_ROWS:])
    rows = []
    for r in range(N_ROWS):
        rows.append({
            "rank": labels[r][0],
            "model": labels[r][1],
            "cells": {header: cells[r] for header, cells in blocks},
        })
    return {"columns": [header for header, _ in blocks], "rows": rows}


def read_leaderboard(lines: list[str]) -> dict:
    """Figures 8 and 11: each column is its header line followed by twenty lines."""
    def column(header: str) -> list[str]:
        hits = [i for i, line in enumerate(lines) if line == header]
        if len(hits) != 1:
            raise KeyingError(f"header {header!r} found {len(hits)} times")
        col = lines[hits[0] + 1:hits[0] + 1 + N_ROWS]
        if len(col) != N_ROWS:
            raise KeyingError(f"column {header!r} is cut short")
        return col

    ranks, ranges = column("Rank"), column("Rank range")
    models, labs, index = column("Model"), column("Lab"), column("Index")
    rows = []
    for r in range(N_ROWS):
        m = CELL.match(index[r])
        if not m:
            raise KeyingError(f"not a cell: {index[r]!r}")
        rows.append({
            "rank": ranks[r], "rank_range": ranges[r],
            "model": models[r], "lab": labs[r],
            "cells": {"Index": m.groups()},
        })
    return {"columns": ["Index"], "rows": rows}


WEIGHT_ROW = re.compile(r"^vs((?: 0\.\d{3}){6})$")
TABLE4_NAMES = ("Read efficiency", "Write/manage", "Execute", "Build/test",
                "Process control", "Web retrieval")


def read_weights(lines: list[str]) -> list[tuple[str, str]]:
    """Table 4 by order: the line of six names, then the line 'vs' with six weights.

    pypdf gives the six names on one line with single spaces, so the line is cut
    at the six names the table is known to hold; any other text is an error.
    """
    hits = [i for i, line in enumerate(lines) if WEIGHT_ROW.match(line)]
    if len(hits) != 1:
        raise KeyingError(f"weight row of Table 4 found {len(hits)} times")
    i = hits[0]
    values = WEIGHT_ROW.match(lines[i]).group(1).split()
    rest, names = lines[i - 1], []
    while rest:
        for name in TABLE4_NAMES:
            if rest == name or rest.startswith(name + " "):
                names.append(name)
                rest = rest[len(name):].lstrip()
                break
        else:
            raise KeyingError(f"unknown text in the header of Table 4: {rest!r}")
    if len(names) != 6 or len(set(names)) != 6:
        raise KeyingError(f"Table 4 header has {len(names)} names")
    return list(zip(names, values))


def read_all(pdf: Path) -> dict:
    reader = pypdf.PdfReader(str(pdf))
    l27, l28 = _lines(reader.pages[26]), _lines(reader.pages[27])
    l29 = _lines(reader.pages[28])
    l30, l31 = _lines(reader.pages[29]), _lines(reader.pages[30])
    return {
        "figure8": read_leaderboard(_between(l28, None, "Figure 8:")),
        "figure9": read_leaderboard(_between(l29, None, "Figure 9:")),
        "figure10": read_breakdown(_between(l30, None, "Figure 10:")),
        "figure11": read_leaderboard(_between(l30, "Figure 10:", "Figure 11:")),
        "figure12": read_breakdown(_between(l31, None, "Figure 12:")),
        "weights": read_weights(l27),
    }
