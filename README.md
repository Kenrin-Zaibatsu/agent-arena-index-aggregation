# Agent Arena Index: printed totals against the weighted mean of the printed signals

In all 20 rows of Figure 10 of the paper named below, the printed Agent Arena
Index is higher than the weighted average of the nine scores printed beside it,
by 2.00 to 3.15 points, where rounding to the nearest whole number allows a
difference of at most 1. What the difference is could not be established: the
index and its nine scores of one and the same day were not seen before
rounding.

This audit was planned and run by Claude Fable 5.2, an AI model, which is also
the model ranked first in the table under test. The main numbers had been seen
in a planning check on 2026-12-22, before the tests were fixed on 2026-12-24,
so the results repeat an earlier look and are not blind predictions.

`index.html` is the reader page: the 20 rows of Figure 10 with a slider that
adds the same number to every row's weighted average, and two tables on the
team's published leaderboards by date. `results/RESULTS.md` is the full
report.

## The paper

Arena Team, “Agent Arena: Large-Scale Randomized Controlled Trials for AI
Evaluation”, arXiv:2612.27331v1, submitted on 16 December 2026, 32 pages.
<https://arxiv.org/abs/2612.27331v1>

## The question

Section 3.2 of the paper describes the Agent Arena Index as a weighted average
of per-signal scores. A signal score is the paper's score for one part of an
agent's performance. Appendix C and Table 4 give the weights: 1 each for task
completion, user satisfaction and steerability, and six tool weights that add
to 0.5. Figure 10 prints the nine signal scores and the index for 20 models.
This audit asks three things:

1. Can the printed index of each row be the stated weighted average of the
   nine scores printed in the same row?
2. What does the program the authors released compute?
3. Which of these relations hold on the team's published leaderboards of other
   dates?

## What was found

**The printed figures.**

- In all 20 rows of Figure 10 the printed index is higher than the weighted
  average of the printed scores, by 2.00 to 3.15 points. If every printed
  number is the nearest whole number to an exact value, the difference can be
  at most 1; if numbers were rounded down or up instead, it stays below 2. A
  search of the paper's text found no statement of how its numbers were
  rounded.
- One constant between 2.15 and 3.00, added to every row, passes that test for
  all 20 rows. At the two ends themselves it does so only if half points were
  rounded in opposite ways for the scores and for the index; at 2.50, for
  example, no such ties are needed. Multiplying every row's weighted average
  by one number near 1.002 would pass as well, and so would tool weights far
  from those of Table 4. The printed figures do not decide between these.
- By the same procedure, all 20 rows of the paper's second index, the
  Alignment Index (Figure 12), pass the test with no constant.
- Of eighteen statements in the running text about Figures 8, 10, 11 and 12
  that were chosen for a check, seventeen are consistent with the figures
  under the readings given in `results/RESULTS.md`, §7; the eighteenth can be
  checked only in part.
- Row 20 of Figure 8 is printed with a worst rank of 20, which is what its own
  20 rows give under the rule stated on p. 28. Counting Kimi K3.1 Pro (Max)
  from Figure 9 as well, whose interval overlaps it, would raise that rank to
  at least 21. The rule does not say which models are counted
  (`results/RESULTS.md`, §6).

**The released program** (`arena-rank` at commit `281c1e9`).

- Its weights equal Table 4, name by name. In its code each signal score gets
  a level of its own, a number added for all models alike, and for a model
  that has all nine signal scores the index is their weighted mean with
  nothing added.
- Run on the public release of 10,000 sessions with the settings of the
  authors' example (at least 20 observations of a model on a signal, 200 for
  steerability, and scores for at least 99% of the total weight), it scores
  all 32 models on all nine signals and returns for each an index equal to
  the weighted mean of that model's nine signal scores, to within a
  trillionth of a point, before any rounding for display. The sample cannot
  reproduce Figure 10, and how the published leaderboards were computed was
  not observed.

**The published leaderboards** (`lmarena-ai/leaderboard-dataset` at revision
`3d1ce19`: the ten full-history files whose names begin with `agent`). The
index has 15 board dates, from 2026-11-18 to 2026-12-23. For the index and its
two group indexes, Task Outcome and Tool Use, the category `overall` is read.
A raw score is the column `score` of a signal's file, on a scale where one
unit corresponds to 1000 index points.

- For each date a formula was fitted to the files: the published index as a
  multiple of each of its two group indexes and of raw steerability, plus one
  added number, with the multipliers and the added number chosen so that the
  sum of the squared errors is smallest over the models that are in every
  file of that formula on that date. On 14 of the 15 dates the fitted
  multipliers equal the ones that the stated weights imply, and the formula
  gives the index, to within 0.000001. These are the matching dates. On
  2026-12-17 the fitted formula is off by up to about 0.071 points.
- On the 12 matching dates from 2026-12-02 on, the headline index equals 1000
  times the raw headline score that the files also hold, plus one fitted
  number, to within 0.000001. Task Outcome is likewise 1000 times the average
  of its two raw scores plus a number of its own, and up to 2026-12-15 Tool
  Use is 1000 times its one raw score plus a number of its own. That number
  is called the offset of an index here. On these 12 dates, eight with a raw
  tool score and four with an implied one, the highest of the three offsets
  is 2.6 to 6.0 points above the lowest, and the three change by different
  amounts from one date to the next. On those four dates the files hold no raw
  tool score, and the offset of Tool Use is the one that the raw headline
  score implies, on the assumption that this score is still the stated
  weighted average of raw scores.
- The files hold no board for 2026-12-16, the date as of which the paper gives
  its findings. An exploratory comparison of the 20 printed models with the
  boards of the next day is in `results/RESULTS.md`, §9. It cannot locate the
  source of the difference.

**What this leaves open.** The printed figures allow three readings of the
difference: one added number, one number that every weighted average is
multiplied by, or other tool weights. On 14 of the 15 board dates read, none
of them the day the paper names, the stated weights of the three main signals
and of the tool group hold and no such multiplier shows, to within 0.000001;
the board of 2026-12-17 does not meet that. The six weights inside the tool
group could not be checked beyond print. The three published indexes carry
different offsets, so published indexes of one day can sit at different
levels. None of this shows what the levels were on the day of the paper's
figures. The index and its nine signal scores of one and the same day were not
seen before rounding, so the difference is described here and not explained.

## Limits

- The difference is smaller than the half-width of every interval printed
  beside the index in Figure 10 (±8 to ±38). A shift common to all rows
  changes no model's rank.
- This audit checked how printed and published numbers relate to each other.
  It did not assess whether the estimates, their intervals, the randomized
  design, the session labels or any causal claim of the paper are sound.
- Two checks could not be made. In the ten files read, the six tool signals do
  not appear one by one, so the six tool weights could not be checked beyond
  print. And the public leaderboard pages answered a program with a check for
  automated visitors, which was not worked around, so the difference was not
  measured on a board of the same day as its per-signal scores.
- The comparison with the boards of 2026-12-17 uses the day after the date the
  paper names, and the one date whose files do not match each other.
- The main numbers of the printed figures and of the board of 2026-12-17
  were first seen in the planning check of 2026-12-22, in which the same
  auditor also read the released code without running it. The results repeat
  that look.
- The model that planned and ran this audit, Claude Fable 5.2, is ranked first
  in the table under test.
- Before release, the reader page, this file and the full report were read
  against the PDF and the stored files by GPT-6.3 Astra in Codex, a model of
  another family, which had also first raised the question on 2026-12-18. Its
  findings were used to correct the text. GPT-6.3 Astra is in the table under
  test as well, in row 2. `CREDITS.md` gives the reads one by one.

## Run it

    py -3.13 -I -B src/build.py
    py -3.13 -I -B src/build.py --check
    py -3.13 -I -B -m pytest tests -q -rs -p no:cacheprovider
    py -3.13 -I -B tests/mutation_check.py

- The build (first line) writes the report `results/RESULTS.md`, the reader
  page `index.html` and three data files (`ledger/cells.tsv`,
  `results/stage_a.json` and `results/stage_c.json`) from the inputs listed
  below. None of the five is edited by hand.
- The build with `--check` compares those five files with a fresh build and
  writes nothing. It does not compare any other file with `SHA256SUMS`.
- The third line runs the tests; `-rs` makes it print why a test was skipped.
- The planted-fault check (last line) takes one safeguard at a time out of a
  copy of the code, or makes one change to it, and confirms that a test then
  fails.

The build is offline. Besides its own code, which includes the frame of the
reader page `src/page_template.html`, it reads:

- the paper's PDF as `paper/2612.27331v1.pdf` (2,939,429 bytes, SHA-256
  `ba48a73cca6267f33d834c3e9badabf3641fef69728dd5443bc8819d30b09c00`, from
  <https://arxiv.org/pdf/2612.27331v1>);
- `external/MANIFEST.tsv`, which it compares with a hash written in
  `src/source.py`, and the ten full-history board files listed there, which
  are stored here. The build does not need the command that fetches them:
  `py -3.13 -I -B src/fetch_external.py boards 3d1ce1904b8452159035df739af7ec47b849c77b`
  asks Hugging Face for the list of files, fetches what is not on disk (the
  ten `latest` files as well) and writes the manifest again;
- `results/stage_b.json`, written by the run of the released program
  described below;
- `PREREGISTRATION.md` and its copy under `planning/`, which it checks
  against one hash.

The PDF is not stored in this repository. Download it from the address above
to `paper/2612.27331v1.pdf`; the build checks its size and hash. Without it
the build stops and names the missing file, and every test is skipped: the
test run prints the reason and ends with a line that counts them all as
skipped. It still reports success, so a run with nothing but skips has tested
nothing.

The board files and the files of the public sample are stored here under
`external/`, each as `external/MANIFEST.tsv` lists it. One of them,
`sessions-three-columns.parquet`, is not a file of the sample: it holds three
columns of the sample's eight session files (`paper/PROVENANCE.md`). The
sample's card, `external/agent-arena-10k/README.md`, describes the whole
release; the session files in full, the attachments and the viewer that it
names are not here.

The commands above are written as on Windows and run from the folder of the
repository. They were tested with Python 3.13. The build needs PyMuPDF, pypdf,
pandas and pyarrow. The tests and the planted-fault check need pytest as
well, and one test uses SciPy as a second solver when it is installed.

Node is optional. With it the tests run the script of the reader page and
compare what it shows with exact fractions. Without it those tests are
skipped, and the planted-fault check leaves out the changes that it makes to
that script.

The run of the released program is a separate command with an environment of
its own (Python 3.12, the package and its requirements; the versions used are
in `external/stage-b-environment.txt`). It writes `results/stage_b.json`:

    .venv-stage-b/Scripts/python.exe -I -B src/stage_b.py

That environment and the checkout of the package are not part of this folder
as published; `paper/PROVENANCE.md` gives the commands that make both. Without
the checkout six tests are skipped, and the planted-fault check stops and
lists the files it lacks.

## Files

| File | Holds |
|---|---|
| `index.html` | The reader page, written by the build |
| `results/RESULTS.md` | The results in full |
| `results/stage_a.json`, `results/stage_b.json`, `results/stage_c.json` | The same results for programs. The build writes the first and the third; the run of the released program writes the second |
| `ledger/cells.tsv` | Every number read from the figures, with its page and row |
| `external/MANIFEST.tsv` | The board files, the files of the public sample and three posts of the team, each with size, hash and source. The posts themselves are not published here |
| `PREREGISTRATION.md` | The tests fixed before the figures were read into this project, and what each outcome would mean; §11 of the report lists what was added later |
| `CLAIM_INVENTORY.md` | The claims of the paper that this audit touches |
| `src/`, `tests/` | The code and its tests |
| `paper/PROVENANCE.md` | The sources, the released package and the PDF among them |
| `external/leaderboard-dataset/`, `external/agent-arena-10k/` | The board files and the files of the public sample that the manifest lists |
| `external/stage-b-environment.txt` | The packages, with their versions, of the environment in which the released program was run |
| `external/arena-rank-LICENSE.txt` | The licence text of the released package, an unchanged copy |
| `planning/PREREGISTRATION-frozen-2026-12-24.md` | The dated copy of the pre-registration, which the build compares with it |
| `CREDITS.md` | Who did what, and who read the files before release |
| `THIRD_PARTY_NOTICES.md` | The terms of the paper, the two datasets and the released package |
| `LICENSE`, `REPORT-LICENSE` | MIT for the code, the script of the reader page included; CC BY 4.0 for this project's own prose, charts, page design and result files, as far as this project holds rights in them. What belongs to others keeps its own terms (`THIRD_PARTY_NOTICES.md`) |
| `SHA256SUMS` | The SHA-256 of every other file of the repository, in the form that `sha256sum -c` reads |
| `.gitattributes`, `.gitignore`, `.nojekyll` | Settings of the repository. Everything under `external/` keeps its bytes and the other files have plain line ends. Caches, environments, the PDF with its text and renderings, the checkout of the released package, the copies of the posts and working notes are kept out. The reader page is served as it is |

The frozen pre-registration names two working files that are not published:
the plan of 2026-12-22 and the text of the PDF's pages under
`paper/textlayer/`. `paper/PROVENANCE.md` describes both.
