# Claim inventory

Paper: Arena Team, “Agent Arena: Large-Scale Randomized Controlled Trials for AI
Evaluation”, arXiv:2612.27331v1. Written on 2026-12-24, after the tests were
fixed in `PREREGISTRATION.md` and after the figures were read from the PDF. C1
to C4 come from the plan of 2026-12-22, a working note that is not published;
C5 to C12 were added while reading pp. 7, 16 and 27 to 31. The last column was
revised on the same day after a reader's review. The numbers C1 to C12 are
this inventory's own. The pre-registration also uses C1 to C6, for the tests
of its third stage, and those are other things.

The words under “How it can be checked” describe the method. *Deterministic*:
fixed inputs and stated rules, such as arithmetic on printed numbers, reading
or running code, or a fit to stored numbers. *Statistical*: needs data and an
estimate. *Partly* and *Not checkable here* say how far this audit could go:
the rest needs something that it did not have or that lies outside its scope.

| # | Claim | Where | How it can be checked | State on 2026-12-24, after the three stages |
|---|---|---|---|---|
| C1 | The Agent Arena Index is a weighted average of the per-signal index scores | §3.2, p. 7 | Deterministic: print (Stage A), released code (Stage B), published boards (Stage C) | Print: in none of the 20 rows of Figure 10 is the printed index the stated weighted average of the printed scores within rounding; it is 2.00 to 3.15 higher. Program: the released program returns the weighted average and adds nothing to the index (on the public sample, to within a trillionth of a point). Boards: on 14 of 15 published board dates the index follows its published groups with the stated weights of the three main signals and of the tool group, to within 0.000001; on 12 of them it is 1000 × the raw headline score plus a fitted offset of its own. Not seen: the nine signal scores behind a published index before rounding, for any day. The gap is described, not explained |
| C2 | The weights are 1, 1, 1 and six tool weights that add to 0.5 | Appendix C and Table 4, p. 27 | Deterministic | The six printed weights add to 0.500 and equal the weights of the released code by name. On 14 of the 15 published board dates the fitted multipliers of the three main signals and of the tool group equal the ones that the stated weights imply, to within 0.000001 and no finer. The board of 2026-12-17 does not meet that tolerance. The six tool weights could not be checked on the published boards because the six individual tool scores are absent |
| C3 | The Alignment Index uses 0.5, 0.25 and 0.25 | Appendix C, p. 27 | Deterministic | All 20 rows of Figure 12 pass the test with no constant (differences −0.75 to +0.75) |
| C4 | `arena-rank` implements the estimator behind the index | §5, p. 16 | Deterministic: read and run the code | Read and run. The program holds the weights of Table 4 and keeps the mean score of each signal's anchors, as §3.2 describes; it also takes a model exactly at the median, where the paper says above the median. For a model that has all nine signal scores, its index is their weighted mean with nothing added |
| C5 | A per-signal score is 1000/σ times (component score + offset); the offset is set to give mean 1000 at the first computation and then keeps the mean of an anchor set from one computation to the next | §3.2, p. 7 | Partly, from the published boards (Stage C) | Neither confirmed nor contradicted. The released program follows this rule, with the detail noted under C4. On the published boards the mean score of the models that the program's rule would pick changes by up to 0.63 points between consecutive boards, except from 2026-12-15 to 2026-12-17, where the tool signals changed and it changes by about 2.0 to 4.2 points; which models were the anchors is not in the files read |
| C6 | “The post-processing does not affect component rankings” | §3.2, p. 7 | Deterministic, by derivation | Holds for each signal: a positive scale and a shift keep every order. A shift common to all rows of the index changes no rank either |
| C7 | Figures 8 and 10 show the same index for the same 20 models, and Figures 11 and 12 likewise | pp. 28, 30, 31 | Deterministic | Equal in 20 of 20 rows, both pairs |
| C8 | The rank ranges follow the rule stated on p. 28 | p. 28; Figures 8, 9, 11 | Deterministic for the printed rows; models outside a figure are unknown | Figure 8: its 20 rows give the printed range in 18 rows, and the 2 others have a close comparison on the side that differs. Row 20 is printed with worst rank 20, which its own 20 rows give; counting a model of Figure 9 whose interval overlaps it would raise that to at least 21, and the rule does not say which models are counted. Figure 11: six worst ranks are one higher than its 20 rows give |
| C9 | Eighteen statements of the running text about Figures 8, 10, 11 and 12 | pp. 28, 29, 31 | Deterministic | 17 are consistent with the figures under the readings given in the results; 1 can be checked only in part |
| C10 | Table 4's weights make each tool signal's share of the variance of the tool-use aggregate proportional to how often that kind of operation occurs | Appendix C, p. 27 | Not checkable here: the frequencies and covariances are not printed | Not tested |
| C11 | `arena-rank` on the 10,000-session release approximates the leaderboard scores with Pearson 0.862 and Spearman 0.876 | §5, p. 16 | Statistical | Out of scope. As a by-product, the notebook's own comparison (production board of 2026-12-12, 26 models on both) gives 0.860 and 0.884 in this run; the paper does not name the board or the models |
| C12 | The printed ± are confidence intervals of the scores | Figures 8 to 12 | Statistical | Out of scope. Stage A only describes how the ± of the index relates to two reference values worked out from the ± of its signals |

### Follow-up checks on 2026-12-25

The table records the original checks of 2026-12-24. The following
comparisons were added after seeing those results.

- **C1 and C2.** The whole-number labels alone permit a common addition,
  a multiplier or substantially different weights. If Figure 8's dots
  represent the index to within 0.10 point and the signals were rounded
  to the nearest integer, even the best common set of nine weights, taken as
  nonnegative shares of their sum, misses by 0.625281 point in the worst row,
  more than the 0.60 allowed. If all nine signals were rounded down, 0.011307
  point per dot would be enough for nine free shares, which are then not
  excluded; six tool weights alone fail whether the nine signals were all
  rounded to nearest, all down or all up. An addition and a multiplier each
  remain possible in each of these three cases. Drawing accuracy is an
  assumption, and the paper does not say how the signals were rounded. See
  §4.1 of the report.
- **C2.** On 17 December, 74 of 75 models share the same offset within
  0.000001 point at the stated slopes. MiniMax-M4 is the exception.
  The original fits keep all rows. On 18 and 22 November, the raw series
  fits a five-signal average including Tool Hallucination, whereas the
  index fits four signals plus an offset. See §9.
- **C3.** In Figure 7a the heights draw the three signals of the Alignment
  Index more finely than Figure 12 prints them, without naming the models.
  For 17 of the 20 rows exactly one of the 73 drawn models has three heights
  whose stated weighted mean lies within 0.0001 point of the row's dot in
  Figure 11, each of the 17 within 0.000005 point; the search used neither
  the labels of Figure 12 nor Figure 8, and it assumes the stated weights. In
  these 17 rows each of the 51 labels is the whole number nearest to the
  drawn value, and for the 12 models that are also in Figure 8 the horizontal
  position in Figure 7a agrees with the Figure 8 dot rounded to two decimals,
  to within 0.00001 point. See §4.1 of the report.
- **C8.** Using the ends of the drawn bars in Figure 8, the rule gives
  all 20 printed rank ranges among those 20 models. The population used
  for ranking is still unknown. See §6.

The first claim to test was C1, because it is deterministic, needs no data
beyond the PDF, and decides what the later stages are asked.
