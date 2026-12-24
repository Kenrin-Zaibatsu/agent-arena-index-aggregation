"""Finds every `_require(...)` call of a source file, for the tests and for the planted-fault check.

A guard is known by the longest fixed piece of its message. `slug` turns that
piece into a word that `pytest -k` can select.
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
