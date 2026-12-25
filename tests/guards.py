"""Finds the guards of a source file, for the tests and for the planted-fault check.

`calls` finds every `_require(...)` call. `stops` finds every
`if ...: raise <error>(...)`. A guard is known by the longest fixed piece of
its message. `slug` turns that piece into a word that `pytest -k` can select.

A guard may join several conditions. `require_clauses` lists the conditions
that a `_require` call joins with `and`, and `stop_clauses` the ones that an
`if ...: raise` joins with `or`, each with the source text in which that one
condition no longer counts. `clause` gives the word by which a test case names
the condition it is written for.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path


def slug(key: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", key.lower()).strip("_")[:70]


def _key(message: ast.expr) -> str:
    if isinstance(message, ast.Constant):
        return message.value.strip()
    pieces = [part.value for part in message.values if isinstance(part, ast.Constant)]
    return max(pieces, key=len).strip()


def calls(path: Path) -> list[tuple[str, str]]:
    """(key, source text of the call) for every `_require` call in the file, in order."""
    text = path.read_text(encoding="utf-8")
    found = []
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "_require":
            found.append((node.lineno, _key(node.args[1]), ast.get_source_segment(text, node)))
    return [(key, segment) for _, key, segment in sorted(found)]


def stops(path: Path, error: str) -> list[tuple[str, str, str]]:
    """(key, source text of the `if`, that text with its condition replaced by False)
    for every `if ...: raise <error>(...)` in the file, in order."""
    text = path.read_text(encoding="utf-8")
    found = []
    for node in ast.walk(ast.parse(text)):
        if not (isinstance(node, ast.If) and len(node.body) == 1 and not node.orelse
                and isinstance(node.body[0], ast.Raise) and isinstance(node.body[0].exc, ast.Call)
                and getattr(node.body[0].exc.func, "id", "") == error):
            continue
        whole = ast.get_source_segment(text, node)
        condition = ast.get_source_segment(text, node.test)
        found.append((node.lineno, _key(node.body[0].exc.args[0]), whole,
                      whole.replace(condition, "False", 1)))
    return [(key, whole, changed) for _, key, whole, changed in sorted(found)]


def clause(number: int) -> str:
    """The start of the name of a test case written for one condition of a guard."""
    return f"clause{number:02d}_"


def _span(text: str, node: ast.AST) -> tuple[int, int]:
    """Where a node's source text starts and ends in the file. `ast` counts columns in bytes."""
    lines = text.splitlines(keepends=True)

    def at(line: int, column: int) -> int:
        return sum(map(len, lines[:line - 1])) + len(lines[line - 1].encode("utf-8")[:column].decode("utf-8"))

    return at(node.lineno, node.col_offset), at(node.end_lineno, node.end_col_offset)


def _parts(text: str, node: ast.AST, test: ast.expr, joined: type, without: str) -> list[tuple[int, str, str]]:
    """(number, source text of the node, that text with one condition replaced) for each joined condition."""
    conditions = test.values if isinstance(test, ast.BoolOp) and isinstance(test.op, joined) else [test]
    start, end = _span(text, node)
    found = []
    for number, condition in enumerate(conditions, start=1):
        a, b = _span(text, condition)
        found.append((number, text[start:end], text[start:a] + without + text[b:end]))
    return found


def require_clauses(path: Path, function: str) -> list[tuple[str, int, str, str]]:
    """(key, number of the condition, source text of the call, that text with the condition replaced by True)
    for every condition that a `_require` call inside the named function joins with `and`, in order.
    A call with a single condition gives one entry."""
    text = path.read_text(encoding="utf-8")
    inside = [node for node in ast.walk(ast.parse(text))
              if isinstance(node, ast.FunctionDef) and node.name == function]
    assert len(inside) == 1, function
    found = []
    for node in ast.walk(inside[0]):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "_require":
            found += [(node.lineno, _key(node.args[1]), number, whole, changed)
                      for number, whole, changed in _parts(text, node, node.args[0], ast.And, "True")]
    return [(key, number, whole, changed) for _, key, number, whole, changed in sorted(found)]


def stop_clauses(path: Path, error: str) -> list[tuple[str, int, str, str]]:
    """(key, number of the condition, source text of the `if`, that text with the condition replaced by False)
    for every condition that an `if ...: raise <error>(...)` joins with `or`, in order."""
    text = path.read_text(encoding="utf-8")
    found = []
    for node in ast.walk(ast.parse(text)):
        if not (isinstance(node, ast.If) and len(node.body) == 1 and not node.orelse
                and isinstance(node.body[0], ast.Raise) and isinstance(node.body[0].exc, ast.Call)
                and getattr(node.body[0].exc.func, "id", "") == error):
            continue
        found += [(node.lineno, _key(node.body[0].exc.args[0]), number, whole, changed)
                  for number, whole, changed in _parts(text, node, node.test, ast.Or, "False")]
    return [(key, number, whole, changed) for _, key, number, whole, changed in sorted(found)]
