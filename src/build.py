"""The one command for Stages A and C and for the report.

    py -3.13 -I -B src/build.py            write the outputs
    py -3.13 -I -B src/build.py --check    compare the outputs on disk, write nothing

It checks the pinned PDF and the frozen pre-registration, reads the figures by
two routes, runs the gates and the tests of Stage A, reads the stored boards
against their manifest and fits them (Stage C), reads what the second command
wrote for Stage B (`results/stage_b.json`), and writes five files, the reader
page `index.html` among them. It stops, and writes nothing, if a pin, a gate or
a sentence of the report or of the page fails.

Stage B itself is the second command, in an environment of its own:

    .venv-stage-b/Scripts/python.exe -I -B src/stage_b.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import keyed          # noqa: E402
import page           # noqa: E402
import report         # noqa: E402
import report_bc      # noqa: E402
import route1         # noqa: E402
import route2         # noqa: E402
import source         # noqa: E402
import stage_a        # noqa: E402
import stage_c        # noqa: E402
import statements     # noqa: E402

OUTPUTS = ("ledger/cells.tsv", "results/RESULTS.md", "results/stage_a.json", "results/stage_c.json",
           "index.html")
STOPS = (source.SourceError, keyed.GateError, report.ReportError,
         route1.KeyingError, route2.KeyingError, stage_c.StageCError)


def render() -> dict[str, bytes]:
    source.check_prereg()
    data = keyed.load()
    results = stage_a.run(data)
    said = statements.check(data)
    released = report_bc.load_stage_b()
    boards = stage_c.run(data, results)
    texts = {
        "ledger/cells.tsv": "\n".join(keyed.ledger_lines(data)) + "\n",
        "results/RESULTS.md": report.markdown(data, results, said, released, boards),
        "results/stage_a.json": report.json_text(data, results, said),
        "results/stage_c.json": report.stage_c_json(boards),
        "index.html": page.html_text(data, results, released, boards),
    }
    if tuple(texts) != OUTPUTS:
        raise report.ReportError(f"the build writes {tuple(texts)}, not the files it names")
    return {name: text.encode("utf-8") for name, text in texts.items()}


def main(argv: list[str]) -> int:
    check_only = "--check" in argv
    try:
        rendered = render()
    except STOPS as error:
        print(f"stopped, nothing written: {error}", file=sys.stderr)
        return 1
    if check_only:
        stale = [name for name, content in rendered.items()
                 if not (source.ROOT / name).is_file()
                 or (source.ROOT / name).read_bytes() != content]
        for name in stale:
            print(f"differs from a fresh build: {name}", file=sys.stderr)
        print("outputs are current" if not stale else f"{len(stale)} output(s) differ")
        return 1 if stale else 0
    for name, content in rendered.items():
        path = source.ROOT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        print(f"wrote {name} ({len(content):,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
