"""Route 1: read the four figures with PyMuPDF, by position on the page.

Every "value ± half-width" cell is found from its "±" sign. Rows come from the
vertical position of the signs, columns from their horizontal position, and
the column header is the text that stands above the column. Reading order in
the file plays no part.
"""
from __future__ import annotations

from pathlib import Path

import pymupdf

ROW_TOLERANCE = 3.0      # points: two "±" signs on one row differ by less
COLUMN_GAP = 20.0        # points: two columns are at least this far apart
SAME_LINE = 2.0          # points: a number and its "±" share a baseline
HEADER_SHARE = 0.45      # a header word belongs to a column within this share
                         # of the distance to the neighbouring column
SINGLE_COLUMN_REACH = 25.0   # points, for a figure with one value column
HEADER_LINE = 4.0        # points: header words closer than this are one line


class KeyingError(RuntimeError):
    pass


def _words(page, y_top: float, y_bottom: float):
    out = []
    for x0, y0, x1, y1, text, *_ in page.get_text("words"):
        if y0 >= y_top and y1 <= y_bottom:
            out.append((x0, y0, x1, y1, text))
    return out


def caption_y(page, number: int) -> tuple[float, float]:
    """Top and bottom of the caption line 'Figure <number>:'."""
    words = page.get_text("words")
    for i, w in enumerate(words[:-1]):
        if w[4] == "Figure" and words[i + 1][4] == f"{number}:":
            return w[1], w[3]
    raise KeyingError(f"caption of Figure {number} not found")


def _cluster(values: list[float], gap: float) -> list[list[int]]:
    """Indices grouped so that neighbours inside a group differ by less than gap."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    groups: list[list[int]] = []
    for i in order:
        if groups and values[i] - values[groups[-1][-1]] < gap:
            groups[-1].append(i)
        else:
            groups.append([i])
    return groups


def read_region(page, y_top: float, y_bottom: float) -> dict:
    words = _words(page, y_top, y_bottom)
    signs = [w for w in words if w[4] == "±"]
    if not signs:
        raise KeyingError("no ± sign in the region")

    cells = []
    for s in signs:
        left = [w for w in words if abs(w[1] - s[1]) < SAME_LINE and w[2] <= s[0] + 0.5]
        right = [w for w in words if abs(w[1] - s[1]) < SAME_LINE and w[0] >= s[2] - 0.5]
        if not left or not right:
            raise KeyingError(f"± at y={s[1]:.1f} has no number on one side")
        value = max(left, key=lambda w: w[2])
        half = min(right, key=lambda w: w[0])
        cells.append({
            "x": (s[0] + s[2]) / 2, "y": (s[1] + s[3]) / 2,
            "left": value[0], "right": half[2],
            "value": value[4], "pm": half[4],
        })

    row_groups = _cluster([c["y"] for c in cells], ROW_TOLERANCE)
    col_groups = _cluster([c["x"] for c in cells], COLUMN_GAP)
    for r, group in enumerate(row_groups):
        for i in group:
            cells[i]["row"] = r
    for k, group in enumerate(col_groups):
        for i in group:
            cells[i]["col"] = k
    n_rows, n_cols = len(row_groups), len(col_groups)
    if len(cells) != n_rows * n_cols:
        raise KeyingError(f"{len(cells)} cells for {n_rows} rows and {n_cols} columns")

    first_row_top = min(w[1] for w in words if w[4] == "±")
    row_y = [sum(cells[i]["y"] for i in g) / len(g) for g in row_groups]

    # Column headers: each word above the first row goes to the column whose
    # centre is nearest, if it is clearly nearer to that column than to the next.
    centres = [sum(cells[i]["x"] for i in g) / len(g) for g in col_groups]
    above = [w for w in words if w[3] <= first_row_top + 0.5]
    header_words: list[list] = [[] for _ in col_groups]
    for w in above:
        cx = (w[0] + w[2]) / 2
        by_distance = sorted(range(n_cols), key=lambda k: abs(cx - centres[k]))
        nearest = by_distance[0]
        distance = abs(cx - centres[nearest])
        if n_cols > 1:
            limit = HEADER_SHARE * abs(centres[nearest] - centres[by_distance[1]])
        else:
            limit = SINGLE_COLUMN_REACH
        if distance <= limit:
            header_words[nearest].append(w)
    headers = []
    for group in header_words:
        group.sort(key=lambda w: (round(w[1] / HEADER_LINE), w[0]))
        headers.append(" ".join(w[4] for w in group))
    if len(set(headers)) != n_cols or not all(headers):
        raise KeyingError(f"column headers are not distinct: {headers}")

    # Text to the left of the first value column, row by row.
    table_left = min(c["left"] for c in cells)
    label_starts = _label_columns([w for w in above if w[2] < table_left])
    rows = []
    for r in range(n_rows):
        left_words = sorted(
            (w for w in words
             if abs((w[1] + w[3]) / 2 - row_y[r]) < ROW_TOLERANCE and w[2] < table_left - 1),
            key=lambda w: w[0])
        row = {"cells": {}}
        if label_starts:
            for name, lo, hi in label_starts:
                row[name] = " ".join(w[4] for w in left_words if lo <= w[0] < hi)
        else:
            if not left_words:
                raise KeyingError(f"row {r + 1} has no label")
            row["rank"] = left_words[0][4]
            row["model"] = " ".join(w[4] for w in left_words[1:])
        for c in cells:
            if c["row"] == r:
                row["cells"][headers[c["col"]]] = (c["value"], c["pm"])
        rows.append(row)
    return {"columns": headers, "rows": rows}


def _label_columns(header_words) -> list[tuple[str, float, float]]:
    """Left edges of the columns 'Rank', 'Rank range', 'Model', 'Lab', when present."""
    line = sorted(header_words, key=lambda w: w[0])
    texts = [w[4] for w in line]
    if texts[:5] != ["Rank", "Rank", "range", "Model", "Lab"]:
        return []
    x_range, x_model, x_lab = line[1][0], line[3][0], line[4][0]
    pad = 3.0
    return [
        ("rank", 0.0, x_range - pad),
        ("rank_range", x_range - pad, x_model - pad),
        ("model", x_model - pad, x_lab - pad),
        ("lab", x_lab - pad, 1e9),
    ]


def read_weights(page) -> list[tuple[str, str]]:
    """Table 4 by position: each weight under the header whose centre is nearest."""
    words = page.get_text("words")
    decimals = [w for w in words if len(w[4]) == 5 and w[4].startswith("0.") and w[4][2:].isdigit()]
    lines = _cluster([w[1] for w in decimals], SAME_LINE)
    rows = [g for g in lines if len(g) == 6]
    if len(rows) != 1:
        raise KeyingError(f"Table 4: {len(rows)} lines with six weights")
    values = sorted((decimals[i] for i in rows[0]), key=lambda w: w[0])
    y = values[0][1]
    marker = [w for w in words if w[4] == "vs" and abs(w[3] - values[0][3]) < SAME_LINE
              and w[2] < values[0][0]]
    if len(marker) != 1:
        raise KeyingError("row label of Table 4 not found")
    head = sorted((w for w in words if 0 < y - w[3] < 16 and w[0] > marker[0][2]),
                  key=lambda w: w[0])
    out = []
    for i, v in enumerate(values):
        lo = (values[i - 1][2] + v[0]) / 2 if i else marker[0][2]
        hi = (v[2] + values[i + 1][0]) / 2 if i + 1 < len(values) else 1e9
        name = " ".join(w[4] for w in head if lo <= (w[0] + w[2]) / 2 < hi)
        out.append((name, v[4]))
    return out


def read_all(pdf: Path) -> dict:
    doc = pymupdf.open(pdf)
    p28, p29, p30, p31, p27 = doc[27], doc[28], doc[29], doc[30], doc[26]
    c8 = caption_y(p28, 8)
    c9 = caption_y(p29, 9)
    c10 = caption_y(p30, 10)
    c11 = caption_y(p30, 11)
    c12 = caption_y(p31, 12)
    return {
        "figure8": read_region(p28, 0, c8[0]),
        "figure9": read_region(p29, 0, c9[0]),
        "figure10": read_region(p30, 0, c10[0]),
        "figure11": read_region(p30, c10[1], c11[0]),
        "figure12": read_region(p31, 0, c12[0]),
        "weights": read_weights(p27),
    }
