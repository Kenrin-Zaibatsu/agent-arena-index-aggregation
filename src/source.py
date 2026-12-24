"""Pins of the source files. Nothing is read before it is checked."""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PDF = ROOT / "paper" / "2612.27331v1.pdf"
PDF_BYTES = 2_939_429
PDF_SHA256 = "ba48a73cca6267f33d834c3e9badabf3641fef69728dd5443bc8819d30b09c00"

PREREG = ROOT / "PREREGISTRATION.md"
PREREG_FROZEN = ROOT / "planning" / "PREREGISTRATION-frozen-2026-12-24.md"
PREREG_SHA256 = "08eea546321989e98d271dda2c16c7a56a322db018e5abed80a0935224507c1a"

# The list of every file fetched from outside (path, bytes, SHA-256, source),
# written by `src/fetch_external.py`. Stages B and C check each file they read
# against this list, and the list against this pin.
EXTERNAL_MANIFEST = ROOT / "external" / "MANIFEST.tsv"
EXTERNAL_MANIFEST_SHA256 = "b5f4ab5b0ab791af8104e45fdfa888bb5545d4983643a80bf275985a04cc3e16"

# The released code, pinned where Stage B reads it.
ARENA_RANK_COMMIT = "281c1e91d56bfbaf6868a3846d09b4026d253d95"
AGENT_INDEX_SHA256 = "c85d2b5ee7b4d6259aac5ef9ab90edd79bd2bf4e81dc9b436c79acb4e13e32eb"
STAGE_B = ROOT / "results" / "stage_b.json"

# Where each figure is in the PDF (1-based page numbers).
FIGURE_PAGES = {"figure8": 28, "figure9": 29, "figure10": 30, "figure11": 30, "figure12": 31}
WEIGHTS_PAGE = 27


class SourceError(RuntimeError):
    """A pinned file is missing or is not the pinned file."""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_pdf(path: Path = PDF) -> None:
    if not path.is_file():
        raise SourceError(f"missing: {path}")
    size = path.stat().st_size
    if size != PDF_BYTES:
        raise SourceError(f"{path.name}: {size} bytes, pinned {PDF_BYTES}")
    digest = sha256(path)
    if digest != PDF_SHA256:
        raise SourceError(f"{path.name}: SHA-256 {digest}, pinned {PDF_SHA256}")


def check_prereg() -> None:
    for path in (PREREG, PREREG_FROZEN):
        if not path.is_file():
            raise SourceError(f"missing: {path}")
        digest = sha256(path)
        if digest != PREREG_SHA256:
            raise SourceError(
                f"{path.name}: SHA-256 {digest}, frozen {PREREG_SHA256}"
            )
