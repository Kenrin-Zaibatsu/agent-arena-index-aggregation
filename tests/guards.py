"""Finds the guards of a source file, for the tests and for the planted-fault check.

`calls` finds every `_require(...)` call. `stops` finds every
`if ...: raise <error>(...)`. A guard is known by the longest fixed piece of
its message. `slug` turns that piece into a word that `pytest -k` can select.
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
