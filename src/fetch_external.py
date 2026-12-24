"""Fetches the outside files of Stages B and C and records what arrived.

Run once, online, after the user's go-ahead for the downloads:

    py -3.13 -I -B src/fetch_external.py boards
    py -3.13 -I -B src/fetch_external.py release
    .venv-stage-b/Scripts/python.exe -I -B src/fetch_external.py sessions

Every request is anonymous: no token is read or sent. A file that is already
on disk is not fetched again; it is hashed and listed. The build never calls
this script. It reads `external/MANIFEST.tsv` and stops when a file on disk is
not the one listed there.
"""

from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXTERNAL = ROOT / "external"
MANIFEST = EXTERNAL / "MANIFEST.tsv"
AGENT = "Mozilla/5.0 (research-client)"

BOARDS_REPO = "lmarena-ai/leaderboard-dataset"
RELEASE_REPO = "lmarena-ai/agent-arena-10k"
RELEASE_REVISION = "98b397aca56e6214c37f9c3c86c359be25511136"
RELEASE_FILES = ("data/outcomes/train-00000.parquet", "release_manifest.json", "README.md")
SESSION_COLUMNS = ("session_id", "date", "model")
SESSION_FILES = tuple(f"data/sessions/train-0000{i}.parquet" for i in range(8))


def get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def head_revision(repo: str) -> str:
    return json.loads(get(f"https://huggingface.co/api/datasets/{repo}"))["sha"]


def tree(repo: str, revision: str) -> list[dict]:
    """The top level of the repository at one revision."""
    return json.loads(get(f"https://huggingface.co/api/datasets/{repo}/tree/{revision}"))


def fetch(repo: str, revision: str, path: str, folder: Path) -> tuple[Path, str]:
    target = folder / path
    if target.exists():
        return target, "on disk"
    data = get(f"https://huggingface.co/datasets/{repo}/resolve/{revision}/{path}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return target, "fetched"


def record(rows: list[tuple[str, str, str, str]]) -> None:
    """Adds or replaces manifest rows: path, bytes, sha256, source."""
    known: dict[str, tuple[str, str, str, str]] = {}
    if MANIFEST.exists():
        for line in MANIFEST.read_text(encoding="utf-8").splitlines()[1:]:
            cells = line.split("\t")
            known[cells[0]] = tuple(cells)  # type: ignore[assignment]
    for row in rows:
        known[row[0]] = row
    lines = ["path\tbytes\tsha256\tsource"] + ["\t".join(known[k]) for k in sorted(known)]
    MANIFEST.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))


def listed(target: Path, source: str) -> tuple[str, str, str, str]:
    data = target.read_bytes()
    return (target.relative_to(ROOT).as_posix(), str(len(data)), sha256(data), source)


def boards(revision: str | None) -> None:
    revision = revision or head_revision(BOARDS_REPO)
    folder = EXTERNAL / "leaderboard-dataset" / revision
    entries = tree(BOARDS_REPO, revision)
    configs = sorted({e["path"] for e in entries if e["type"] == "directory" and e["path"].startswith("agent")})
    rows = []
    for config in configs:
        for split in ("full", "latest"):
            path = f"{config}/{split}-00000-of-00001.parquet"
            target, how = fetch(BOARDS_REPO, revision, path, folder)
            rows.append(listed(target, f"{BOARDS_REPO}@{revision}:{path}"))
            print(f"{how:8} {rows[-1][1]:>9} {path}")
    record(rows)
    print(f"revision {revision}, {len(configs)} configurations, {sum(int(r[1]) for r in rows):,} bytes")


def release() -> None:
    folder = EXTERNAL / "agent-arena-10k"
    rows = []
    for path in RELEASE_FILES:
        target, how = fetch(RELEASE_REPO, RELEASE_REVISION, path, folder)
        rows.append(listed(target, f"{RELEASE_REPO}@{RELEASE_REVISION}:{path}"))
        print(f"{how:8} {rows[-1][1]:>9} {path}")
    record(rows)


def sessions() -> None:
    """Reads three columns of the eight session files by range requests and stores them as one file.

    The eight files are 1.19 GB; the three columns the notebook reads are a small part. The stored
    file is made here, so its hash is of this folder's own file, not of a file of the release.
    """
    import pyarrow as pa
    import pyarrow.parquet as pq
    from huggingface_hub import HfFileSystem

    target = EXTERNAL / "agent-arena-10k" / "data" / "sessions" / "sessions-three-columns.parquet"
    if not target.exists():
        fs = HfFileSystem(token=False)
        tables = []
        for path in SESSION_FILES:
            remote = f"datasets/{RELEASE_REPO}@{RELEASE_REVISION}/{path}"
            with fs.open(remote, "rb") as handle:
                table = pq.ParquetFile(handle).read(columns=list(SESSION_COLUMNS))
            print(f"{table.num_rows:>7} rows  {path}")
            tables.append(table)
        merged = pa.concat_tables(tables)
        target.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(merged, target)
        print(f"{merged.num_rows} rows in all")
    source = f"{RELEASE_REPO}@{RELEASE_REVISION}: columns {', '.join(SESSION_COLUMNS)} of data/sessions/train-0000[0-7].parquet"
    record([listed(target, source)])
    print(listed(target, source)[:3])


POSTS = ("agent-arena-methodology", "introducing-the-agent-arena-index", "new-tool-use-signals")
POSTS_DAY = "2026-12-24"


def posts() -> None:
    """Dated copies of three Arena posts, with the text of each beside the page.

    The pages are working files and are not published. The text file is made here from the page
    by dropping tags, scripts and styles, so a passage can be found and quoted with its line.
    """
    from html.parser import HTMLParser

    class Text(HTMLParser):
        def __init__(self) -> None:
            super().__init__()
            self.skip, self.parts = 0, []

        def handle_starttag(self, tag, attrs):
            if tag in ("script", "style", "noscript", "svg"):
                self.skip += 1
            elif tag in ("p", "br", "li", "h1", "h2", "h3", "h4", "tr", "div", "td", "th"):
                self.parts.append("\n")

        def handle_endtag(self, tag):
            if tag in ("script", "style", "noscript", "svg") and self.skip:
                self.skip -= 1

        def handle_data(self, data):
            if not self.skip:
                self.parts.append(data)

    folder = EXTERNAL / "arena-posts" / POSTS_DAY
    rows = []
    for slug in POSTS:
        page = folder / f"{slug}.html"
        if not page.exists():
            folder.mkdir(parents=True, exist_ok=True)
            page.write_bytes(get(f"https://arena.ai/blog/{slug}"))
        parser = Text()
        parser.feed(page.read_bytes().decode("utf-8", errors="replace"))
        lines = [" ".join(line.split()) for line in "".join(parser.parts).splitlines()]
        text = "\n".join(line for line in lines if line) + "\n"
        (folder / f"{slug}.txt").write_bytes(text.encode("utf-8"))
        rows.append(listed(page, f"https://arena.ai/blog/{slug} read on {POSTS_DAY}"))
        print(f"{rows[-1][1]:>9} {slug}.html  text lines: {text.count(chr(10))}")
    record(rows)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "posts":
        posts()
    elif what == "boards":
        boards(sys.argv[2] if len(sys.argv) > 2 else None)
    elif what == "release":
        release()
    elif what == "sessions":
        sessions()
    else:
        raise SystemExit("usage: fetch_external.py boards [revision] | release | sessions")
