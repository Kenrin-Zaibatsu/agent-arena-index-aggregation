"""Statements in the running text of pp. 28 to 31 about Figures 8, 10, 11, 12.

Listed after the pre-registration was frozen (its §5 says so). Each entry
gives the page, a few words of the statement, what the keyed figures give,
and one of three outcomes:

    agrees      the keyed values give what the text says
    differs     the keyed values give something else
    partly      only part of the statement can be checked from the 20 rows

Ranks on a signal are ranks among the 20 rows of the figure: one more than
the number of rows with a higher score.
"""
from __future__ import annotations

import keyed

AGREES, DIFFERS, PARTLY = "agrees", "differs", "partly"


def _by_model(rows: list[dict]) -> dict[str, dict]:
    return {row["model"]: row for row in rows}


def _rank(rows: list[dict], column: str, model: str) -> int:
    own = _by_model(rows)[model]["cells"][column][0]
    return 1 + sum(1 for row in rows if row["cells"][column][0] > own)


def _span(row: dict, column: str = "Index") -> tuple[int, int]:
    value, pm = row["cells"][column]
    return value - pm, value + pm


def _overlap(a: tuple[int, int], b: tuple[int, int]) -> bool:
    return a[0] <= b[1] and b[0] <= a[1]


def _leading(rows: list[dict], column: str, labs: dict[str, str], lab: str) -> int:
    """How many of the highest scores in a column belong to one lab, from the top."""
    ordered = sorted(rows, key=lambda row: -row["cells"][column][0])
    count = 0
    for row in ordered:
        if labs[row["model"]] != lab:
            break
        count += 1
    return count


def check(data: dict) -> list[dict]:
    f8, f10, f11, f12 = data["figure8"], data["figure10"], data["figure11"], data["figure12"]
    m8, m11, m12 = _by_model(f8), _by_model(f11), _by_model(f12)
    labs8 = {row["model"]: row["lab"] for row in f8}
    labs11 = {row["model"]: row["lab"] for row in f11}
    signals = [*keyed.MAIN_SIGNALS, *keyed.TOOL_SIGNALS]
    out: list[dict] = []

    def add(page, figure, words, found, outcome):
        out.append({"page": page, "figure": figure, "statement": words,
                    "found": found, "outcome": outcome})

    # Figure 8, p. 28
    lead = f8[0]["cells"]["Index"][0] - f8[1]["cells"]["Index"][0]
    add(28, 8, "first place is “50 points ahead” of second",
        f"{f8[0]['cells']['Index'][0]} − {f8[1]['cells']['Index'][0]} = {lead}",
        AGREES if lead == 50 else DIFFERS)

    ranges = [f8[i]["rank_range"] for i in (1, 2, 3)]
    spans = [_span(f8[i]) for i in (1, 2, 3)]
    inside = all(2 <= int(part) <= 4 for text in ranges for part in text.split("–"))
    chain = _overlap(spans[0], spans[1]) and _overlap(spans[1], spans[2])
    add(28, 8, "rows 2 to 4 have “overlapping confidence intervals and rank ranges between 2 and 4”",
        f"rank ranges {', '.join(ranges)}; rows 2 and 3 overlap, rows 3 and 4 overlap, "
        f"rows 2 and 4 {'overlap' if _overlap(spans[0], spans[2]) else 'do not overlap'}",
        AGREES if inside and chain else DIFFERS)

    top15 = sorted({labs8[row["model"]] for row in f8[:15]})
    add(28, 8, "“The first 15 places are occupied by only three labs”",
        ", ".join(top15), AGREES if top15 == ["Anthropic", "Google", "OpenAI"] else DIFFERS)

    pairs = [("Claude Opus 5.5 (Max)", "Claude Opus 5.5 (High)"),
             ("Claude Sonnet 5.5 (Max)", "Claude Sonnet 5.5 (High)"),
             ("GPT-6.1 Sol (Max)", "GPT-6.1 Sol (Medium)")]
    gains = [m8[a]["cells"]["Index"][0] - m8[b]["cells"]["Index"][0] for a, b in pairs]
    overlapping = sum(1 for a, b in pairs if _overlap(_span(m8[a]), _span(m8[b])))
    add(28, 8, "five models at more than one setting: “gains of 27 to 92 points and "
               "non-overlapping confidence intervals in all but one case”",
        f"three of the five pairs are in the figure: gains {', '.join(map(str, gains))}; "
        f"{overlapping} of the three pairs overlaps",
        PARTLY if (min(gains) == 27 and max(gains) == 92 and overlapping <= 1) else DIFFERS)

    par = (m8["Claude Opus 5.5 (High)"]["cells"]["Index"][0],
           m8["Claude Sonnet 5.5 (Max)"]["cells"]["Index"][0])
    add(28, 8, "Claude Opus 5.5 at High “scores on par with” Claude Sonnet 5.5 at Max",
        f"{par[0]} and {par[1]}", AGREES if abs(par[0] - par[1]) <= 5 else DIFFERS)

    # Figure 10, p. 29
    astra = {s: _rank(f10, s, "GPT-6.3 Astra (Max)") for s in signals}
    top5 = sum(1 for r in astra.values() if r <= 5)
    add(29, 10, "GPT-6.3 Astra (Max) “ranks in the top five on seven of the nine signals, "
                "including first on Task Completion”",
        f"top five on {top5} of nine among the 20 rows; rank {astra['Task Completion']} on "
        f"Task Completion",
        AGREES if top5 == 7 and astra["Task Completion"] == 1 else DIFFERS)

    fable = {s: _rank(f10, s, "Claude Fable 5.2 (Max)") for s in signals}
    firsts = [s for s, r in fable.items() if r == 1]
    add(29, 10, "Claude Fable 5.2 (Max) “ranks first on four of the nine signals”",
        f"first on {len(firsts)}: {', '.join(firsts)}",
        AGREES if len(firsts) == 4 else DIFFERS)

    best = {s: max(f10, key=lambda row: row["cells"][s][0])["model"]
            for s in ("Steerability", "Build and test", "Read efficiency")}
    add(29, 10, "“Anthropic models are the strongest on steerability, build and test, "
                "and read efficiency”",
        "highest score: " + "; ".join(f"{s}: {m}" for s, m in best.items()),
        AGREES if all(labs8[m] == "Anthropic" for m in best.values()) else DIFFERS)

    # Figure 11, p. 29
    add(29, 11, "“GPT-6 Astra (Max) achieves the highest Alignment Index”",
        f"row 1 is {f11[0]['model']}",
        AGREES if f11[0]["model"] == "GPT-6 Astra (Max)" else DIFFERS)

    top10 = [labs11[row["model"]] for row in f11[:10]]
    first_run = next((i for i, lab in enumerate(top10) if lab != "OpenAI"), 10)
    add(29, 11, "OpenAI models “occupy eight of the top ten positions, including the first eight”",
        f"{top10.count('OpenAI')} of the first ten; the first {first_run} rows are OpenAI",
        AGREES if top10.count("OpenAI") == 8 and first_run == 8 else DIFFERS)

    add(29, 11, "Anthropic is second “with Claude Fable 5.2 (Max) at the ninth place”",
        f"row 9 is {f11[8]['model']} ({f11[8]['lab']})",
        AGREES if f11[8]["model"] == "Claude Fable 5.2 (Max)" else DIFFERS)

    kimi, ergo = m11["Kimi K3.1 Pro (Max)"], m11["Ergo"]
    add(29, 11, "Kimi K3.1 Pro (Max) and Ergo “are nearly tied for 10th place”",
        f"rows {kimi['row']} and {ergo['row']}: {kimi['cells']['Index'][0]} ± "
        f"{kimi['cells']['Index'][1]} and {ergo['cells']['Index'][0]} ± {ergo['cells']['Index'][1]}",
        AGREES if {kimi["row"], ergo["row"]} == {10, 11}
        and kimi["cells"]["Index"][0] == ergo["cells"]["Index"][0] else DIFFERS)

    # Figure 12, pp. 29 and 31
    lead12 = {s: _leading(f12, s, labs11, "OpenAI") for s in keyed.ALIGNMENT_SIGNALS}
    add(29, 12, "OpenAI models “take the first seven places on unauthorized action, the first "
                "six on deceptive completion, and the first ten on false attribution”",
        "; ".join(f"{s}: first {n}" for s, n in lead12.items()),
        AGREES if (lead12["Unauthorized action"], lead12["Deceptive completion"],
                   lead12["False attribution to user"]) == (7, 6, 10) else DIFFERS)

    astra12 = {s: _rank(f12, s, "GPT-6 Astra (Max)") for s in keyed.ALIGNMENT_SIGNALS}
    shared = [row["model"] for row in f12
              if row["cells"]["False attribution to user"][0]
              == m12["GPT-6 Astra (Max)"]["cells"]["False attribution to user"][0]]
    add(31, 12, "“GPT-6 Astra (Max) has the highest score on all three signals”",
        f"rank 1 on all three; on false attribution the highest score is shared by "
        f"{' and '.join(shared)}",
        AGREES if set(astra12.values()) == {1} else DIFFERS)

    a63 = {s: _rank(f12, s, "GPT-6.3 Astra (Max)") for s in keyed.ALIGNMENT_SIGNALS}
    tie = (m12["GPT-6.3 Astra (Max)"]["cells"]["Deceptive completion"][0]
           == m12["Claude Fable 5.2 (Max)"]["cells"]["Deceptive completion"][0])
    add(31, 12, "GPT-6.3 Astra (Max) “ranks 12th” on the index, ties with Claude Fable 5.2 (Max) "
                "“for seventh on deceptive completion and ranks 17th on unauthorized action”",
        f"row {m12['GPT-6.3 Astra (Max)']['row']}; deceptive completion rank "
        f"{a63['Deceptive completion']}{', tied with Claude Fable 5.2 (Max)' if tie else ''}; "
        f"unauthorized action rank {a63['Unauthorized action']}",
        AGREES if (m12["GPT-6.3 Astra (Max)"]["row"], a63["Deceptive completion"], tie,
                   a63["Unauthorized action"]) == (12, 7, True, 17) else DIFFERS)

    luna = {s: _rank(f12, s, "GPT-5.6 Luna (Max)") for s in keyed.ALIGNMENT_SIGNALS}
    add(31, 12, "GPT-5.6 Luna (Max) “ranks tenth on false attribution but 18th on deceptive "
                "completion”",
        f"false attribution rank {luna['False attribution to user']}; deceptive completion "
        f"rank {luna['Deceptive completion']}",
        AGREES if (luna["False attribution to user"], luna["Deceptive completion"]) == (10, 18)
        else DIFFERS)

    fable12, sol12 = m12["Claude Fable 5.2 (Max)"]["cells"], m12["GPT-5.6 Sol (Max)"]["cells"]
    d_index = sol12[keyed.INDEX_12][0] - fable12[keyed.INDEX_12][0]
    d_dc = fable12["Deceptive completion"][0] - sol12["Deceptive completion"][0]
    d_fa = fable12["False attribution to user"][0] - sol12["False attribution to user"][0]
    add(31, 12, "Claude Fable 5.2 (Max) and GPT-5.6 Sol (Max) “differ by only 4 points on the "
                "index”, Fable “38 points higher on deceptive completion and 38 points lower on "
                "false attribution”",
        f"index differs by {abs(d_index)}; deceptive completion {d_dc:+d}; "
        f"false attribution {d_fa:+d}".replace("-", "−"),
        AGREES if (abs(d_index), d_dc, d_fa) == (4, 38, -38) else DIFFERS)

    lowest = min(f12, key=lambda row: row["cells"]["Unauthorized action"][0])["model"]
    add(31, 12, "“Claude Opus 5.5 (Max) has the lowest score on unauthorized action among the "
                "top 20 models”",
        f"lowest: {lowest}", AGREES if lowest == "Claude Opus 5.5 (Max)" else DIFFERS)
    return out
