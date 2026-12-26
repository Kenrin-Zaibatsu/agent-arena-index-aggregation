# Agent Arena Index: printed totals against the weighted mean of the printed signals

In all 20 rows of Figure 10 of the paper named below, the printed Agent Arena
Index is higher than the weighted average of the nine scores printed beside it,
by 2.00 to 3.15 points, where rounding to the nearest whole number allows a
difference of at most 1. What the difference is could not be established: the
nine scores behind a published index were not seen before rounding, for any
day. The index of Figure 10 was read more finely than its whole-number label
from four drawings in the PDF, Figures 1a, 6a, 7a and 8.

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

**The whole-number labels.**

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
  from those of Table 4. The whole-number labels alone permit all three explanations.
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

**The dots in Figure 8 (post hoc, 2026-12-25).** The PDF records the
positions of the dots more precisely than the whole-number labels. The
build reads their coordinates and checks the axis and the bar midpoints.
Three other drawings carry the same 20 values. Figure 7a draws the index to
two decimals, and its highest 20 positions match the 20 dots rounded to two
decimals, to within 0.00001 point. Figure 1a and the two panels of Figure 6a
headed “All models” draw each model as a dot on a vertical interval bar. In
each of these three panels the 20 highest middles of the bars, in descending
order, lie within 0.00004 point of the 20 dots of Figure 8 in the order of its
rows. These checks compare drawings of one PDF. They cannot establish the
accuracy of the drawings against the underlying scores.

In this check the dots replace the whole-number index labels as targets.
Suppose that each dot is accurate to **0.10 point** and that each signal
was rounded to the nearest integer. The weighted average of the nine labels
can then differ from the dot by at most **0.60 point**. With no addition
or multiplier, the smallest possible worst error across the 20 rows is
0.795416 point when varying the six tool weights within their combined
share, or 0.625281 when varying all nine weights as nonnegative shares
summing to one, called nine free shares below (both numbers rounded to six
decimals). Under these assumptions reweighting alone fails.

The paper does not say how the signals were rounded. If all nine were rounded
down, 0.011307 point per dot would be enough for nine free shares, so this
check would not exclude them. The six tool weights fail whether the nine
signals were all rounded to nearest, all down or all up.

About rounding, the drawings show this much. Each index label of Figure 8 is
the whole number nearest to its dot. Figure 7a also draws the three signals
of the Alignment Index more finely than Figure 12 prints them, without naming
the models. For 17 of the 20 rows, exactly one of the 73 drawn models has
three heights whose weighted average, taken with the paper's weights, lies
within 0.0001 point of the row's dot in Figure 11; each of these 17 lies
within 0.000005 point of it. The search assumes those weights and so does not
test them. In these rows each of the 51 labels is the whole number nearest to
the drawn value. For the nine signals of Figure 10 this audit found no finer
drawing in the PDF.

With the stated weights and the nine signals taken as rounded to the nearest
whole number, even the dots taken as exact allow either an addition (about
2.2835 to 2.7404) or a multiplier (about 1.001893 to 1.002074). The ends are
rounded inward. If all nine signals were rounded down or up, the two ranges
would lie elsewhere, and an addition and a multiplier would each still fit.
See §4.1 of [the report](results/RESULTS.md). The slider still uses only the
integer labels.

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
- Two follow-up checks in §9 leave every model in the original fits. On
  2026-11-18 and 2026-11-22 the raw headline score fits five signals
  including Tool Hallucination, while the index fits four without it plus
  an offset. On 2026-12-17, fixing the three multipliers at the stated
  values leaves 74 of 75 models within 0.000001 point of the median
  offset. MiniMax-M4 is the sole exception. The files do not establish why.
- The files hold no board for 2026-12-16, the date as of which the paper gives
  its findings. An exploratory comparison of the 20 printed models with the
  boards of the next day is in `results/RESULTS.md`, §9. It cannot locate the
  source of the difference.

**What this leaves open.** A common shift and a multiplier each fit both
the labels and the dots. Reweighting alone fits the labels. With the dots
taken as accurate to 0.10 point it fails if the nine signals were all rounded
to the nearest whole number or all rounded up; if all nine were rounded down,
nine free shares can fit. On 14 of the 15 board dates read, none of them the
day the paper names, the stated weights of the three main signals and of the
tool group hold and no such multiplier shows, to within 0.000001;
the board of 2026-12-17 does not meet that. The six weights inside the tool
group could not be verified from these boards. The three published indexes carry
different offsets, so published indexes of one day can sit at different
levels. None of this shows what the levels were on the day of the paper's
figures. The nine signal scores behind a published index were not seen before
rounding, for any day. Only the maintainers can confirm how the level was set.

## Limits

- The difference is smaller than the half-width of every interval printed
  beside the index in Figure 10 (±8 to ±38). A shift common to all rows
  changes no model's rank.
- This audit checked how printed and published numbers relate to each other.
  It did not assess whether the estimates, their intervals, the randomized
  design, the session labels or any causal claim of the paper are sound.
- Two checks could not be made. In the ten files read, the six tool signals do
  not appear one by one, so the boards cannot verify the six tool weights.
  The public leaderboard pages answered a program with a check for
  automated visitors, which was not worked around, so the difference was not
  measured on a board of the same day as its per-signal scores.
- The comparison with the boards of 2026-12-17 uses the day after the date the
  paper names, and the one date whose files do not match each other.
- The idea note of 2026-12-18 already recorded the printed gap. On
  2026-12-22 the study author first saw the main label results and the
  structure of the 2026-12-17 board and read the code without running it.
  The original results repeat that look. The Figure 8 analysis and board
  diagnostics were added after seeing the results.
- The model that planned and ran this audit, Claude Fable 5.2, is ranked first
  in the table under test.
- On 2026-12-24 earlier versions of this README, the reader page and the report were read
  against the PDF and the stored files by GPT-6.3 Astra in Codex, a model of
  another family, which had also first raised the question on 2026-12-18. Its
  findings were used to correct the text. GPT-6.3 Astra is in the table under
  test as well, in row 2. On 2026-12-25 the same model reviewed the corrected
  files and revised the audit, adding the Figure 8 check and further checks
  of the boards of 18 and 22 November and 17 December. Claude Fable 5.2 then
  reviewed that revision, recomputed those additions with separate code and
  corrected eight points; two of those corrections add to the analysis of the
  dots. GPT-6.3 Astra in Codex read those corrections, recomputed the numbers
  then given for the dots with code of its own that reads the drawings from the PDF, and
  returned 17 points, among them two further readings of the PDF (Figures 1a
  and 6a, and the heights of Figure 7a). Claude Fable 5.2 checked the 17
  points, repeated the two readings with its own code and corrected all 17.
  GPT-6.3 Astra in Codex then read those corrections as well, in the session
  in which it had made its revision, and returned 16 further points, which
  Claude Fable 5.2 checked and corrected. GPT-6.3 Astra in Codex read those
  corrections too, in a new session, and returned 20 more points, which
  Claude Fable 5.2 checked and corrected as well. In another new session
  GPT-6.3 Astra in Codex read those corrections in turn: it found twelve of
  its 20 points resolved, five resolved in part and three resolved with a new
  fault at the same place, and returned 21 more points, which Claude Fable
  5.2 checked and corrected. On 2026-12-26 GPT-6.3 Astra in Codex read a part
  of those corrections with a narrow brief (the paragraph “Both at once” in
  §4 of the report, the two points it had graded necessary, and the account
  of who did what): it found both points resolved and returned three points
  on the wording of `CREDITS.md`, which Claude Fable 5.2 checked and
  corrected. The corrections of the other 19 points and of those three have
  been checked only within the writer's model family. So every part of this
  audit was written by one of the two models in
  rows 1 and 2 of the table under test, and every check of it came from their
  two model families. `CREDITS.md` gives the review history.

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
- The planted-fault check (last line) makes one change at a time to a copy
  of the code and confirms that a test then fails. Its rule stands in full
  at the top of `tests/mutation_check.py`; what follows is its outline. The
  tests write down which of them were selected for a change and what each
  did, and the check reads that record. It first runs the whole suite on the
  unchanged copy, where every test must pass or be skipped. A change counts
  only if every selected test has a result and no other test has one, so a
  run that ends early does not count, and only through a test that passed on
  the unchanged copy and fails under the change. An error in a fixture,
  before the call of a selected test or after it, keeps a change from
  counting, whatever the test itself did. Among its changes the check takes
  out, one at a time, every safeguard of `src/report_bc.py`, of the reader
  page (`src/page.py`), of the Figure 8 check (`src/figure8.py`) and of the
  section on the dots in the report. A safeguard can join several conditions.
  For the safeguards of the Figure 8 check, and of the section on the dots in
  the report and on the reader page, it also takes out one condition at a
  time: each alternative that a stop of the Figure 8 check joins with `or`,
  and each requirement that a safeguard of the two sections joins with `and`.
  Only the outermost conditions are separated; one that is itself built from
  several is taken out as one, and a safeguard with a single condition has
  that one. Such a removal counts only if the tests selected for it are
  exactly the cases written for that condition and each of them then fails
  because nothing stopped: pytest reports that the error the case waits for
  did not come. Five conditions have no case of that kind: with one of them
  gone, an input that makes it hold is still stopped. For a count of dots or
  of bars other than 20 in Figure 8 the next safeguard stops. For panels of
  Figure 7a that disagree, and for a fit in which no share is left free, the
  code fails with an error or a later safeguard stops, depending on the
  input. The fifth is the report's requirement that not every row of Figure
  11 has its model in Figure 7a: there the code fails with an error for the
  results as the build stores them, not for every made-up input. The check
  names how the cases written for each of the five end, by the message of the
  later safeguard or by the name of the error and the function in which it
  arises, and for them the removal counts when every case fails in exactly
  the way named. A failure in any other way is printed as such and does not
  count. Where a safeguard is taken out whole, one failing test among those
  selected for it is enough, also when another of them was skipped. Under
  each change the check prints every selected test that did not pass or that
  met an error after its call, with what pytest reported of how it ended. The
  check reads those reports and does not look into a test, so they show how a
  test ended and not why. Where a stop of the Figure 8 check has a single
  condition, taking it out whole and taking out its condition are the same
  change to the code, made by two entries; the last line of the output counts
  both the entries and the different changes. The four conditions of the
  helper that asks a spread to lie on both sides of zero and within half a
  point are taken out by four entries of their own. Of the sixteen other
  safeguards of `src/report.py` it takes out four. The other twelve have no
  test that makes them stop.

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
well. Some tests use SciPy as an independent solver when installed.

Node is optional. With it the tests run the script of the reader page and
compare what it shows with exact fractions. Without it those tests are
skipped, and the planted-fault check leaves out the changes that it makes to
that script.

The run of the released program is a separate command with an environment of
its own (Python 3.12, the package and its requirements; the versions used are
in `external/stage-b-environment.txt`). It writes `results/stage_b.json`:

    .venv-stage-b/Scripts/python.exe -I -B src/stage_b.py

This command verifies the manifest hash before parsing it. It reads only
the verified `train-00000.parquet` and `sessions-three-columns.parquet`
from the sample, ignoring other files in those directories. The production
comparison uses the verified `agent_capability` history.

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
| `ledger/cells.tsv` | The labels read from Figures 8 to 12, with page and row |
| `src/figure8.py` | The separate check of plotted positions in Figures 1a, 6a, 7a, 8 and 11. `stage_a.figure8_plot` in `results/stage_a.json` holds the ticks and the 20 rows read from Figure 8, the 20 highest positions of Figure 7a and the heights of its 17 matched models, summaries of the comparisons for Figures 1a, 6a and 11, the best shares and the exact bounds |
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
