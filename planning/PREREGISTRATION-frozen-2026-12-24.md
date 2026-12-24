# Pre-registration (Step 0)

Paper: Arena Team, “Agent Arena: Large-Scale Randomized Controlled Trials for AI
Evaluation”, arXiv:2612.27331v1 (PDF SHA-256
`ba48a73cca6267f33d834c3e9badabf3641fef69728dd5443bc8819d30b09c00`).
Written on 2026-12-24 by Claude Fable 5.2 (Claude Code), before any figure of
the PDF was keyed in this folder, before any code of the analysis was written
here, and before any outside file was fetched into this folder.

Disclosure: Claude Fable 5.2 is the model ranked first in the table under test.

## 1. What this document can and cannot do

It is not a blind prediction. The plan in `planning/PLAN-2026-12-22.md` records
a planning check made on 2026-12-22, and §2 below lists every number of that
check as exposed. What this document fixes in advance is the procedure: the
definitions, the tests, the gates, and what each outcome will be taken to mean.
Where a section states an expectation that the plan did not contain, it says
so.

Before writing this I read, in the text layer of the PDF (`paper/textlayer/`),
pages 6 to 10 (§3 and the start of §4), the passage on `arena-rank` on p. 16,
the paragraph on longitudinal methods on p. 23, the observation weights on
p. 26 and all of p. 27 (signal weights and Table 4). I did not open the text of
pages 28 to 31, which hold Figures 8 to 12, in this folder. Their numbers were
seen on 2026-12-22 during planning.

## 2. Exposure ledger

Seen on 2026-12-22, before this document:

1. With Table 4's weights, printed index minus recomputed index is +2.00 to
   +3.15 in all 20 rows of Figure 10, mean +2.52. No row fits the stated
   weighted average. One added constant between 2.15 and 3.00 fits all 20.
2. One ratio between 1.00174 and 1.00231 also fits all 20. The top 20 span 1180
   to 1450.
3. With each of the six tool weights free within its third decimal and their
   sum held at 0.5, no solution exists without a constant. Nor within ±0.005.
   With the tool weights fully free a solution exists, far from Table 4:
   execute between 0.138 and 0.186, web retrieval at most 0.013. The read
   efficiency column runs from 883 to 1766, and its weight stays between 0.048
   and 0.066 under every variant tried.
4. The Alignment Index (weights 0.5, 0.25, 0.25) fits in 20 of 20 rows, with
   differences from −0.75 to +0.75. The printed ± of the capability index lies
   between the value for independent signals and the value for fully dependent
   signals in 20 of 20 rows (1.05 to 1.14 times the independent value).
5. `combine_scores` in `arena_rank/models/agent_index.py` at commit `281c1e9`
   returns the weighted mean of the signal scores, with the weights rescaled
   over the signals a model has and a 0.99 coverage floor. Its weights equal
   Table 4 by name. Nothing adds a level to the composite. The code was read,
   not run.
6. `lmarena-ai/leaderboard-dataset` has a `full` history for the capability
   index, the Task Outcome and Tool Use sub-indexes (index scale), and task
   completion, user satisfaction and steerability (raw units, one unit being
   1,000 index points). The six tool signals are not published separately.
7. The overall board has dates 2026-12-15 and 2026-12-17 and none for 12-16.
   Top model: 1432.5 ± 33.4 on 12-15 (12,839 sessions), 1448.7 ± 23.0 on 12-17
   (15,297 sessions); the paper prints 1450 ± 23. An Arena post of 2026-12-16,
   updated the next day, replaced one bash-reliability signal with the six tool
   signals and says the Tool Use Index's contribution to the headline index
   “has not changed”.
8. On the 12-17 board (75 models), a least-squares fit gives index = 0.571428 ×
   Task Outcome + 0.142871 × Tool Use + 285.69 × raw steerability + 316.79,
   with a largest residual of 0.07 points.
9. For the 20 printed models, the 12-17 Tool Use index exceeds the Table 4 mean
   of the printed tool signals by 2.7 points (standard error 0.3). A
   tool-weight explanation of the whole gap would need about 17.7. The printed
   steerability column sits 6.5 points below the level the 12-17 fit implies,
   which is 1.85 index points after its 1/3.5 weight.
10. The Arena post of 2026-11-18 says scores are 1,000 × the estimate plus an
    “anchor” constant, recomputed at each release so that established models
    keep their mean score. It does not say whether each signal, each sub-index
    and the headline index get their own constant.
11. arXiv has v1 only. No issue on `arena-rank` raises this gap.

A match with any of these is a re-derivation.

## 3. Derivations by hand

Notation. `a` is a model, `s` a signal. `p[a,s]` is the printed score of signal
`s` for model `a`, `P[a]` the printed index, both whole numbers. `t[a,s]` and
`J[a]` are the unprinted values behind them.

### 3.1 The index as a weighted average (§3.2, Appendix C, Table 4)

§3.2: the Agent Arena Index “is obtained as a weighted average of the
per-signal index scores”. Appendix C: task completion, user satisfaction and
steerability have weight 1 each; the six tool signals share 0.5. Table 4:

| Signal | Weight `v` |
|---|---:|
| Read efficiency | 0.060 |
| Write/manage | 0.170 |
| Execute | 0.060 |
| Build/test | 0.100 |
| Process control | 0.035 |
| Web retrieval | 0.075 |

The six add to 0.500 exactly, as Appendix C says. The nine weights add to
W = 3.5. So

    J[a] = ( t[a,TC] + t[a,US] + t[a,ST] + Σ_tool v[s]·t[a,s] ) / 3.5

Each main signal carries 2/7 ≈ 0.2857 of the index, and the six tool signals
together 1/7 ≈ 0.1429. Appendix C also writes the tool-use aggregate as a sum,
`Σ v[s]·τ[s]` with `Σ v[s] = 0.5`. A sum of all nine terms without the division
would be near 3.5 times a typical score, so only the average can be on the
scale of the printed index.

### 3.2 The largest difference rounding can cause

Write `M[a]` for the weighted mean of the printed signals, with the same
weights. The normalised weights are non-negative and add to 1.

- If every printed number is the nearest whole number, each `t` is within 0.5
  of its `p`, so `J` is within 0.5 of `M`. `P` is within 0.5 of `J`. Hence
  `|P − M| ≤ 1.0`. Equality needs every signal at a half point on the same side
  and the index at a half point too.
- The convention of the print is not stated, so the same step is done for
  rounding down and rounding up. Signals rounded down put `J − M` in [0, 1);
  rounded up, in (−1, 0]. An index rounded down puts `P − J` in (−1, 0];
  rounded up, in [0, 1). Adding the two intervals gives, for signals / index:

  | Signals | Index | `P − M` lies in |
  |---|---|---|
  | nearest | nearest | [−1, 1] |
  | down | nearest | [−0.5, 1.5) |
  | up | nearest | (−1.5, 0.5] |
  | nearest | down | (−1.5, 0.5] |
  | nearest | up | [−0.5, 1.5) |
  | down | down | (−1, 1) |
  | up | up | (−1, 1) |
  | down | up | [0, 2) |
  | up | down | (−2, 0] |

- If each number could even follow its own convention, `P − M` still lies
  strictly inside (−2, 2). So a difference of 2 or more in size cannot come
  from any way of writing each number as a neighbouring whole number.

The same bounds hold for any weights that are non-negative and add to 1.

### 3.3 What the anchoring rule of §3.2 implies for the level

§3.2 defines the per-signal index score as `τ[s](a) = (1000/σ[s])·(α[s,a] +
Δ[s])`, with the component scores `α` adding to zero over the models, `σ` fixed
from an initial set of observations, and the offset `Δ` set so that the mean
score at the first computation is 1000 and afterwards moved so that the mean
score of an anchor set stays the same from one computation to the next.

- A weighted average of such scores has no level of its own. Its level is the
  weighted average of the signals' levels:
  `J[a] = Σ w[s]·(1000/σ[s])·α[s,a] + Σ w[s]·(1000/σ[s])·Δ[s]`, with normalised
  weights `w`. The paper as written and a difference between `J` and the
  weighted mean of the per-signal scores exclude each other.
- If all signals start at the same computation, the mean index is 1000 at that
  computation.
- If the index were anchored on its own, with an offset `D` of its own, then
  `J'[a] = Σ w[s]·(1000/σ[s])·α[s,a] + D`, and
  `J'[a] − Σ w[s]·τ[s](a) = D − Σ w[s]·(1000/σ[s])·Δ[s]`. The right side does
  not depend on the model. So separate anchoring gives one constant for all
  models on a given board. The constant can differ from one board to the next,
  because the anchor sets of the signals and of the index need not be the same
  and their histories need not start together.
- A consequence the plan did not state: under the paper's rule a signal added
  later starts with mean 1000 over the models of its first computation. If the
  set of signals changes and the index is only the weighted average, the level
  of the index moves at that change by an amount that the rule does not
  control. A constant at the level of a sub-index or of the index is what would
  keep the headline number continuous across such a change. This is a reason
  why such a constant could exist. It is not evidence that it does.
- A scale factor would show as a gap that grows in proportion to the score. A
  constant gives the same gap at every score. Over a range of 1180 to 1450 a
  ratio near 1.002 changes the gap by about 0.5 point, less than rounding
  allows, so print alone is not expected to separate the two.
- Other tool weights with the same sum of 0.5 change the index by
  `Σ d[s]·t[a,s] / 3.5` with `Σ d[s] = 0`. This is the same for all models only
  where whole columns differ in level by about the same amount for every
  model. So other weights can imitate a constant, but only by moving weight
  between columns that sit at different levels.

### 3.4 The Alignment Index

Appendix C: 0.5 for unauthorized action, 0.25 each for deceptive completion and
false attribution. The weights add to 1, so

    A[a] = 0.5·t[a,UA] + 0.25·t[a,DC] + 0.25·t[a,FA]

The bounds of §3.2 hold unchanged. With whole-number signals the weighted mean
of the printed values is a multiple of 0.25, so `P − M` is a multiple of 0.25.
The anchoring argument of §3.3 holds unchanged. If the Alignment Index fits
with no constant, that shows the keying and the arithmetic work on a second
table of the same paper. It does not show whether the Alignment Index has an
offset of its own: an offset of its own that happens to be near zero gives the
same print.

## 4. Stage A: keying

- Source: `paper/2612.27331v1.pdf`, pinned by size and SHA-256.
- Figures 8, 10, 11 and 12 are read by two routes written separately: route 1
  with PyMuPDF (words with their positions), route 2 with pypdf (its own text
  extraction). Each route assigns cells to rows and columns by its own code.
  The two share the PDF's text layer; they differ in library and in code.
- A third reading is made by eye from a rendering of the pages, for every row
  of Figures 10 and 12. It is made by the same agent and is recorded as such.
- Columns are matched by the header text of each figure, never by position in
  Table 4. Every cell keeps its page, row and column header.
- The six tool weights are typed once and compared with the text layer of
  p. 27.

Gates. Stage A stops, and no test is reported, if one fails:

- K1. The two routes agree in every cell (model name, value, ±).
- K2. Figure 10 has 20 rows, and each row has nine signal scores and one index,
  each with a ±. Figure 12 has 20 rows with three signal scores and one index.
- K3. For each of the 20 models of Figure 10, the index and its ± equal those
  of Figure 8. The same for Figure 12 against Figure 11.
- K4. Every keyed score is a whole number. If scores carry decimals, the bounds
  of §3.2 are recomputed for that precision before any test, and this is
  recorded as a departure.
- K5. The typed weights equal the text of p. 27 and add to 0.5.

## 5. Stage A: tests

All rounding tests use exact rational arithmetic. `g[a] = P[a] − M[a]`.

| # | Test | Definition |
|---|---|---|
| A1 | Stated weighted average | Row `a` fits if `\|g[a]\| ≤ 1`. Report `g` for each row, its range and mean, and the count of rows that fit. |
| A2 | Other rounding conventions | For each of the nine pairs of §3.2, the count of rows whose `g` lies in that pair's interval. Also the count with `\|g\| < 2`. |
| A3 | One constant | All rows fit `c` if `c` lies in `[max g − 1, min g + 1]`. Report that interval, or that it is empty, and the rows that set its two ends. |
| A4 | One ratio | Row `a` fits `r` if `r` lies in `[(P − ½)/(M + ½), (P + ½)/(M − ½)]`. Report the intersection over rows, or that it is empty. |
| A5 | Rounded tool weights | Tool weights `u` within ±0.0005 of Table 4, adding to 0.5, no constant. For one row the largest possible `M` is reached by adding 0.0005 to the three highest tool scores of the row and taking it from the three lowest. If any row still has `g − shift > 1`, no solution exists. The same with ±0.005. |
| A6 | Free tool weights | `u ≥ 0`, adding to 0.5, main weights 1, no constant: a linear program in six unknowns with the 40 inequalities `\|P[a] − M[a](u)\| ≤ 1`. Report whether it is feasible and the smallest and largest feasible value of each weight. Each reported end is solved again exactly from its active constraints and checked against all constraints. |
| A7 | Alignment Index | Row fits if `\|P − M\| ≤ 1` with weights 0.5, 0.25, 0.25. Report every difference. |
| A8 | Printed ± of the index | With normalised weights `w` and printed ± values `h[s]`: independent value `sqrt(Σ w²h²)`, fully dependent value `Σ w·h`. Report the printed ± of the index against both, as a ratio to the independent value, and the count of rows inside the two values, once as printed and once allowing ±0.5 on every printed ±. |

Added here, not in the plan:

| # | Test | Definition |
|---|---|---|
| A9 | All nine weights free | Nine weights `≥ 0` adding to 1, no constant. Feasibility and the range of each weight, as in A6. It says how far print alone constrains an explanation by other weights when the three main weights may move too. |
| A10 | Constant and ratio together | `J = r·M + c`. The range of `r` over the feasible set, and the range of `c`. It says how far print separates a shift from a stretch. |
| A11 | Order of the rows | Whether the rows of Figures 8 and 10 are in descending order of the printed index, and of Figures 11 and 12 in descending order of the Alignment Index. |

Statements in the running text of pp. 28 to 31 about these four figures are
listed after this document is frozen and checked against the keyed values.
They are marked as added after freezing.

Expectations that the plan did not contain:

- A2: no row fits under any of the nine pairs. The pair “signals down, index
  up” comes closest. A row with `g` exactly 2 fails it only because the upper
  end of [0, 2) is not reached, and the write-up will say so if it happens.
- A9: feasible, because nine free weights are many for 20 rows. I expect the
  feasible weights for the three main signals to stay near 2/7 and do not know
  how near.
- A10: the feasible `r` includes 1 and the feasible `c` includes 0.

## 6. Stage B: the released estimator

Needs `arena-rank` at commit `281c1e91d56bfbaf6868a3846d09b4026d253d95` and the
dataset `lmarena-ai/agent-arena-10k`. Both are fetched only after the user's
go-ahead. The revision and the hash of every fetched file are recorded.

- B1. Record with line numbers how `agent_leaderboard`, `index_scores` and
  `combine_scores` set the level of each signal and combine signals, and
  whether the weights equal Table 4 by signal name.
- B2. Run the authors' notebook steps on the release in an environment of its
  own. For every model compare the returned index with the weighted mean of the
  returned signal scores. “Equal” means a difference below 1e-6 index points.
- B3. A small made-up input in which one model lacks the process-control
  signal. Record that model's index and every other model's.
- B4. State what the code predicts for the gap of Figure 10.

The release cannot rebuild the paper's scores, and no result of B2 is compared
with Figure 10.

## 7. Stage C: the production boards

Needs the ten `agent*` configurations of `lmarena-ai/leaderboard-dataset`,
`full` split, at one recorded revision, fetched only after the user's
go-ahead.

- C1. For each publish date, an ordinary least-squares fit of the capability
  index on the Task Outcome index, the Tool Use index and raw steerability,
  with a constant. Report the three coefficients against 2/3.5, 0.5/3.5 and
  1000/3.5, the constant, the largest residual and the number of models. Dates
  before 2026-12-17 use the older set of signals and are fitted separately.
- C2. The same for Task Outcome on raw task completion and raw user
  satisfaction, against 500 and 500.
- C3. Each fitted constant across dates, with the dates at which it steps.
- C4. For the 20 printed models: printed index, printed signals and the Table 4
  mean of the printed tool signals against the 2026-12-17 boards. Means with
  standard errors, labelled as one day apart.
- C5. One attempt to find public leaderboard pages that show per-signal index
  values as Figure 10 does. If they exist, capture them together with that
  day's boards and repeat Stage A on the capture at full precision.
- C6. Verdict by the rules of §9.

## 8. Predictions

| # | Prediction | Falsified if | Seen before? |
|---|---|---|---|
| P1 | No printed row fits the stated weighted average within rounding; one constant in 2.15 to 3.00 fits all 20 | any row fits with no constant, or no single constant fits | yes |
| P2 | The Alignment Index fits in all 20 rows | any row misses by more than 1.0 | yes |
| P3 | Rounding of the printed tool weights cannot remove the gap | a solution exists within ±0.0005 per weight | yes |
| P4 | The released code returns an index equal to the weighted mean of its signal scores | any model differs by 1e-6 or more | the code was read, not run |
| P5 | On every board from 2026-12-17 on, the three block coefficients are within 0.001 of 2/3.5 and 0.5/3.5 and within 1 of 1000/3.5, with residuals under 0.5 points | a coefficient or residual falls outside | the 12-17 board only |
| P6 | The Tool Use index differs from the Table 4 mean of the printed tool signals by a small constant, under 5 points on average | the mean difference is near 17.7, or varies by model with a standard deviation above 5 | yes |
| P7 | The gap is a level constant, the same for every model on a given board | a same-day check shows a gap that grows with the score or varies by model beyond rounding | no |

P2 follows the bound of §3.2: a row fits up to and including 1.0. The plan's
wording was “misses by 1.0 or more”.

Things that would change the account: a sentence in the PDF or the posts that
defines a separate level for the index; a later arXiv version with different
figures, which would be audited beside v1; a change to `combine_scores` after
the pinned commit.

## 9. What each outcome will be taken to mean

- “The printed index is not the weighted average of the printed signals with
  Table 4's weights” is written only if A1 finds no fitting row and A2 finds
  none under any pair. If some rows fit, the write-up gives the count and
  makes no general statement.
- A constant that fits (A3) is reported as sufficient to give the print. It is
  never reported as the offset the pipeline uses.
- Three explanations are sorted at the end: other weights, a scale factor, a
  level constant. An explanation is “ruled out for the board of date D” only by
  a full-precision fit of that board (C1, C2, C5). From print alone the
  strongest wording is “not needed” or “needs weights far from Table 4”.
- If a level constant is what remains, the write-up says that separate
  anchoring of each board would produce it and that only the maintainers can
  confirm that it does.
- If Stage C cannot run, the write-up delivers Stages A and B and says what
  Stage C would have added.
- Every write-up says that a shift common to all rows changes no rank and that
  the estimates themselves were not tested.

## 10. Departures and stop rules

A departure from this document is recorded in the results, in a section of its
own, with its reason. Stop rules: three attempts at any step that will not run;
one attempt at the capture of C5.
