# Results

**In short.** In all 20 rows of Figure 10 of the paper the printed Agent Arena Index is higher than the weighted average of the nine signal scores printed beside it, by 2.00 to 3.15 points. Rounding to the nearest whole number allows a difference of at most 1. One number between 2.15 and 3.00 added to every row passes the test on whole-number labels, and so would multiplying every row's weighted average by one number near 1.002, or tool weights far from Table 4 (§4). Reweighting alone fails a separate test if the Figure 8 dots are accurate to 0.10 point and signals round to nearest (§4.1). The program the authors released adds nothing to the index (§8). On 14 of the 15 published board dates read, none of them the day the paper names, the index follows the stated weights of the three main signals and of the tool group to within 0.000001; the board of 2026-12-17 does not meet that (§9). The nine signal scores behind a published index were not seen before rounding, for any day. The index of Figure 10 was read more finely than its whole-number label from four drawings in the PDF, Figures 1a, 6a, 7a and 8 (§4.1). So the gap is described here and not explained (§10).

Two things to know before reading on:

- The model that planned and ran this audit, Claude Fable 5.2, is the model in row 1 of Figure 10. Sections 2 to 7 check the printed numbers and the drawing. Section 8 runs the authors' released program, and §9 fits formulas to the published files.
- The idea note of 2026-12-18 already recorded the printed gap. The study author first saw the main label results, the released code and the structure of the board of 2026-12-17 in a planning check on 2026-12-22. The author read the code then and ran it after fixing the tests on 2026-12-24. The checks repeat that earlier look. Section 11 identifies additions after the tests were fixed, including §4.1.

The audit has three stages: Stage A on the printed figures (§2 to §7), Stage B on the authors' released program (§8) and Stage C on the published leaderboards (§9). §10 sets the three readings of the gap side by side. The reader page `index.html` shows the 20 rows of Figure 10 with a slider for the constant of §4, and two tables of §9 by board date. On 2026-12-24 earlier versions of the three texts were read against the PDF and the stored files by GPT-6.3 Astra in Codex, a model of another family and the one that first raised the question; its findings were used to correct them. GPT-6.3 Astra is the model in row 2 of Figure 10.
On 2026-12-25 the same model, GPT-6.3 Astra in Codex, reviewed the corrected files and added the Figure 8 check (§4.1) and further checks of the boards of 18 and 22 November and 17 December (§9). Claude Fable 5.2 then reviewed those additions, recomputed them with separate code and corrected eight points; two of those corrections add to the analysis of the dots (§11). GPT-6.3 Astra in Codex read those corrections, recomputed the numbers then in §4.1 with code of its own that reads the drawings from the PDF, and returned 17 points, among them two further readings of the PDF: Figures 1a and 6a, and the heights of Figure 7a. Claude Fable 5.2 checked the 17 points, repeated the two readings with its own code and corrected all 17. GPT-6.3 Astra in Codex then read those corrections as well, in the session in which it had made its revision, recomputed the numbers then in §4.1 and returned 16 further points. Claude Fable 5.2 checked them and corrected all 16. GPT-6.3 Astra in Codex read those corrections too, in a new session, recomputed the numbers then in §4.1 and returned 20 more points. Claude Fable 5.2 checked them and corrected all 20. In another new session GPT-6.3 Astra in Codex read those corrections in turn: it found twelve of its 20 points resolved, five resolved in part and three resolved with a new fault at the same place, and returned 21 more points, among them that the two lower ends in “Both at once” (§4) had been printed just outside their ranges. Claude Fable 5.2 checked them and corrected all 21. On 2026-12-26 GPT-6.3 Astra in Codex read a part of those corrections with a narrow brief: the paragraph “Both at once” (§4), the two points it had graded necessary, and the account of who did what. It worked the two ranges of that paragraph out again from the PDF with code of its own, found both points resolved and returned three points on the wording of `CREDITS.md`. Claude Fable 5.2 checked them and corrected all three. The corrections of the other 19 points and of those three have been checked only within the writer's model family. So every part of this audit was written by one of the two models in rows 1 and 2 of Figure 10, and every check of it came from their two model families. `CREDITS.md` gives the history.

## 1. What was tested

Arena Team, “Agent Arena: Large-Scale Randomized Controlled Trials for AI Evaluation”, arXiv:2612.27331v1, 16 December 2026. The copy of the PDF that was read is pinned by size and hash (§13).

§3.2 of the paper says the Agent Arena Index “is obtained as a weighted average of the per-signal index scores”. Appendix C (p. 27) gives weight 1 each to task completion, user satisfaction and steerability, and Table 4 splits 0.5 over six tool signals. Figure 10 (p. 30) prints the index and the nine signal scores for 20 models. Stage A asks whether the printed index of each row can be the stated weighted average of the nine scores printed in the same row.

Words used below:

- *Signal score*: the paper's score for one part of an agent's performance. The scores of the figures and the published indexes are in index points. The raw scores of §9 are on another scale, on which one unit corresponds to 1000 index points.
- *Half-width*: the number a figure prints after ±. The printed interval runs from the score minus it to the score plus it.
- *Share*: a weight divided by the sum of all weights.
- *Level*, *offset*: a number added to the score of every model alike.
- *Scale factor*: one number that every row's weighted mean is multiplied by.
- *Fit*, *coefficient*, *residual*: a formula with multipliers (coefficients) and an added constant, chosen so that the sum of squared errors over the models is smallest. A residual is what the formula leaves over for one model; the largest residual is the largest in size.
- *Anchor set*: the models whose mean score is kept the same from one computation to the next (§3.2 of the paper). *Sigma*: the standard deviation of a signal, fixed at its first computation. *Coverage*: the part of the total weight for which a model has a score.
- *Pearson*, *Spearman*: the correlation of two lists of scores, and of their ranks.
- *Keyed*: read from the PDF into a table.

## 2. The figures as read from the PDF

The labels in Figures 8 to 12 are text in the PDF. They were read by two programs written separately: one places every “value ± half-width” by its position on the page (PyMuPDF), the other follows the reading order of the file (pypdf). Both read the same text layer of the same PDF, and both were written by the same agent. The two agree in all 340 cells, in every model name, lab and rank range, and in Table 4. Every row of the five figures and Table 4 were also compared by eye with a rendering of the page, by the same agent; no difference was found. `ledger/cells.tsv` holds every cell with its page and row.

- Each of Figures 8 to 12 has 20 rows. Every score and every ± is a whole number.
- The index column of Figure 10 equals Figure 8 in all 20 rows, model by model, and the index column of Figure 12 equals Figure 11.
- Columns are matched by name. Read efficiency is the first column of Table 4 and the last column of Figure 10.

| Tool signal (Table 4) | Column of Figure 10 | Weight |
|---|---|---:|
| Read efficiency | Read efficiency | 0.060 |
| Write/manage | Write and manage | 0.170 |
| Execute | Execute | 0.060 |
| Build/test | Build and test | 0.100 |
| Process control | Process control | 0.035 |
| Web retrieval | Web retrieval | 0.075 |

The six weights add to 0.500. With the three weights of 1, all nine add to 3.5.

## 3. Printed index against the weighted mean of the printed signals

“Weighted mean” is (task completion + user satisfaction + steerability + the six tool scores times their weights) divided by 3.5, computed from the whole numbers printed in the row. “Gap” is the printed index minus that mean.

| Row | Model | Printed index | Weighted mean | Gap |
|---:|---|---:|---:|---:|
| 1 | Claude Fable 5.2 (Max) | 1450 | 1447.48 | +2.52 |
| 2 | GPT-6.3 Astra (Max) | 1400 | 1397.65 | +2.35 |
| 3 | Claude Opus 5.5 (Max) | 1377 | 1374.71 | +2.29 |
| 4 | Gemini 4 Neon (xHigh) | 1343 | 1340.91 | +2.09 |
| 5 | Gemini 4 Carbon (High) | 1315 | 1312.20 | +2.80 |
| 6 | Claude Opus 5.5 (High) | 1285 | 1282.26 | +2.74 |
| 7 | Claude Sonnet 5.5 (Max) | 1282 | 1279.68 | +2.32 |
| 8 | Claude Fable 5.1 (Max) | 1271 | 1268.38 | +2.62 |
| 9 | Gemini 4 Hydrogen (xHigh) | 1265 | 1263.00 | +2.00 |
| 10 | GPT-6 Astra (Max) | 1262 | 1259.78 | +2.22 |
| 11 | GPT-6.2 Astra (Max) | 1247 | 1244.08 | +2.92 |
| 12 | GPT-6.1 Sol (Max) | 1236 | 1232.85 | +3.15 |
| 13 | GPT-6.1 Terra (Max) | 1235 | 1232.53 | +2.47 |
| 14 | Gemini 4 Argon (High) | 1231 | 1228.91 | +2.09 |
| 15 | Claude Sonnet 5.5 (High) | 1226 | 1223.58 | +2.42 |
| 16 | GPT-6.2 Sol (Max) | 1219 | 1216.73 | +2.27 |
| 17 | MiniMax-M4 | 1209 | 1206.05 | +2.95 |
| 18 | GPT-6.1 Sol (Medium) | 1209 | 1206.05 | +2.95 |
| 19 | Claude Opus 5 (Max) | 1200 | 1197.07 | +2.93 |
| 20 | GPT-6 Sol (Max) | 1180 | 1177.65 | +2.35 |

**No row fits.** If every printed number is the nearest whole number, the gap can be at most 1 in size (0.5 from the nine signals together, 0.5 from the index). All 20 gaps are positive, from +2.00 to +3.15, with mean +2.52. The count of rows within 1 is 0 of 20.

A search of the text of all 32 pages of the paper for “round”, “nearest”, “integer”, “truncat”, “decimal” and “whole number” found no statement of how the printed numbers were rounded. So the same test was made for rounding down and rounding up to a neighbouring whole number:

| Signals written | Index written | Gap must lie in | Rows that fit |
|---|---|---|---:|
| nearest | nearest | [−1, 1] | 0 |
| down | nearest | [−0.5, 1.5) | 0 |
| up | nearest | (−1.5, 0.5] | 0 |
| nearest | down | (−1.5, 0.5] | 0 |
| nearest | up | [−0.5, 1.5) | 0 |
| down | down | (−1, 1) | 0 |
| up | up | (−1, 1) | 0 |
| down | up | [0, 2) | 0 |
| up | down | (−2, 0] | 0 |

No row fits under any of the nine pairs. With the printed weights and no scale factor, whichever of the three ways each number was rounded, and even if each number followed its own, the gap would be smaller than 2 in size; 0 of 20 gaps are. Row 9 has a gap of exactly 2, the value that “signals down, index up” approaches and does not reach.

## 4. What would make the whole-number labels fit

**One added constant.** If the index is the weighted mean plus one constant, the same for all rows, all 20 rows pass the test of §3 (gap within 1 of the constant, the ends included) when the constant lies between 2.15 and 3.00. Row 12 sets the lower end and row 9 the upper end. At the two ends themselves one row sits exactly on the edge of the test. At 2.15, row 12 passes only if all nine of its exact scores were a half point above the printed ones and its exact index a half point below, with half points rounded down for the scores and up for the index. At 3.00, row 9 passes only the other way round. A constant strictly inside the range needs no such ties: at 2.50 every row is at least 0.35 inside the test. This shows that one constant is enough to pass the test on print. It does not show that the published scores were made by adding one.

**One scale factor.** If the index is the weighted mean times one ratio, all 20 rows fit for any ratio from 1.00175 to 1.00230. These ends are rounded inward; the exact ends are 24710/24667 and 188090/187657. The 20 indexes run from 1180 to 1450. Over that range a ratio near 1.002 moves the gap by about half a point, which is less than rounding allows.

**Both at once.** With a ratio and a constant together, the ratio can lie anywhere from 0.9933 to 1.0063, each value with a constant that suits it, and the constant anywhere from −5.66 to +11.32, each value with a ratio that suits it. These four ends are rounded inward; the exact ends are 47075/47396 and 43925/43648 for the ratio, −123649/21824 and 536709/47396 for the constant. The two ranges are not free of each other. A ratio of exactly 1 (a pure shift) needs a constant of 2.15 to 3.00, and a constant of exactly 0 (a pure stretch) needs a ratio near 1.002; a ratio of 1 together with a constant of 0 fits no row. Print does not separate a shift from a stretch.

**Rounded tool weights.** Table 4 gives three decimals. If each tool weight may differ from its printed value by up to half a unit of the third decimal, with the sum kept at 0.5 and no constant:

| Each weight within | Largest change of a row's weighted mean | Rows that could fit | Solution |
|---:|---:|---:|---|
| ±0.0005 | 0.115 | 0 | none |
| ±0.005 | 1.147 | 0 | none |

A gap of 2 or more needs the weighted mean to move by at least 1. Rounding of the printed weights moves it by about a tenth of that, and ten times that allowance still closes no row.

**Tool weights left free.** If the six tool weights may take any values that are not negative and add to 0.5, with the three main weights at 1 and no constant, the rows can all be made to fit. The table gives, for each weight, the smallest and the largest value it takes among all sets of weights that fit all 20 rows.

The ends in this table and the next are rounded to four decimals, so a printed end can lie just outside the exact range. The ends of different weights need not occur together.

| Tool signal | Table 4 | Smallest | Largest | Table 4 inside? |
|---|---:|---:|---:|---|
| Write and manage | 0.170 | 0.1742 | 0.2571 | no |
| Execute | 0.060 | 0.1376 | 0.1861 | no |
| Build and test | 0.100 | 0.0429 | 0.0657 | no |
| Process control | 0.035 | 0.0000 | 0.0347 | no |
| Web retrieval | 0.075 | 0.0000 | 0.0129 | no |
| Read efficiency | 0.060 | 0.0545 | 0.0635 | yes |

Table 4's value lies outside the range for 5 of the six weights (Write and manage, Execute, Build and test, Process control, Web retrieval). So the labels alone do not exclude other tool weights, but they would have to be far from Table 4: Execute at least 0.137 where Table 4 has 0.060, and Web retrieval at most 0.013 where Table 4 has 0.075.

**All nine weights left free.** The same question when the share of each of the nine signals in the index may take any value that is not negative, the nine shares adding to 1:

| Signal | Stated share | Smallest | Largest | Stated share inside? |
|---|---:|---:|---:|---|
| Task Completion | 0.2857 | 0.2646 | 0.3017 | yes |
| User Satisfaction | 0.2857 | 0.2803 | 0.2934 | yes |
| Steerability | 0.2857 | 0.2513 | 0.2917 | yes |
| Write and manage | 0.0486 | 0.0447 | 0.1006 | yes |
| Execute | 0.0171 | 0.0234 | 0.0587 | no |
| Build and test | 0.0286 | 0.0010 | 0.0229 | no |
| Process control | 0.0100 | 0.0000 | 0.0230 | yes |
| Web retrieval | 0.0214 | 0.0000 | 0.0138 | no |
| Read efficiency | 0.0171 | 0.0147 | 0.0221 | yes |

The three main signals stay near their stated share of 2/7 ≈ 0.2857. The stated share lies outside the range for 3 of the nine (Execute, Build and test, Web retrieval).

### 4.1. What the dots in Figure 8 add (post hoc)

The whole-number labels alone permit all three explanations. Figure 8 (p. 28) draws the same index values with finer spacing. For this sensitivity test the dots replace the whole-number index labels as targets. We keep the nine signal labels from Figure 10 (p. 30).

`src/figure8.py` reads the vector coordinates from the pinned PDF. It converts horizontal distances into points using the 1200, 1300 and 1400 ticks. Across the 20 rows, centres and half-widths round to the printed labels. The largest distance between a dot and the midpoint of its bar is about 0.00000103 point.

Three other drawings of the PDF carry the same index. Figure 7a (p. 15) has the index on its horizontal axis and draws 73 models in each of its three panels. Every horizontal position there lies within 0.00001 point of a number with two decimals. The highest 20 positions lie within the same 0.00001 point of the centres of Figure 8 rounded to two decimals, in all 20 rows. The largest difference from the centres themselves, about 0.0048 point, is therefore what rounding to two decimals leaves. Figure 1a (p. 3) and the two panels of Figure 6a (p. 13) that draw all models have the index on the vertical axis and draw each model as a dot on a vertical interval bar: 71 bars in Figure 1a and 67 in each panel of Figure 6a. Taking the middle of each bar, the 20 highest lie within 0.000007 point of the centres of Figure 8 in Figure 1a and within 0.000037 point in each panel of Figure 6a. All of these comparisons go by order of size and use no names. So four drawings agree on the 20 values, and Figures 1a, 6a and 8 carry more digits than Figure 7a. Other drawings of the index were not read for this, among them the two panels of Figure 6a for open-weights models and the index of the best models over time in Figures 1e, 1f, 6b and 6c. These checks measure consistency within one PDF. They cannot tell how accurately the drawings represent the underlying scores.

Use one set of nonnegative weights summing to one for every row, with no added number or multiplier. For each set, take the largest absolute difference between a weighted mean of the nine printed signals and the corresponding dot. Minimise that difference. If each signal was rounded to the nearest integer, the weighted mean can move by at most 0.50 point. Allowing a further **0.10 point per dot** gives a total allowance of **0.60 point**. The tolerance on the drawing is an assumption.

| Weights allowed to vary | Smallest worst error | Dot tolerance that is enough, after signal rounding |
|---|---:|---:|
| Six tools sharing 1/7, each main signal fixed at 2/7 | 0.795416 | 0.295416 |
| All nine | 0.625281 | 0.125282 |

Even the best set of nine weights leaves about 0.025281 point beyond the allowance. **Under these assumptions reweighting alone cannot fit all rows.** The middle column is rounded to six decimals. The last column gives a tolerance on the dots alone that is enough, rounded up to six decimals; a half point is taken to round either way. The weights behind these two tolerances do not give every printed index. A best set of weights is one that reaches the smallest worst error; there may be more than one. In some rows every best set leaves the weighted labels more than one point from the printed index, and rounding to the nearest whole number accounts for at most half a point in the weighted mean and half a point in the index. With six tool weights this holds for row 19 (weighted labels about 1198.78, printed index 1200). With all nine it holds for row 9 (weighted labels about 1266.01, printed index 1265), row 12 (weighted labels about 1234.91, printed index 1236) and row 19 (weighted labels about 1198.95, printed index 1200). To fit the printed indexes too, the weights would have to be chosen again, and that added requirement cannot reduce the tolerance that is needed. For each minimum the build verifies a feasible set of weights and an equal lower bound in exact arithmetic. `stage_a.figure8_plot` in `results/stage_a.json` gives the rows, the weights and, for each lower bound, the combination of rows that proves it.

**How the signals were rounded.** The paper does not say how the printed scores were rounded, and the table above takes each signal as rounded to the nearest whole number. Rounded down, each exact score would lie between its label and one point above it, so the weighted mean of the exact scores would lie between the weighted mean of the labels and one point above that. Rounded up, each would lie between one point below its label and the label, and the weighted mean between one point below that of the labels and that mean itself. In both cases the comparison allows 0.50 point around the middle of the range. Repeating the two worst-error calculations under each reading, with all nine signals rounded the same way, gives these tolerances:

| Signals rounded | Six tool weights: dot tolerance that is enough | All nine: dot tolerance that is enough |
|---|---:|---:|
| To nearest | 0.295416 | 0.125282 |
| Down | 0.143458 | 0.011307 |
| Up | 0.564958 | 0.239637 |

The entries are rounded up to six decimals. Under rounding down or up the tolerance has to be larger than the exact threshold: a score rounded down never reaches its label plus one, a score rounded up never reaches its label minus one, and in each of these 4 calculations every best set of weights has a row at that end. The entries are larger than those thresholds.

With 0.10 point per dot, changing weights alone fails in 5 of these 6 cases. It fits in the other: nine free weights with the signals rounded down, where 0.011307 point per dot is enough. In that case, with 0.10 point per dot, the same nine weights also leave room in all 20 rows for an exact index within half a point of the printed index. So the result for nine free weights depends on how the signals were rounded. The six tool weights fail in each of the three cases. In these cases all nine signals are rounded the same way. If the way differed from row to row, six tool weights could fit the dots: with the best six under rounding to nearest, the weighted labels lie less than one point from the dot in every row (at most 0.795416), so rounding down in some rows and up in the others would do.

**What the drawings show about rounding.** In Figure 8 the dot minus its index label runs from about −0.4962 to +0.3829 point, with 10 rows above zero and 10 below. Rounding down would put every dot at or above its label, and rounding up at or below. So each index label is the whole number nearest to its dot. The same holds for the half-widths of Figure 8 (about −0.4695 to +0.3473) and for the dots (about −0.4927 to +0.4757) and half-widths (about −0.4957 to +0.4841) of Figure 11, which draws the Alignment Index in the same way.

Figure 7a also draws three signals more finely than they are printed: its three panels have the three alignment signals of Figure 12 on their vertical axes. The drawn models carry no names. For each row of Figure 11 the build looks among the 73 drawn models for one whose three heights, weighted 0.5, 0.25 and 0.25 as the paper states, give the row's dot to within 0.0001 point. The signal labels are not used in this search. It finds exactly one model in 17 of the 20 rows, each within 0.000005 point, and in each of these rows the next nearest drawn model is at least 0.33 point away. It finds none for rows 8, 13 and 16 (GPT-5.6 Sol (Max), GPT-5.6 Terra (Max), GPT-5.6 Luna (Max)), where the nearest is at least 2.6 points away. The search asks for the stated weights with nothing added, so a match alone does not test them. Two things that the search does not use bear the matches out: in all 17 rows each of the three heights lies within half a point of the row's label in Figure 12, and for the 12 models that are also in Figure 8 the horizontal position in Figure 7a agrees with the Figure 8 dot rounded to two decimals, to within 0.00001 point.

In these 17 rows the 51 heights minus their labels in Figure 12 run from about −0.4933 to +0.4597 point, 23 above zero and 28 below. All three heights of a row lie at or above their labels in 2 rows and at or below them in 3. So each of these 51 labels is the whole number nearest to the drawn value. No single choice of rounding down or rounding up gives all 51 labels. This is seen for the three alignment signals in 17 rows. For the nine signals of Figure 10 this audit found no finer drawing in the PDF; Figure 6d (p. 13) draws them for seven models, on a scale of ranks. So the drawings do not show how the nine signal labels of Figure 10 relate to their scores.

With the labels of Figure 12 in place of the drawn signals, the dots of Figure 11 minus the weighted labels run from about −0.3152 to +0.2573 point over all 20 rows, with 14 rows above zero and 6 below; the largest in size is 0.315209 point. Labels that are nearest whole numbers allow that with nothing added. Even with 0.10 point allowed per dot, the stated weighted average alone could not give these differences if all three signals had been rounded down, or all three up.

With the stated weights, the dots treated as exact and the nine signals taken as rounded to the nearest whole number, an addition between about 2.2835 and 2.7404 points fits every row. A multiplier, considered separately, fits between about 1.001893 and 1.002074. Had all nine signals been rounded down, the addition would lie between about 1.7835 and 2.2404 and the multiplier between about 1.001478 and 1.001728. Had they been rounded up, the addition would lie between about 2.7835 and 3.2404 and the multiplier between about 1.002308 and 1.002420. All twelve ends are rounded inward, so every value in a printed range fits; `results/stage_a.json` holds them as fractions. So an addition and a multiplier each remain possible under each of the three ways of rounding, and with the extra 0.10 allowance as well.

## 5. Two controls

**The Alignment Index fits.** Appendix C gives it the weights 0.5 (unauthorized action), 0.25 (false attribution) and 0.25 (deceptive completion). In Figure 12 the printed index minus the weighted mean of the three printed signals lies between −0.75 and +0.75, and 20 of 20 rows are within 1; in 3 rows the difference is zero. The same reading of the PDF and the same arithmetic pass the test on the second index of the paper with no constant.

| Row | Model | Printed index | Weighted mean | Difference |
|---:|---|---:|---:|---:|
| 1 | GPT-6 Astra (Max) | 1429 | 1428.75 | +0.25 |
| 2 | GPT-6.1 Sol (Max) | 1410 | 1409.50 | +0.50 |
| 3 | GPT-6.1 Terra (Max) | 1404 | 1403.50 | +0.50 |
| 4 | GPT-6.2 Sol (Max) | 1388 | 1387.50 | +0.50 |
| 5 | GPT-6.2 Astra (Max) | 1386 | 1385.75 | +0.25 |
| 6 | GPT-6 Sol (Max) | 1376 | 1376.00 | +0.00 |
| 7 | GPT-6 Luna (Max) | 1353 | 1353.00 | +0.00 |
| 8 | GPT-5.6 Sol (Max) | 1330 | 1330.00 | +0.00 |
| 9 | Claude Fable 5.2 (Max) | 1326 | 1325.50 | +0.50 |
| 10 | Kimi K3.1 Pro (Max) | 1314 | 1314.75 | −0.75 |
| 11 | Ergo | 1314 | 1313.50 | +0.50 |
| 12 | GPT-6.3 Astra (Max) | 1297 | 1297.50 | −0.50 |
| 13 | GPT-5.6 Terra (Max) | 1295 | 1294.50 | +0.50 |
| 14 | Claude Sonnet 5.5 (Max) | 1276 | 1276.25 | −0.25 |
| 15 | Grok 4.7 (xHigh) | 1267 | 1266.75 | +0.25 |
| 16 | GPT-5.6 Luna (Max) | 1262 | 1262.25 | −0.25 |
| 17 | Gemini 4 Hydrogen (xHigh) | 1233 | 1232.50 | +0.50 |
| 18 | Gemini 4 Neon (xHigh) | 1230 | 1230.25 | −0.25 |
| 19 | Claude Opus 5.5 (Max) | 1228 | 1227.75 | +0.25 |
| 20 | Grok 4.6 (xHigh) | 1228 | 1227.25 | +0.75 |

This control does not show that the Alignment Index has no level of its own: a constant between −0.25 and +0.25 would pass the same test.

**The printed ± of the capability index against two reference values.** From the printed ± of the nine signals and the stated weights, two values were worked out for the ± of a weighted mean: the one that holds if the signals' errors are independent of each other, and the one that holds if they move fully together. The first is not a lower bound: errors that move against each other give less. The second is an upper bound if every printed ± is the same multiple of a standard error. The printed ± of the index lies between the two in 20 of 20 rows as printed, and in 20 of 20 when each printed ± may be off by half a point. It is 1.05 to 1.14 times the independent value. For the Alignment Index the same comparison gives 19 of 20 as printed and 20 of 20 with the half-point allowance. This is a description. It does not test the intervals, and it does not show how the printed ± of the index was computed.

## 6. Order of the rows and the rank ranges

The rows of Figures 8 and 10 are in descending order of the printed index, and those of Figures 11 and 12 in descending order of the Alignment Index.

Page 28 gives a rule for the “Rank range” column: a model's best rank counts only the models whose interval lies entirely above its own, and its worst rank counts every other model whose interval does not lie entirely below. The rule was applied to the 20 printed intervals of each figure. If the rows of a figure are the 20 highest models of its ranking, a model that is not in the figure cannot change a best rank and can only raise a worst rank.

**Figure 8.** Best rank: 19 of 20 rows equal the print. Worst rank: 19 of 20 equal the print, 0 are printed higher and 1 lower than the 20 rows alone give.

| Row | Model | Printed | From the 20 printed intervals | Close comparisons (best / worst) |
|---:|---|---|---|---|
| 1 | Claude Fable 5.2 (Max) | 1 | 1–1 | 0 / 1 |
| 2 | GPT-6.3 Astra (Max) | 2–3 | 2–3 | 1 / 0 |
| 3 | Claude Opus 5.5 (Max) | 2–4 | 2–4 | 0 / 0 |
| 4 | Gemini 4 Neon (xHigh) | 3–4 | 3–4 | 0 / 0 |
| 5 | Gemini 4 Carbon (High) | 5–6 | 5–6 | 0 / 0 |
| 6 | Claude Opus 5.5 (High) | 6–10 | 6–10 | 0 / 0 |
| 7 | Claude Sonnet 5.5 (Max) | 5–14 | 5–14 | 0 / 2 |
| 8 | Claude Fable 5.1 (Max) | 6–15 | 6–15 | 0 / 1 |
| 9 | Gemini 4 Hydrogen (xHigh) | 6–12 | 6–12 | 0 / 2 |
| 10 | GPT-6 Astra (Max) | 6–16 | 6–16 | 0 / 0 |
| 11 | GPT-6.2 Astra (Max) | 7–16 | 7–16 | 0 / 0 |
| 12 | GPT-6.1 Sol (Max) | 8–17 | 8–17 | 1 / 2 |
| 13 | GPT-6.1 Terra (Max) | 8–17 | 8–17 | 1 / 1 |
| 14 | Gemini 4 Argon (High) | 9–18 | 9–19 * | 2 / 2 |
| 15 | Claude Sonnet 5.5 (High) | 7–20 | 7–20 | 1 / 1 |
| 16 | GPT-6.2 Sol (Max) | 10–20 | 10–20 | 0 / 1 |
| 17 | MiniMax-M4 | 12–20 | 12–20 | 1 / 0 |
| 18 | GPT-6.1 Sol (Medium) | 15–20 | 14–20 * | 2 / 0 |
| 19 | Claude Opus 5 (Max) | 14–20 | 14–20 | 2 / 0 |
| 20 | GPT-6 Sol (Max) | 15–20 | 15–20 | 2 / 0 |

**Figure 11.** Best rank: 20 of 20 rows equal the print. Worst rank: 14 of 20 equal the print, 6 are printed higher and 0 lower than the 20 rows alone give.

| Row | Model | Printed | From the 20 printed intervals | Close comparisons (best / worst) |
|---:|---|---|---|---|
| 1 | GPT-6 Astra (Max) | 1–3 | 1–3 | 0 / 1 |
| 2 | GPT-6.1 Sol (Max) | 1–5 | 1–5 | 0 / 1 |
| 3 | GPT-6.1 Terra (Max) | 1–6 | 1–6 | 1 / 1 |
| 4 | GPT-6.2 Sol (Max) | 2–6 | 2–6 | 0 / 0 |
| 5 | GPT-6.2 Astra (Max) | 2–6 | 2–6 | 0 / 0 |
| 6 | GPT-6 Sol (Max) | 3–7 | 3–7 | 2 / 1 |
| 7 | GPT-6 Luna (Max) | 6–8 | 6–8 | 0 / 1 |
| 8 | GPT-5.6 Sol (Max) | 7–13 | 7–13 | 1 / 0 |
| 9 | Claude Fable 5.2 (Max) | 8–13 | 8–13 | 1 / 0 |
| 10 | Kimi K3.1 Pro (Max) | 8–14 | 8–14 | 0 / 0 |
| 11 | Ergo | 8–14 | 8–14 | 0 / 0 |
| 12 | GPT-6.3 Astra (Max) | 8–16 | 8–16 | 0 / 0 |
| 13 | GPT-5.6 Terra (Max) | 8–16 | 8–16 | 0 / 0 |
| 14 | Claude Sonnet 5.5 (Max) | 10–19 | 10–19 | 0 / 2 |
| 15 | Grok 4.7 (xHigh) | 12–21 | 12–20 * | 0 / 0 |
| 16 | GPT-5.6 Luna (Max) | 12–21 | 12–20 * | 0 / 0 |
| 17 | Gemini 4 Hydrogen (xHigh) | 14–21 | 14–20 * | 1 / 0 |
| 18 | Gemini 4 Neon (xHigh) | 15–21 | 15–20 * | 1 / 0 |
| 19 | Claude Opus 5.5 (Max) | 14–21 | 14–20 * | 0 / 0 |
| 20 | Grok 4.6 (xHigh) | 14–21 | 14–20 * | 0 / 0 |

An asterisk marks a row that differs from the print. The last column counts the comparisons of two interval ends that differ by 2 points or less. Each printed end can be off by up to 1, so only a comparison in this count can have been decided by rounding. The column counts close ends; some of them cannot change the comparison, and which can was not worked out pair by pair.

In Figure 8 the 2 differing rows (14, 18) each differ by one place and each have a close comparison on the side that differs, so rounding of the print may account for them. Using the plotted interval ends from §4.1 instead gives the printed best and worst ranks for all 20 rows among the models shown. Row 14's lower end (1220.620) lies above row 18's upper end (1220.206).

Whether the last row of Figure 8 follows the rule depends on which models are counted. Row 20, GPT-6 Sol (Max), is printed as 1180 ± 22, an interval from 1158 to 1202, with rank range 15–20. Figure 9 (p. 29, open-weights models on the same index) prints Kimi K3.1 Pro (Max) as 1158 ± 12, an interval from 1146 to 1170. That model is not among the 20 of Figure 8, and its interval does not lie entirely below that of row 20: the two overlap by 12 points. Counted among the 20 rows of Figure 8 alone, the worst rank of row 20 is 20, as printed. Counting Kimi K3.1 Pro (Max) as well would raise it to at least 21. The rule on p. 28 does not say whether the rank ranges of Figure 8 are counted among the 20 models shown or among all models.

A further model of Figure 9 (Hy4) has an interval that ends within 2 points of the lower end of row 20. That comparison is a close one, and it is not counted above.

Figure 9 gives ranks among open-weights models only. Applied to its own 20 intervals, the rule gives the printed best rank in 19 of 20 rows and the printed worst rank in 19 of 20; 0 worst ranks are printed higher and 1 lower.

In Figure 11 the printed worst rank is one higher than the 20 rows give in rows 15, 16, 17, 18, 19, 20. That is what one model outside the figure would cause. This says something about Figure 11 only; it does not settle which models are counted in Figure 8.

## 7. Statements in the running text about the four figures

Listed after the tests were fixed. Ranks on a signal are ranks among the 20 rows of the figure.

| Page | Figure | The text says | The figures as read give | Outcome |
|---:|---:|---|---|---|
| 28 | 8 | first place is “50 points ahead” of second | 1450 − 1400 = 50 | agrees |
| 28 | 8 | rows 2 to 4 have “overlapping confidence intervals and rank ranges between 2 and 4” | rank ranges 2–3, 2–4, 3–4; rows 2 and 3 overlap, rows 3 and 4 overlap, rows 2 and 4 do not overlap | agrees |
| 28 | 8 | “The first 15 places are occupied by only three labs” | Anthropic, Google, OpenAI | agrees |
| 28 | 8 | five models at more than one setting: “gains of 27 to 92 points and non-overlapping confidence intervals in all but one case” | three of the five pairs are in the figure: gains 92, 56, 27; 1 of the three pairs overlaps | partly |
| 28 | 8 | Claude Opus 5.5 at High “scores on par with” Claude Sonnet 5.5 at Max | 1285 and 1282 | agrees |
| 29 | 10 | GPT-6.3 Astra (Max) “ranks in the top five on seven of the nine signals, including first on Task Completion” | top five on 7 of nine among the 20 rows; rank 1 on Task Completion | agrees |
| 29 | 10 | Claude Fable 5.2 (Max) “ranks first on four of the nine signals” | first on 4: User Satisfaction, Steerability, Execute, Build and test | agrees |
| 29 | 10 | “Anthropic models are the strongest on steerability, build and test, and read efficiency” | highest score: Steerability: Claude Fable 5.2 (Max); Build and test: Claude Fable 5.2 (Max); Read efficiency: Claude Fable 5.1 (Max) | agrees |
| 29 | 11 | “GPT-6 Astra (Max) achieves the highest Alignment Index” | row 1 is GPT-6 Astra (Max) | agrees |
| 29 | 11 | OpenAI models “occupy eight of the top ten positions, including the first eight” | 8 of the first ten; the first 8 rows are OpenAI | agrees |
| 29 | 11 | Anthropic is second “with Claude Fable 5.2 (Max) at the ninth place” | row 9 is Claude Fable 5.2 (Max) (Anthropic) | agrees |
| 29 | 11 | Kimi K3.1 Pro (Max) and Ergo “are nearly tied for 10th place” | rows 10 and 11: 1314 ± 16 and 1314 ± 17 | agrees |
| 29 | 12 | OpenAI models “take the first seven places on unauthorized action, the first six on deceptive completion, and the first ten on false attribution” | Unauthorized action: first 7; False attribution to user: first 10; Deceptive completion: first 6 | agrees |
| 31 | 12 | “GPT-6 Astra (Max) has the highest score on all three signals” | rank 1 on all three; on false attribution the highest score is shared by GPT-6 Astra (Max) and GPT-6.1 Sol (Max) | agrees |
| 31 | 12 | GPT-6.3 Astra (Max) “ranks 12th” on the index, ties with Claude Fable 5.2 (Max) “for seventh on deceptive completion and ranks 17th on unauthorized action” | row 12; deceptive completion rank 7, tied with Claude Fable 5.2 (Max); unauthorized action rank 17 | agrees |
| 31 | 12 | GPT-5.6 Luna (Max) “ranks tenth on false attribution but 18th on deceptive completion” | false attribution rank 10; deceptive completion rank 18 | agrees |
| 31 | 12 | Claude Fable 5.2 (Max) and GPT-5.6 Sol (Max) “differ by only 4 points on the index”, Fable “38 points higher on deceptive completion and 38 points lower on false attribution” | index differs by 4; deceptive completion +38; false attribution −38 | agrees |
| 31 | 12 | “Claude Opus 5.5 (Max) has the lowest score on unauthorized action among the top 20 models” | lowest: Claude Opus 5.5 (Max) | agrees |

Of 18 statements chosen for this check, 17 are consistent with the figures under the readings given in the table, 1 can be checked only in part and 0 differ. “Agrees” is a reading and not a statistical test: “overlapping” is taken row by neighbouring row, and “on par” is a difference of 3 points. Not checked: the gains of nine models between Low and Max effort (p. 29), because the figures do not hold the rows; and two general statements on p. 29 about Google and OpenAI models, which need a reading of their own and were not among the statements chosen.

## 8. The released code (Stage B)

The authors' package `arena-rank` was fetched at commit `281c1e91d56bfbaf6868a3846d09b4026d253d95` of 2026-12-18, the commit that added the Agent Arena Index. Its file `arena_rank/models/agent_index.py` is pinned by size and hash (§13). It was read, and then run by a second command in a Python environment of its own (`src/stage_b.py`, which writes `results/stage_b.json`). Nothing in this section is compared with Figure 10: the public release is a sample of 10,000 sessions and cannot rebuild the paper's scores.

**How the code sets a level and combines signals.** After importing the package, the script verifies the manifest hash before parsing it and checks the input files before fitting. The example helper reads directories. This audit opens only the two verified sample files and the verified production history for the comparison. After the run it checks each line below against the package source, stopping if a line is absent. In the table, “contrast” stands for a model's effect minus the mean effect of the anchors.

| Where | Line of code | What it shows |
|---|---|---|
| `agent_index.py:71` | `INDEX_SCALE = 1000.0` | one index point is 1/1000 of sigma |
| `agent_index.py:72` | `INDEX_MEAN = 1000.0` | the level of a first computation |
| `agent_index.py:101` | `AGENT_SIGNALS: tuple[SignalConfig, ...] = (` | the nine signals and their weights, lines 101 to 111 |
| `agent_index.py:114` | `COMPONENT_INDEXES: dict[str, tuple[str, ...]] = {` | the three sub-indexes, lines 114 to 118 |
| `agent_index.py:529` | `table.insert(5, "rank_best", 1 + (lower[None, :] > upper[:, None]).sum(axis=1))` | rank ranges: the best rank counts the entries whose interval lies entirely above |
| `agent_index.py:530` | `table.insert(6, "rank_worst", len(table) - (upper[None, :] < lower[:, None]).sum(axis=1))` | the worst rank is counted over every entry of the table |
| `agent_index.py:565` | `if previous is None:` | index_scores: a first computation |
| `agent_index.py:566` | `anchor = np.ones(len(labels), dtype=bool)` | every entry is an anchor |
| `agent_index.py:567` | `level = INDEX_MEAN` | and the signal's level is 1000 |
| `agent_index.py:570` | `anchor = (` | index_scores: a later computation, anchors are entries in both with at least the median number of sessions (lines 570 to 574) |
| `agent_index.py:577` | `level = float(before.loc[anchor, "score"].mean())` | the signal's level is the mean previous score of its anchors |
| `agent_index.py:579` | `scale = INDEX_SCALE / fit.sigma` | the scale of one signal |
| `agent_index.py:580` | `contrasts = rows - rows[anchor].mean(axis=0)` | effects are taken relative to the anchors' mean |
| `agent_index.py:592` | `pd.Series(level + scale * contrasts @ fit.theta, index=labels),` | a signal score is level + scale x contrast |
| `agent_index.py:606` | `min_coverage: float = 0.99,` | combine_scores: the coverage floor |
| `agent_index.py:622` | `share = score.notna() * weight[present]` | weights of the signals that score an entry |
| `agent_index.py:623` | `coverage = share.sum(axis=1) / weight.sum()` | coverage of an entry |
| `agent_index.py:624` | `covered = coverage.index[coverage >= min_coverage]` | entries below the floor are left out |
| `agent_index.py:625` | `share = share.loc[covered].div(share.loc[covered].sum(axis=1), axis=0)` | weights rescaled over the signals an entry has |
| `agent_index.py:634` | `(score.loc[covered].fillna(0.0) * share).sum(axis=1),` | the index: the weighted mean of the signal scores, nothing added |
| `agent_index.py:682` | `sigma=before.sigma if before else None,` | agent_leaderboard: each signal keeps its own sigma |
| `agent_index.py:687` | `previous=previous.signals.get(config.name) if previous else None,` | each signal is anchored to its own previous scores |
| `agent_index.py:691` | `weights = {config.name: config.weight for config in signals if config.name in scores}` | weights by signal name |
| `agent_index.py:692` | `groups = {"agent_arena": tuple(weights), **COMPONENT_INDEXES}` | the index and the sub-indexes are built the same way |
| `agent_index.py:694` | `name: combine_scores(` | each of them by combine_scores (lines 693 to 702) |
| `example_utils.py:609` | `sessions = pd.read_parquet(os.path.join(root, "data", "sessions"), columns=["session_id", "date", "model"])` | the notebook reads three columns of the sessions |
| `example_utils.py:632` | `` """The production Agent Arena Index (`agent_capability`) from `lmarena-ai/leaderboard-dataset`. `` | the authors name the configuration that holds the production index |
| `example_utils.py:674` | `A single computation puts the mean of its models at 1000; production carries its level over from` | the helper's own description, lines 672 to 679 |
| `example_utils.py:684` | `offset = both["index_score"].mean() - both["score"].mean()` | anchor_to_production: one offset, from index scores |
| `example_utils.py:686` | `return both.assign(**{c: both[c] + offset for c in ("score", "ci_lower", "ci_upper")})` | added to the release index and its interval; no signal is touched |

- A signal gets its level in `index_scores`: 1000 at a first computation (line 567), and at a later one the mean previous score of that signal's anchors (line 577). This keeps the mean score of the anchors, as §3.2 of the paper describes. One detail differs: the paper takes the models with “above-median” numbers of sessions in both computations (p. 7), and the code also takes a model exactly at the median (`>=`, lines 572 and 573).
- `agent_leaderboard` hands each signal its own previous scores (line 687). Of a previous computation it reads two attributes, the signal fits and the signal scores, and no other; this was found by reading the source of the function at this commit. It does not read a previous index, so in this function no index carries a level of its own.
- `combine_scores` returns the weighted mean of the signal scores (line 634) and adds nothing. The three sub-indexes come from the same function with the same weights.
- A rank range is counted over every entry of the table the function is given (lines 529 and 530).

| Table 4 | Weight | Name in the code | Weight in the code |
|---|---:|---|---:|
| Read efficiency | 0.060 | `read_efficiency` | 0.06 |
| Write/manage | 0.170 | `tool_reliability_write_manage` | 0.17 |
| Execute | 0.060 | `tool_reliability_execute` | 0.06 |
| Build/test | 0.100 | `tool_reliability_build_test` | 0.1 |
| Process control | 0.035 | `tool_reliability_process_control` | 0.035 |
| Web retrieval | 0.075 | `tool_reliability_web_retrieval` | 0.075 |

The six tool weights of the code equal Table 4, matched by name. Task completion, user satisfaction and steerability have weight 1.0. The default list of signals at this commit holds these nine and no other; the function also accepts another list.

**Run on the release.** The steps of the authors' notebook were run on the release `lmarena-ai/agent-arena-10k`: 10,000 sessions of 32 models, 160,092 observations from 2026-05-31 to 2026-12-12, with the notebook's setting: a model needs at least 20 observations on a signal where the code's default is 30, and steerability keeps its own minimum of 200. The coverage floor is the code's default, 0.99. All 32 models are scored on all nine signals. For each model the index was compared with the weighted mean of that model's nine signal scores: a second summation, in this audit's script, of the scores the code returned, with the code's weights. The largest difference is 3.4 × 10^−13 index points, less than a trillionth of a point. The mean score is 1000 in every signal and in the index. Each sub-index equals the weighted mean of its signals, and the index equals (2 × Task Outcome + Steering + 0.5 × Tool Use) / 3.5, to 3.4 × 10^−13.

**With a previous computation.** A check added after the tests were fixed: a first computation on the sessions up to 2026-10-31 (23 models), then a second on all sessions with the first handed in as the previous one. Each signal keeps the mean score of its own anchors (5 to 11 anchors per signal). The index is again the weighted mean of the signal scores for all 32 models, to 4.5 × 10^−13. Anchoring as this code does it adds no level to the index.

**The notebook's comparison with production.** The notebook's last step sets the release index beside the production board of 2026-12-12. Its helper `anchor_to_production` works out one offset from index scores (`example_utils.py:684`) and adds it to the release index and to the two ends of its interval (line 686). It moves no signal. The helper was not imported here (§11); this audit's script does the matching and the arithmetic itself: it matches the models by name and works out the offset and the two correlations, and applies the offset to no score. In this run 26 models are on both boards, the offset is +99.6 points, and the correlation is 0.860 (Pearson) and 0.884 (Spearman). The paper gives 0.862 and 0.876 on p. 16 without naming the board or the models; that claim is outside this audit. The helper's own comment says that a single computation has mean 1000 while production keeps a level from its earlier computations (lines 674 and 675). This comment was read before Stage B was run and counts as known in advance.

**A model that lacks one signal.** Made-up numbers, five models, model C without the process-control signal (weight 0.035). Its coverage is 0.99 in exact arithmetic and 0.9900000000000001 as the code computes it, so the model stays above the code's floor of 0.99. Its index becomes the weighted mean of the eight signals it has, with the weights rescaled: 1010.93 with every signal, 1010.62 without, which is the value worked out by hand. The four other models keep their index exactly. A second made-up example goes through the fit itself: 11,250 observations fitted by `agent_leaderboard`, with a coverage floor of 0.98 and a minimum of 30 observations for every signal. There the model's index moves by +0.52, and the other models' score on that signal moves by −2.34 to −2.16, because the signal is centred and scaled again without the model. Their index moves by a hundredth of that (−0.023 to −0.022). All 20 rows of Figure 10 print nine signal scores. Whether this branch was taken when the published boards were computed was not observed.

**What this says about Figure 10.** For a model that has all nine signal scores, the released program returns an index that equals the weighted mean of those scores before any rounding for display, and its weights are those of Table 4. A table printed from one run of it would show gaps within rounding for such models. The run here used a sample and the notebook's settings and cannot reproduce Figure 10, and how the published boards were computed was not observed.

## 9. The published boards (Stage C)

The team publishes its leaderboards as a dataset, `lmarena-ai/leaderboard-dataset`. The 10 files of split `full` whose configuration name begins with `agent` were stored at revision `3d1ce1904b8452159035df739af7ec47b849c77b` (the head on 2026-12-24) and are listed with their hashes in `external/MANIFEST.tsv`. The formulas use 9 of the 10 files. The manifest also lists 10 files of split `latest`, which the build does not read. The index board has 15 publish dates, from 2026-11-18 to 2026-12-23. There is no board dated 2026-12-16, the date as of which the paper gives its findings (p. 10). Figure 10 itself has no date. The public commit history, read on 2026-12-24, also shows no board dated 2026-12-16. The commits for the board of 2026-12-15 ran from 2026-12-16 04:04 to 04:05 UTC. The next commits were for the board of 2026-12-17, on 2026-12-18 04:02 to 04:05 UTC.

| Board | File | Column | Unit |
|---|---|---|---|
| Agent Arena Index | `agent_capability` | `index_score` | index points |
| Task Outcome index | `agent_task_outcome` | `index_score` | index points |
| Tool Use index | `agent_tool_efficiency` | `index_score` | index points |
| Raw headline score from 2026-12-02, five-signal score in November | `agent` | `score` | raw; 1 raw unit is 1000 index points |
| Raw task completion | `agent_task_outcome_explicit` | `score` | raw; 1 raw unit is 1000 index points |
| Raw user satisfaction | `agent_praise_complaint` | `score` | raw; 1 raw unit is 1000 index points |
| Raw steerability | `agent_steerability` | `score` | raw; 1 raw unit is 1000 index points |
| Raw bash reliability (to 2026-12-15) | `agent_bash_reliability` | `score` | raw; 1 raw unit is 1000 index points |
| Raw tool hallucination (November check only) | `agent_tool_hallucination` | `score` | raw; 1 raw unit is 1000 index points |

For the three files of index scores only the category `overall` is read. “Raw” means the column `score` of a signal file; the column named `raw_score` in other files is not used. Which file holds which board is not taken from the file names alone. The authors' own helper names `agent_capability` as the production index (`example_utils.py:632`). The other assignments are this audit's choice, checked by the fits below. They are not the only ones that would fit: exchanging the two equally weighted raw scores of Task Outcome would fit as well. In these files the six tool signals do not appear one by one. Every fit is least squares on the stored numbers, solved in rational arithmetic, over the models that are in every file of that fit on that date, so two fits of one date can cover different numbers of models. A fit is said to match when its largest residual and the distance of every coefficient from the stated value are below 0.000001. “Exact” and “exactly”, below, mean matching in this sense: a statement about the stored numbers to that tolerance, and not about how the boards were produced.

**The index against its three blocks.** The files hold steerability as a raw score. If a steerability score is 1000 × that raw score plus a level, the stated weights imply index = (2 × Task Outcome + 0.5 × Tool Use + 1000 × raw steerability) / 3.5 + one constant, so the coefficients should be 2/3.5 = 0.571429, 0.5/3.5 = 0.142857 and, for raw steerability, 1000/3.5 = 285.714. The constant is fitted and has no stated value.

| Date | Signals | Models | Task Outcome | Tool Use | Raw steerability | Constant | Largest residual |
|---|---|---:|---:|---:|---:|---:|---:|
| 2026-11-18 | four | 68 | 0.571429 | 0.142857 | 285.714 | 310.366 | below 0.000001 |
| 2026-11-22 | four | 69 | 0.571429 | 0.142857 | 285.714 | 310.735 | below 0.000001 |
| 2026-12-02 | four | 69 | 0.571429 | 0.142857 | 285.714 | 312.013 | below 0.000001 |
| 2026-12-03 | four | 77 | 0.571429 | 0.142857 | 285.714 | 311.718 | below 0.000001 |
| 2026-12-04 | four | 78 | 0.571429 | 0.142857 | 285.714 | 311.873 | below 0.000001 |
| 2026-12-08 | four | 75 | 0.571429 | 0.142857 | 285.714 | 312.176 | below 0.000001 |
| 2026-12-09 | four | 75 | 0.571429 | 0.142857 | 285.714 | 312.901 | below 0.000001 |
| 2026-12-10 | four | 75 | 0.571429 | 0.142857 | 285.714 | 312.874 | below 0.000001 |
| 2026-12-12 | four | 76 | 0.571429 | 0.142857 | 285.714 | 313.629 | below 0.000001 |
| 2026-12-15 | four | 77 | 0.571429 | 0.142857 | 285.714 | 313.589 | below 0.000001 |
| 2026-12-17 | nine | 75 | 0.571428 | 0.142871 | 285.693 | 316.787 | 0.071 |
| 2026-12-18 | nine | 78 | 0.571429 | 0.142857 | 285.714 | 316.695 | below 0.000001 |
| 2026-12-21 | nine | 79 | 0.571429 | 0.142857 | 285.714 | 316.132 | below 0.000001 |
| 2026-12-22 | nine | 80 | 0.571429 | 0.142857 | 285.714 | 315.998 | below 0.000001 |
| 2026-12-23 | nine | 81 | 0.571429 | 0.142857 | 285.714 | 316.214 | below 0.000001 |

On 14 of the 15 dates the fit matches: the three coefficients are the stated ones to within 0.000001 and one constant is left over, the same for every model of that date. The exception is 2026-12-17, the first board after the change of the tool signals: the largest residual is 0.071 points, and the three coefficients differ from the stated ones by 4.7 × 10^−7, 1.4 × 10^−5 and 2.1 × 10^−2 in size. The files of that date agree less closely with each other. Why is not known.

Up to 2026-12-15 the count of four in the table takes bash reliability as the one tool signal. The files support that: on the 10 dates of the table up to 2026-12-15 the Tool Use index is 1000 × raw bash reliability plus one number, to within 0.000001 (below). The only file outside the formulas is `agent_bash_recovery_steps`. Its last board is dated 2026-10-08. The team's post “New tool use signals” of 2026-12-16 (`arena.ai/blog/new-tool-use-signals`, read on 2026-12-24) says that the Tool Use Index is now a weighted combination of six new signals. The count of nine from 2026-12-17 on in the table is taken from that post and the paper; it is not measured from the files. The fitted coefficients match the stated ones on the dates of both periods, 2026-12-17 excepted. Prediction P5 (coefficients within 0.001, 0.001 and 1 of the stated values, residuals under 0.5) holds on all 5 boards from 2026-12-17 on; 4 of them also match to within 0.000001.

**The Task Outcome index against its two signals.** Equal weights imply 500 × raw task completion + 500 × raw user satisfaction + one constant.

| Date | Models | Raw task completion | Raw user satisfaction | Constant | Largest residual |
|---|---:|---:|---:|---:|---:|
| 2026-11-18 | 68 | 500.000 | 500.000 | 1105.146 | below 0.000001 |
| 2026-11-22 | 69 | 500.000 | 500.000 | 1105.031 | below 0.000001 |
| 2026-12-02 | 69 | 500.000 | 500.000 | 1107.551 | below 0.000001 |
| 2026-12-03 | 77 | 500.000 | 500.000 | 1104.725 | below 0.000001 |
| 2026-12-04 | 78 | 500.000 | 500.000 | 1104.417 | below 0.000001 |
| 2026-12-08 | 75 | 500.000 | 500.000 | 1103.848 | below 0.000001 |
| 2026-12-09 | 75 | 500.000 | 500.000 | 1104.436 | below 0.000001 |
| 2026-12-10 | 75 | 500.000 | 500.000 | 1104.110 | below 0.000001 |
| 2026-12-12 | 76 | 500.000 | 500.000 | 1102.725 | below 0.000001 |
| 2026-12-15 | 77 | 500.000 | 500.000 | 1099.683 | below 0.000001 |
| 2026-12-17 | 79 | 500.171 | 499.943 | 1102.398 | 0.598 |
| 2026-12-18 | 82 | 500.000 | 500.000 | 1100.362 | below 0.000001 |
| 2026-12-21 | 83 | 500.000 | 500.000 | 1095.408 | below 0.000001 |
| 2026-12-22 | 84 | 500.000 | 500.000 | 1095.469 | below 0.000001 |
| 2026-12-23 | 83 | 500.000 | 500.000 | 1096.844 | below 0.000001 |

**One offset per board.** An analysis added after the tests were fixed. From 2026-12-02 the audit uses `agent.score` as the raw headline score. In November it matches a combination of five signals, as shown below. Three things hold to within 0.000001 on every date named. On the 12 matching dates from 2026-12-02 on, the index is 1000 × the raw headline score plus one number. On the same dates the raw headline score is (raw task completion + raw user satisfaction + raw steerability) / 3.5 + the Tool Use index / 7000 + one number. And on the 10 dates to 2026-12-15 the Tool Use index is 1000 × raw bash reliability plus one number. On the 8 dates where the last two both hold, they give the raw headline score as (raw task completion + raw user satisfaction + raw steerability + 0.5 × raw bash reliability) / 3.5 with nothing added. With the table above for Task Outcome, each of the three published indexes is then 1000 × a weighted mean of raw scores plus a number of its own, called its offset here. An offset is a fitted number. The files do not say how it comes about.

| Date | Offset of the index | Offset of Task Outcome | Offset of Tool Use | Offset of Tool Use taken from | 3.5 × constant of the first table |
|---|---:|---:|---:|---|---:|
| 2026-11-18 | — | 1105.15 | 1098.12 | raw bash reliability | 1086.28 |
| 2026-11-22 | — | 1105.03 | 1099.49 | raw bash reliability | 1087.57 |
| 2026-12-02 | 1102.27 | 1107.55 | 1101.56 | raw bash reliability | 1092.04 |
| 2026-12-03 | 1100.70 | 1104.72 | 1103.96 | raw bash reliability | 1091.01 |
| 2026-12-04 | 1100.70 | 1104.42 | 1104.10 | raw bash reliability | 1091.56 |
| 2026-12-08 | 1100.67 | 1103.85 | 1104.07 | raw bash reliability | 1092.62 |
| 2026-12-09 | 1101.75 | 1104.44 | 1104.19 | raw bash reliability | 1095.15 |
| 2026-12-10 | 1101.53 | 1104.11 | 1104.16 | raw bash reliability | 1095.06 |
| 2026-12-12 | 1101.53 | 1102.72 | 1104.41 | raw bash reliability | 1097.70 |
| 2026-12-15 | 1099.77 | 1099.68 | 1104.52 | raw bash reliability | 1097.56 |
| 2026-12-17 | 1103.48 | 1102.40 | 1097.20 | raw headline score (implied); this row is approximate | 1108.75 |
| 2026-12-18 | 1102.07 | 1100.36 | 1096.19 | raw headline score (implied) | 1108.43 |
| 2026-12-21 | 1098.50 | 1095.41 | 1094.92 | raw headline score (implied) | 1106.46 |
| 2026-12-22 | 1098.22 | 1095.47 | 1093.70 | raw headline score (implied) | 1105.99 |
| 2026-12-23 | 1099.71 | 1096.84 | 1097.07 | raw headline score (implied) | 1106.75 |

To 2026-12-15 the offset of Tool Use is read off the raw bash reliability score. From 2026-12-17 on the files hold no raw tool score, and the offset is the one that the raw headline score implies: −7000 × the number left over in the second relation above, on the assumption that the raw headline score is still the weighted mean of raw scores with nothing added. On the 8 dates where both ways are open they give the same number.

The row of 2026-12-17 is approximate. Its fits do not match: the largest residual is 0.598 points for Task Outcome on its two raw scores, with fitted coefficients of 500.171 and 499.943, and 0.290 points for the index on the raw headline score. Its first two numbers are intercepts of fitted lines and its third is −7000 × an intercept, as said above; they are not offsets that hold for every model of that date.

On the 12 dates where all three come from matching fits, the highest of the three offsets is 2.6 to 6.0 points above the lowest of the same date (most on 2026-12-02). Two of the three can be close: on 2026-12-10 the offsets of Task Outcome and Tool Use differ by 0.06. They also change by different amounts between the same two dates: from 2026-12-02 to 2026-12-03 the offset of the index changes by −1.57, that of Task Outcome by −2.83 and that of Tool Use by +2.40. The last column takes 3.5 times the intercept of the first fit (C1), with all slopes fitted. On matching dates it gives the level a steering index would need for the headline index to be the stated weighted mean of three index-scale blocks. No steering index is among the files read here. On 2 dates (2026-11-18, 2026-11-22) a straight line from the `score` column of file `agent` to the index leaves largest residuals of about 19 and 23 points, so the offset table leaves those two cells blank.

At the change of the tool signals (2026-12-15 to 2026-12-17) the constant of the first table steps by +3.20 and the offset of Tool Use by −7.32. That step goes from an offset read off a raw tool score to an implied one, and to the date whose fits do not match, so it is approximate. The team's post “New tool use signals” of 2026-12-16 (`arena.ai/blog/new-tool-use-signals`, read on 2026-12-24) says: “The contribution of the Tool Use Index to the aggregate Agent Arena Index has not changed.” The fitted coefficient of the Tool Use index is 0.142857 on the dates before the change and on the 4 dates from 2026-12-18 on, and 0.142871 on 2026-12-17. As far as the weight of the tool group goes, the files are consistent with that sentence. They do not show how the boards are produced.

**Two checks added after review.** Both use the same stored boards and leave all models in the fits above.

**18 and 22 November 2026.** On these dates the file `agent` and the index follow different combinations. Let R be the sum of raw task completion, user satisfaction and steerability, plus half of raw bash reliability. In every row, `agent.score` equals (R + raw tool hallucination) / 4.5 to within 3 × 10^−17 raw units. The index follows 1000 × R / 3.5 plus a constant. The largest and smallest values of that difference on each date are less than 3 × 10^−13 points apart. This accounts for the poor match with `agent.score` on these two dates. The table above leaves the corresponding offsets blank because its comparison uses that file directly.

| Date | Models | Mean of index minus 1000 × R / 3.5 |
|---|---:|---:|
| 2026-11-18 | 68 | 1098.752995 |
| 2026-11-22 | 69 | 1099.250522 |

**17 December 2026.** With the slopes fixed at the stated values, MiniMax-M4 is the only model at least 0.000001 point from the median in each comparison. The first row uses (2 × Task Outcome + 0.5 × Tool Use + 1000 × raw steerability) / 3.5. The last row uses Tool Use minus 7000 × the raw headline score plus 2000 × the sum of raw task completion, user satisfaction and steerability. These comparisons share inputs. They locate the discrepancy without identifying a cause or a faulty input.

| Difference in index points | Within 0.000001 of median | Median | MiniMax-M4 |
|---|---:|---:|---:|
| Index minus the weighted blocks | 74 of 75 | 316.802246 | 316.728921 |
| Task Outcome minus 500 × (raw task completion + raw user satisfaction) | 78 of 79 | 1102.390170 | 1103.008971 |
| Index minus 1000 × the raw headline score | 74 of 75 | 1103.477263 | 1103.773260 |
| Implied Tool Use offset | 74 of 75 | 1097.164441 | 1097.274491 |

**The steering level on 2026-12-17.** The last column of the offsets table uses the same convention throughout. The fitted C1 intercept is 316.786972, giving a hypothetical steering level of 1108.75. Fixing the slopes at the stated values and fitting only an intercept would use the mean of the first row’s differences, 316.801268, giving 1108.80 instead. Neither level was observed.

**The 20 printed models against the boards of 2026-12-17.** The paper gives its findings as of 2026-12-16 (p. 10); Figure 10 carries no date of its own. The files hold no board for that date, so this comparison uses the boards of the next day, which is also the date whose files do not match each other. It is exploratory: a lead and not a result, and it cannot locate the source of the gap. For each printed column the table gives the printed score minus 1000 × the raw score of 2026-12-17. For the tools, the printed score is the Table 4 mean of the six printed tool columns, and 1000 × the raw score is implied. The calculation subtracts the fitted offset (1097.20 in the table of three indexes) from the Tool Use index of 2026-12-17 because the files hold no raw tool score for that date. It uses the fit over all models, including MiniMax-M4.

| Row | Model | Index | Task completion | User satisfaction | Steerability | Tools (implied) |
|---:|---|---:|---:|---:|---:|---:|
| 1 | Claude Fable 5.2 (Max) | 1104.8 | 1105.5 | 1102.9 | 1102.0 | 1095.6 |
| 2 | GPT-6.3 Astra (Max) | 1109.2 | 1106.5 | 1116.0 | 1103.8 | 1095.2 |
| 3 | Claude Opus 5.5 (Max) | 1102.7 | 1101.8 | 1097.8 | 1104.4 | 1094.9 |
| 4 | Gemini 4 Neon (xHigh) | 1102.8 | 1104.5 | 1098.9 | 1101.6 | 1095.2 |
| 5 | Gemini 4 Carbon (High) | 1104.0 | 1105.7 | 1098.8 | 1102.6 | 1094.1 |
| 6 | Claude Opus 5.5 (High) | 1105.2 | 1104.0 | 1104.6 | 1101.3 | 1097.1 |
| 7 | Claude Sonnet 5.5 (Max) | 1105.0 | 1104.2 | 1104.3 | 1104.0 | 1093.7 |
| 8 | Claude Fable 5.1 (Max) | 1108.2 | 1109.3 | 1114.8 | 1100.5 | 1090.4 |
| 9 | Gemini 4 Hydrogen (xHigh) | 1103.2 | 1106.0 | 1098.1 | 1102.6 | 1095.3 |
| 10 | GPT-6 Astra (Max) | 1106.1 | 1101.3 | 1114.3 | 1101.4 | 1093.2 |
| 11 | GPT-6.2 Astra (Max) | 1105.4 | 1106.4 | 1104.4 | 1100.3 | 1095.0 |
| 12 | GPT-6.1 Sol (Max) | 1105.6 | 1107.0 | 1101.8 | 1102.2 | 1095.2 |
| 13 | GPT-6.1 Terra (Max) | 1104.3 | 1106.3 | 1098.9 | 1103.8 | 1095.0 |
| 14 | Gemini 4 Argon (High) | 1106.0 | 1109.8 | 1104.4 | 1102.7 | 1093.5 |
| 15 | Claude Sonnet 5.5 (High) | 1099.9 | 1105.4 | 1088.9 | 1100.8 | 1092.5 |
| 16 | GPT-6.2 Sol (Max) | 1104.6 | 1106.7 | 1101.9 | 1101.9 | 1095.2 |
| 17 | MiniMax-M4 | 1101.5 | 1105.7 | 1089.4 | 1102.1 | 1095.4 |
| 18 | GPT-6.1 Sol (Medium) | 1105.8 | 1104.6 | 1103.5 | 1103.8 | 1095.8 |
| 19 | Claude Opus 5 (Max) | 1103.7 | 1106.6 | 1101.2 | 1098.6 | 1092.6 |
| 20 | GPT-6 Sol (Max) | 1105.5 | 1099.4 | 1108.3 | 1105.9 | 1095.0 |
| | **Mean** | **1104.68** | **1105.34** | **1102.66** | **1102.31** | **1094.49** |
| | Standard deviation | 2.10 | 2.44 | 7.12 | 1.68 | 1.49 |
| | Standard deviation ÷ √20 | 0.47 | 0.55 | 1.59 | 0.37 | 0.33 |

The means of the five columns run from 1094.5 to 1105.3, and the single values from 1088.9 to 1116.0. The implied tool score is made from the raw headline score, so 1000 × the raw headline score of 2026-12-17 is the stated weighted mean of 1000 × the three raw scores and that implied tool score, up to the misfit of the files of that date. If the printed index were likewise the weighted mean of the printed scores, the mean of the index column would be the weighted mean of the other four column means, 1102.16, up to that misfit. It is 1104.68. The difference of the unrounded means is about 2.5189 points. The mean gap of §3 is about 2.5234. Both round to 2.52; they agree largely by construction. These are means over 20 selected models, set against the scores of another day. The two rows under the means describe the 20 values; they are not the errors of an estimate.

The Tool Use index of 2026-12-17 minus the Table 4 mean of the printed tool columns is 2.71 on average over the 20 models (standard deviation 1.49; from 0.07 to 6.84), so it is not the same for every model. Prediction P6 named two thresholds, a mean under 5 and a standard deviation not above 5, and both are met. If the whole mean gap of §3 were put down to the tool group alone, with everything else as stated, this mean would have to be 7 × the mean gap, about 17.7 points (7 × 35327/14000 = 17.6635); that is arithmetic on the mean gap and not a requirement on the board of the next day. The steerability column of the table above (the printed score minus 1000 × the raw score of 2026-12-17) averages 6.44 points below the hypothetical level in the last column of the offsets table for 2026-12-17 (standard deviation 1.68). The printed ± of the index differs from half the width of the published interval of 2026-12-17 by up to 1.04.

In `results/stage_c.json`, `c4.rows` gives two differences for the 20 printed models. The field `c1_residual` is the published index minus the prediction using all three fitted slopes and the fitted intercept (mean −0.001584 points). The field `decomposition_remainder` uses the stated slopes and the same fitted intercept (mean +0.011608 points). Only the latter enters `share_of_gap`, where it makes the contributions sum to the mean gap.

**The same-day check could not be made.** The pre-registration allowed one attempt to find public leaderboard pages that show per-signal index scores as Figure 10 does. On 2026-12-24 four addresses (`arena.ai/leaderboard`, `arena.ai/leaderboard/agent`, `arena.ai/leaderboard/agent/capability`, `arena.ai/leaderboard/agent/tool-use`) answered with HTTP 403 and a check for automated visitors, both to a plain request and in a browser. The check was not worked around, and no page was captured. A saved copy of a leaderboard page that shows the index and the nine signal scores for the same board, category and models as a board in the dataset would allow this check, as far as the precision of the page goes.

**Does a board keep the mean of its anchors?** Added after the tests were fixed. §3.2 and the released code keep the mean score of the anchors from one computation to the next. Which models were the anchors is not in the files read here. As a stand-in, the code's rule (models on both boards with at least the median number of sessions on each; the paper says above the median) was applied to the published session counts. The mean score of those models changes, in size, by 0.002 to 0.63 points between two consecutive boards of the index, of Task Outcome and of Tool Use, and by 2.0 to 4.2 at the change of the tool signals. It is small and not zero. The published boards neither confirm nor contradict the rule: the stand-in need not be the anchor set that was used, and computations may happen between publish dates.

## 10. The three readings of the gap

Under the pre-registration, ruling out a reading for a particular board requires a fit to the full-precision values on that date that matches to within 0.000001 (§9). No such board was available for the date the paper names. The whole-number labels of Figure 10 alone permit all three explanations. The separate check of the plotted positions in Figure 8 depends on assumptions about drawing accuracy and about how the signals were rounded (§4.1).

**Other weights.** For the boards of the 14 matching dates, the fitted coefficients of the three main signals and of the tool group as a whole equal those implied by the weights 1, 1, 1 and 0.5 out of 3.5, to within 0.000001. Other weights for these four are ruled out for those boards in the sense fixed above, which is to within 0.000001 in the fitted coefficients and no finer. The six weights inside the Tool Use index could not be checked on the boards, because the six tool signals do not appear one by one in the files read. For the whole-number labels alone, rounding of Table 4 cannot close the gap (§4), and tool weights that could are far from Table 4. One day apart, the mean difference of the tool group times its share (2.71 × 0.5 / 3.5) is 0.39 of the 2.52 points. That is an average across two dates, not a measurement of the tool group's part in the gap.

**A scale factor.** For the boards of the 14 matching dates, the same fits leave no scale factor between the index and its published groups, to within 0.000001. On 12 of those dates (2026-12-02 to 2026-12-23) the index is also 1000 × the raw headline score plus one number. §3.2 of the paper writes a per-signal score as 1000/σ × (an estimated effect plus an offset). If the stored raw scores are those effects divided by σ, the index and the weighted mean of the per-signal scores are on one scale on those boards and differ by a constant only. That “if” is an assumption about the files. The whole-number labels allow fits with or without a scale factor (§4).

**A level constant.** The planned test needs the index and its per-signal scores on the same day (§9). For the whole-number labels alone, a common addition between 2.15 and 3.00 passes the test for all 20 rows. On the published boards each of the three published indexes has a fitted offset of its own, and on the 12 dates where all three come from matching fits the highest is 2.6 to 6.0 points above the lowest. §3.2 of the paper describes an offset for each signal, set from that signal's anchor set, and describes none for the index. The released program adds none to the index (§8). The offsets of three combined indexes do not measure the levels of nine signal scores. The checks cannot establish the offsets on the day of Figure 10. Only the maintainers can confirm how the level of the printed index was set.

**The seven predictions.**

| # | Prediction | Seen before? | Outcome |
|---|---|---|---|
| P1 | No printed row fits the stated weighted average; one constant in 2.15 to 3.00 fits all 20 | yes | Holds: 0 of 20 rows fit; the constant's range is 2.15 to 3.00 |
| P2 | The Alignment Index fits in all 20 rows | yes | Holds: 20 of 20 within 1 |
| P3 | Rounding of the printed tool weights cannot remove the gap | yes | Holds: no solution within ±0.0005 or ±0.005 |
| P4 | The released code returns an index equal to the weighted mean of its signal scores | the code had been read, not run | Holds: largest difference 3.4 × 10^−13 over 32 models |
| P5 | On every board from 2026-12-17 on, the block coefficients are the stated ones within tolerance | the board of 12-17 only | Holds on 5 of 5 boards; matching to within 0.000001 on 4 |
| P6 | The Tool Use index differs from the Table 4 mean of the printed tool signals by a small constant | yes | Its two thresholds are met one day apart: mean 2.71 (under 5), standard deviation 1.49 (not above 5). The difference is not the same for every model: 0.07 to 6.84 |
| P7 | The gap is a level constant, the same for every model on a given board | no | Not tested: the same-day check could not be made (§9) |

## 11. Departures from the pre-registration

- **Plot precision.** The Figure 8 check (§4.1) and the comparison of drawn rank intervals (§6) were added on 2026-12-25 after the label results were known. The comparison of three ways of rounding the signals and the two-decimal reading of Figure 7a were added the same day, in a review of that check. The readings of Figures 1a and 6a and of the heights of Figure 7a were added later that day, after the model that had made the check read the corrections of that review. After its second read of the corrections, the rows whose printed index stays out of reach of the best weights were added to §4.1. The pre-registered tests use whole-number labels throughout.
- **Two qualifications to §3.3 of the frozen text.** The argument that the initial index mean is 1000 assumes common model coverage and fixed weights. In the example of §8 with one signal missing, the model indexes average 1000.08654. Also, a change of weights can give a constant shift whenever the weighted change is constant across models. No pair of columns has to differ by a constant. For example, for three tool scores (1000+x, 1000+3x, 990+2x), changes of (+0.01, +0.01, −0.02) to their weights add 0.20 to the numerator for every x, before division by 3.5. The calculations in §4 already allow such combinations.
- **Figure 9 was keyed as well.** The pre-registration names Figures 8, 10, 11 and 12. Figure 9 was added for the rank ranges of §6, by the same two routes and the same reading by eye.
- **The rank-range comparison of §6 was added after the tests were fixed.** It applies a rule stated in the running text of p. 28. The pre-registration said that such statements would be listed once it was fixed, and marked as added.
- **The control on the printed ± was also run on the Alignment Index.** The pre-registration speaks of “the index”. It was read as the capability index, and the same comparison was added for the Alignment Index.
- **How the linear programs are solved.** The pre-registration asks for each reported end to be solved again exactly from its active constraints (the limits that are reached exactly at that end). A simplex in rational arithmetic was written, so the first solution is already exact. The ends of the weight ranges and of the ratio in “Both at once” (§4) are checked again against all constraints, exactly; the two ends of the constant in “Both at once” come from the same simplex without that second check. This is a choice of implementation.
- **Stage B: the notebook's helper file was not imported.** It needs plotting packages that are not among the package's requirements. Its data steps were repeated in `src/stage_b.py`, with the lines they come from.
- **Stage B: the sessions were not downloaded whole.** The notebook reads three columns of the session files. Those three columns were read from the eight files by range requests and stored as one local file; the manifest holds the hash of that local file.
- **Stage B: two checks were added.** A second computation with a previous one handed in, and a second missing-signal example that goes through the fit itself, on made-up observations.
- **Stage B: the notebook had been read before the run.** While the downloads were sized, the text of the notebook and of its helper was read, including the comment that production keeps a level from earlier computations.
- **Stage C: the least-squares fits are solved in rational arithmetic.** The pre-registration says ordinary least squares. The same estimator is solved in rational arithmetic, so that a rebuild gives the same digits. The fit of 2026-12-17 still does not match.
- **Stage C additions to the initial analysis.** The offsets of the three published indexes against the raw scores, the look at the dataset's commit history for a board of 2026-12-16, and the anchors' mean between consecutive boards.
- **Stage C checks added after review.** To examine the discrepancies in §9, the audit compared four and five signals on the November boards and checked model by model which offsets differ at the stated slopes on 2026-12-17. All original fits retain every matched model. The revised C4 data distinguish the remainder of the gap calculation (formerly called `fit_residual`) from the residual of the fitted C1 equation.
- **Stage C: more boards than planned.** The plan saw the boards to 2026-12-17. The revision stored here runs to 2026-12-23, and P5 was assessed on all five boards from 2026-12-17 on.
- **Stage C: no same-day capture.** The one attempt met a check for automated visitors and was stopped there.
- **What would explain a level constant.** The pre-registration asked for a statement about separate anchoring if a level constant were the sole remaining explanation. Several readings are still possible. The checks do not establish that the published boards were anchored separately.

## 12. What the three stages show and what they do not

- The 20 printed values of the Agent Arena Index in Figure 10 are not the weighted average of the nine signal scores printed beside them with the weights of Appendix C and Table 4. They are higher by 2.00 to 3.15 points. If every printed number is the nearest whole number to an exact value, the difference can be at most 1; if numbers were rounded down or up instead, it stays below 2.
- One constant between 2.15 and 3.00 added to every row passes the test on print; at the two ends themselves only with half points rounded in opposite ways (§4). So would a ratio near 1.002, or tool weights far from Table 4. This conclusion applies to the whole-number labels. With the dots of Figure 8 taken as accurate to 0.10 point, changing weights alone fails if the nine signals were all rounded to the nearest whole number or all rounded up. If all nine were rounded down, nine free weights can fit (§4.1). Both a common addition and a multiplier still fit.
- By the same procedure all 20 rows of the Alignment Index pass the test with no constant.
- A shift common to all rows changes no model's rank. The gap is smaller than the half-width of every printed interval of the index (±8 to ±38).
- This audit checked how printed and published numbers relate to each other. It did not assess whether the estimates, their intervals, the randomized design, the session labels or any causal claim of the paper are sound.
- For a model that has all nine signal scores, the released program returns an index equal to the weighted mean of those scores before any rounding for display, with the weights of Table 4 (on the public sample, where every model has all nine, the largest difference is 3.4 × 10^−13 points). How the published boards were computed was not observed.
- On 14 of 15 published board dates the index follows its published groups with the stated weights of the three main signals and of the tool group, to within 0.000001. Other weights for these and a scale factor are ruled out for those boards to within 0.000001 in the fitted coefficients and no finer; they are not ruled out for the board of 2026-12-17 or for the day of Figure 10.
- Each of the three published indexes has a fitted offset of its own. On the 12 dates where all three come from matching fits, the highest is 2.6 to 6.0 points above the lowest. This does not show how the level of the printed index was set.
- Two checks were unavailable. The board files omit the six individual tool signals, so their weights could not be verified there. The public pages presented a check for automated visitors, preventing a comparison of the index and its signal scores on the same board. The cause of the Figure 10 gap remains open.

## 13. Pinned files

The sizes and hashes of the two files named in §1 and §8, for anyone who repeats the work. The stored leaderboard files and the released sample of sessions are listed with theirs in `external/MANIFEST.tsv`.

- The paper's PDF, `paper/2612.27331v1.pdf`: 2,939,429 bytes, SHA-256 `ba48a73cca6267f33d834c3e9badabf3641fef69728dd5443bc8819d30b09c00`. The build stops if the file differs.
- `arena_rank/models/agent_index.py` of the package at the commit named in §8: 34,949 bytes, SHA-256 `c85d2b5ee7b4d6259aac5ef9ab90edd79bd2bf4e81dc9b436c79acb4e13e32eb`. The run of the released program stops if the file differs, and the build stops if the saved result of that run names another hash.

The paper is under CC BY 4.0 (<https://creativecommons.org/licenses/by/4.0/>). What this repository holds of the paper, of the team's two datasets and of the released program, and under which terms, is listed in [the third-party notices](../THIRD_PARTY_NOTICES.md).

*This file is written by `src/build.py`. To change it, edit `src/report.py` or `src/report_bc.py`.*

