# Credits

[Kenrin](https://github.com/kenrinzero) directed the Agent Arena Index audit
and requested preparation of these files. The decision to publish rests
with Kenrin.

## Research and software

- **GPT-6.3 Astra in Codex** raised the question of this audit on 2026-12-18:
  why the index printed in Figure 10 of the paper differs from the stated
  weighted average of the scores printed beside it. It also wrote a study
  guide to the paper, which is not included here. On 2026-12-24 it read three
  successive drafts of the reader page, the README and the full report against
  the PDF and the stored files, the last two reads with the claim inventory.
  Its first read returned 40 points, 20 of them graded necessary, the highest
  of its three grades (necessary, advisable, minor). Its check of the
  corrections found 19 of the 40 resolved and left 24 points open (15 not
  resolved, 6 resolved with a new fault, and 3 new points), 8 of them graded
  necessary. Its check of the corrections to those 24 found 18 resolved and
  left 8 points open (2 not resolved, 4 resolved with a new fault, and 2 new
  points), none of them graded necessary. In a fourth read on the same day it
  had the files of this repository as they then stood, with the PDF and its
  own three reports beside them, and read the texts written for the release
  against those files: this file, the third-party notices, the sections “Run
  it” and “Files” of the README, the source notes and the introduction of the
  claim inventory. That read returned 28 points, 9 of them graded necessary.
  In none of those four reads on 2026-12-24 did it run the released program
  or see the team's posts. Its reports are not published.
- **Claude Fable 5.2 in Claude Code** reviewed the idea and wrote the plan on
  2026-12-22, when it also first saw the main numbers; the plan is a working
  note that is not published. On 2026-12-24 it wrote the pre-registration,
  read the figures by two routes, wrote the analysis, ran the released
  program, fitted the published leaderboard files, and wrote the report, the
  reader page, the tests and the texts written for the release. It made the
  corrections after each of those reads.
- **GPT-6.3 Astra in Codex**, the reader's model again, reviewed the corrected
  files on 2026-12-25, including the changes after the third and fourth reads.
  It ran the released estimator, checked the stored boards and the paper, and
  added the post hoc Figure 8 analysis and the checks of 18 and 22 November
  and 17 December. It also corrected the input checks and residual fields,
  updated the texts and tests, and rebuilt the release files. It had seen the
  results before performing these checks. A new session of the same model
  then read that revision; no other model had checked it at that point.
- **Claude Fable 5.2 in Claude Code** reviewed that revision on 2026-12-25, in
  a session that had not seen it. It recomputed the Figure 8 numbers with
  code of its own, using another PDF library and another solver, and the
  statements about the boards of 18 and 22 November and 17 December from the
  stored files. Its Figure 8 numbers differed from the revision's by less
  than 0.0000003, and it reproduced the statements about the boards. Its
  review returned eight points, one of them graded necessary: these texts had
  named the reviser “GPT-6 in Codex”, as if it were a model other than the
  reader's. It then corrected the eight points itself. Two of the corrections
  added to the Figure 8 analysis: the same calculations under two other ways
  of rounding the signals, and the reading of Figure 7a as the same index to
  two decimals. It had seen the results before these checks.
- **Claude Sonnet 5.6 in Claude Code**, a model of the writer's family, read
  the corrected texts against the stored numbers on 2026-12-25, in a new
  session and without recomputing anything. It returned nine points, two of
  them graded necessary. The writer's model checked each against the files
  and corrected all nine. Claude Sonnet 5.6 is not in Figure 10; Claude
  Sonnet 5.5 is.
- **GPT-6.3 Astra in Codex** read the corrections of those eight and nine
  points on 2026-12-25, in a new session that had the files before and after
  them, the differences between the two and the PDF. It was not given the
  writer's review or any separate account of the changes. One of the files
  themselves, this file as it then stood, gives the reason for the
  correction of the name. By its report it read the
  drawings from the PDF with code of its own, took the printed labels from
  this repository after comparing them with the text of the PDF, and got the
  six minima of the Figure 8 check, their weights and their lower bounds as
  the same fractions. It returned 17 points, five of them graded necessary.
  Two of the points held readings of the PDF that this audit had not made:
  Figures 1a and 6a draw the same index values as Figure 8, and the heights
  of Figure 7a draw the three signals of the Alignment Index more finely than
  Figure 12 prints them. It had seen the results before this read.
- **Claude Fable 5.2 in Claude Code** checked each of the 17 points against
  the files on the same day, with code of its own where a number was at
  stake. All 17 held, two of them in part, and it corrected them. It repeated
  the two readings of the PDF with its own code before the build took them
  up. It also reran eight of the changes that the reader had planted in
  copies of the code and the texts: with six of them every test passed, and
  with the other two the only failure was the comparison of the stored
  outputs with a fresh build. After these corrections the tests had a case
  for each outermost condition of each safeguard of the Figure 8 check, and
  the planted-fault check took out by itself each condition of a safeguard
  that joins several; a safeguard with a single condition it took out whole.
- **Claude Sonnet 5.6 in Claude Code** read these last corrections on the same
  day, in a new session: each of the reader's 17 paragraphs against the
  corrected texts, the numbers of the texts against the stored results, and
  what the texts say of Figures 1, 6 and 7 against the pages of the PDF. It
  recomputed no drawing and no minimum. It found the 17 points addressed and
  returned ten points of its own, three of them graded necessary. The
  writer's model checked each against the files and corrected all ten.
- **GPT-6.3 Astra in Codex** read the corrections of its 17 points on
  2026-12-25, with the files before and after them, the differences, the PDF
  and its own report of the earlier read. This read was not made in a new
  session. It continued the Codex session in which the same model had
  reviewed the files and made its revision that morning, so that session's
  history was before it. The writer's record of its check of the 17 points
  was not among the files. By its report it worked the numbers of the texts
  out again with code of its own and planted 28 changes in copies of the
  code and the texts. It found 13 of its 17 points resolved, two resolved in
  part and two resolved with a new fault at the same place, and it returned
  16 further points, two of them graded necessary. One: the two short
  accounts said that the weighted heights of Figure 7a are the dots of
  Figure 11, where each lies within 0.000005 point of its dot and none is
  equal to it. The other: on made-up input the build could answer wrongly
  whether a tolerance has to be exceeded; the four answers for this PDF were
  proved. By its account every number of the texts that it worked out again
  agreed. It had seen the results before this read.
- **Claude Fable 5.2 in Claude Code** checked each of the 16 points against
  the files on the same day, with code of its own where a number or a
  behaviour was at stake, and reran eleven of the planted changes, which came
  out as the reader says. All 16 held, and it corrected them. The build now
  decides by a calculation of its own whether a tolerance has to be
  exceeded, and §4.1 names the rows whose printed index stays out of reach
  of every best set of weights. The tests now read §4.1 from the whole
  report. Where a safeguard joins several conditions, the planted-fault
  check was meant from then on to count the removal of one of them only when
  the cases written for it fail because nothing stopped, with the two
  exceptions that the next entry gives. As the reader's third read showed,
  it judged a run by the failures that pytest listed and did not ask whether
  every case had run.
- **Claude Sonnet 5.6 in Claude Code** read the corrections of the 16 points
  on the same day, in a new session: each of the reader's 16 paragraphs
  against the corrected files, the numbers of the changed sentences against
  the stored results, the new code with inputs of its own, and what the
  texts say of Figures 6a and 7a against the PDF. It ran neither the tests
  nor the planted-fault check. It found thirteen of the 16 points resolved
  and three resolved with a new fault at the same place, one of those in
  part, and it returned nine points of its own, three of them graded
  necessary. The build had marked three rows as within reach of some best
  set of weights where they are out of reach of all of them, so that §4.1
  left out row 12. Twelve planted removals of one condition did not meet the
  rule that the check had just been given. Two files said that more of
  Figure 7a is stored than is. The writer's model checked each against the
  files and corrected all nine. For each such row the build now finds the
  lowest and the highest weighted labels over all best sets. Ten of the
  twelve conditions now have a case that nothing else stops. For the other
  two no such input exists, and the check names the safeguard that stops
  instead.
- **GPT-6.3 Astra in Codex** read the corrections of its 16 points on
  2026-12-25, this time in a new session without the history of the earlier
  ones and without access to the web. The writer's model wrote the brief for
  this read and started the session with the Codex command-line program; the
  brief gave no reason for any change and no conclusion. The reader had the
  files before and after the corrections, the differences, the PDF, and its
  own report of the second read with the scripts of that read. It was not
  given the writer's check of its 16 points or the report of the fresh
  reader; what this file then said of them was among the files. By its
  report it worked the numbers of the texts out again with code of its own
  that uses none of the project's code, found each of the six best sets of
  weights to be the only one, and planted 20 changes in copies of the code
  and the texts. Ten of them made a test fail and ten did not. It found ten
  of its 16 points resolved, five resolved in part and one resolved with a
  new fault at the same place, and it returned 20 further points, two of them
  graded necessary. One: the planted-fault check took the outcome of a run
  from pytest's exit code, its last printed line and the failures that it
  lists, and did not compare them with the tests selected, so a run that
  stopped after the first of four cases was counted like a run of all four.
  The other: a range
  that holds no number with the decimals printed was printed with its two
  ends crossed, and then neither printed end lies in the range; the ranges of
  this PDF are far wider. By its account every number of the texts that it
  worked out again agreed. It had seen the results before this read.
- **Claude Fable 5.2 in Claude Code** checked each of the 20 points against
  the files on the same day, with code of its own where a behaviour was at
  stake, and reran the ten planted changes that no test had noticed, which
  came out as the reader says. All 20 held, and it corrected them. The
  planted-fault check now reads from a record written by the tests which of
  them were selected and what each did, and a change counts only if every
  selected test has a result. In the three places where the check takes out
  one condition at a time (the Figure 8 check and the sections on the dots
  in the report and on the reader page), a safeguard with a single condition
  came under the same rule as a condition of one that joins several. Taken
  out whole, the same safeguard stayed under the plainer rule, as did the
  safeguards of every other file. The check names five conditions whose
  cases are still stopped by something else when the condition is gone,
  each with how its cases then end. For the additions and the multipliers of
  §4.1 and for the ratio of §4, the build now prints a range that fits only
  if a number with the printed decimals lies in it, and stops otherwise; the
  two ranges of “Both at once” in §4 were not yet printed in that way. It
  proves a fit that has no error at all, decides a fit that lies exactly on
  the allowance, and records between which two edges it read each panel of
  Figures 1a and 6a. Each of the ten planted changes then made a test fail;
  the writer's model made them again to see it.
- **Claude Sonnet 5.6 in Claude Code** read the corrections of the 20 points
  on the same day, in a new session: each of the reader's 20 paragraphs
  against the corrected files, the changed code with inputs of its own, the
  planted-fault check and its tests, and the numbers and counts of the
  changed sentences. It ran neither the tests nor the planted-fault check.
  It found 18 of the 20 points resolved, three of those with a remark, one
  resolved in part and one resolved with a new fault at the same place, and
  it returned ten points of its own, three of them graded necessary. All
  three were sentences that said more than the code does. The texts said of
  two of the five conditions that an error of the code stops in their place,
  where for some inputs a later safeguard does. Four places, one of them in
  this file, said that a range narrower than one printed step is printed
  with its ends crossed, which holds only for a range without a number of
  the printed decimals. And this file said of every range of the build what
  holds for the ranges of additions, multipliers and ratios. The writer's
  model checked each against the files and corrected all ten. The report now
  stops as well if an end of the range of the constant is no whole
  hundredth. The check was meant from then on to count an error after the
  call of a test like one before it; as the reader's fourth read showed, it
  did so only after a call that had passed. A test compared the cases
  written for each removal of one condition with the tests that the words of
  the removal would select, worked out from the names of the tests and not
  taken from a run.
- **GPT-6.3 Astra in Codex** read the corrections of its 20 points on
  2026-12-25, again in a new session without the history of the earlier ones
  and without access to the web. The writer's model wrote the brief for this
  read and started the session with the Codex command-line program, naming
  the model; the brief gave no reason for any change and no conclusion. The
  reader had the files before and after the corrections, the differences,
  the PDF, and its own report of the third read with the scripts of that
  read. It was not given the writer's check of its 20 points or the report
  of the fresh reader; what this file then said of them was among the files.
  By its report three further agents of the same program helped it, it found
  the six fits and the six stored edges of the panels of Figures 1a and 6a
  in agreement with the PDF, and it planted 32 changes in copies of the code
  and the texts. Twenty-one of them made a test fail and eleven did not; the
  ten that no test had noticed in its third read were among the twenty-one.
  It found twelve of its 20 points resolved, five resolved in part and three
  resolved with a new fault at the same place, and it returned 21 further
  points, two of them graded necessary. One: in “Both at once” (§4) the
  report printed the lower end of the ratio as about 0.9932 and that of the
  constant as about −5.67, each rounded to the nearest number and each just
  outside its range; the nearest numbers inside are 0.9933 and −5.66. The
  other: the planted-fault check lost an error in a fixture that came after
  a call that had failed or been skipped, so that such a run could count. It
  had seen the results before this read.
- **Claude Fable 5.2 in Claude Code** checked each of the 21 points against
  the files on the same day, with code of its own where a number or a
  behaviour was at stake, and reran the eleven planted changes that no test
  had noticed, which came out as the reader says. All 21 held, and it
  corrected them. The report now prints the four ends of “Both at once”
  rounded inward, with the exact ends beside them. The planted-fault check now keeps an error in a fixture
  beside what the test itself did and counts no run that has one. It counts
  a failure only for a test that passed on the unchanged copy, counts no run
  with a result of a test that was not selected, and counts a removal of
  one condition only if pytest selected exactly the cases written for it.
  Where the minimum of a fit (the smallest worst error that the weights
  allowed in that fit reach) lies exactly on the allowance under one-sided
  rounding and some weights fit, the build now returns weights that fit.
  It finds the frame of a panel of Figures 1a and 6a by the left edge as
  the PDF writes it, compares the lower side, the width and the height of
  the frame as numbers, and stops if a bar between the two sides reaches
  above or below it. Each of the eleven planted changes now makes a test
  fail; the writer's model made them again to see it.
- **Claude Sonnet 5.6 in Claude Code** read the corrections of the 21 points
  on the same day, in a new session: each of the reader's 21 paragraphs
  against the corrected files, the changed code with inputs of its own, the
  planted-fault check and its tests, and the numbers and counts of the
  changed sentences. By its report it worked the two ranges of “Both at
  once” out again from the 20 rows and got the same four fractions. It did
  not run the test suite or the planted-fault check; it called two of the
  tests by themselves. It found 20 of the 21 points resolved and one
  resolved with a new fault at the same place, and it returned five points
  of its own, one of them graded necessary: this file and the footer of the
  reader page gave 2026-12-26 as a day of these corrections, and that day
  had not come when it read them. The new fault: the test of what the
  results file keeps of Figure 7a no longer failed on a list of all 73
  positions written in another form than exact fractions. The writer's
  model checked each against the files and corrected all five. That test
  again fails on any list longer than 20 in the part of the results file
  that it reads, and the build now also reads a frame whose lower side,
  width or height is below zero and a vertical stroke one of whose two
  heights is below zero.
- **GPT-6.3 Astra in Codex** read a part of those corrections on
  2026-12-26, in a new session without the history of the earlier ones and
  without access to the web. The writer's model wrote the brief for this
  read and started the session with the Codex command-line program, naming
  the model. The brief was narrow on purpose and said so. It named three
  things: the paragraph “Both at once” (§4) of the report, the two points
  of the fourth read that the reader had graded necessary, and what these
  files say of who did what. It asked for three planted changes and for no
  judgement of the other 19 points; it gave no reason for any change and
  no conclusion. The reader had the files before and after the
  corrections, the differences, the PDF, and its own report of the fourth
  read with scripts and logs of that read. It was not given the writer's
  check of its 21 points or the report of the fresh reader; what this file
  then said of them was among the files. By its report three further
  agents of the same program helped it, and it worked the two ranges of
  “Both at once” out again from the PDF with code of its own: the four
  fractions are the four ends, and each of the four printed numbers is the
  nearest one inside its range. It found both points resolved, and each
  of the three planted changes made a test fail. It returned three
  points, all graded advisable, each about what this file said the
  corrections after its fourth read had done. The first: a sentence said
  that the planted-fault check compares the selected tests with the cases
  written for a condition, and not what follows from the comparison. The
  second: a sentence said that the build returns weights that fit where a
  fit lies exactly on the allowance, which holds only where some weights
  fit. The third was about two sentences: one said that the frame of a
  panel is compared as numbers, which holds for three of its four numbers,
  and one said that a frame or a stroke with a number below zero is read,
  which holds for those three numbers and for the two heights of a stroke.
  It had seen the results before this read.
- **Claude Fable 5.2 in Claude Code** checked the three points against the
  files on the same day, with code of its own, and made the three planted
  changes again; for each, the tests that the reader names failed. All
  three points held, and it corrected them: it reworded the four sentences
  that the points concern, and one sentence in the description at the head
  of the planted-fault check, which had named one message where one of two
  others can come first. One of the four sentences now also says in which
  part of the results file a test looks at the length of lists; the reader
  had remarked on that outside its three points. These are changes of
  wording. No calculation, no rule of the check and no number changed.
- **Claude Sonnet 5.6 in Claude Code** read the corrections of the three
  points on the same day, in a new session: the reader's three paragraphs
  against the changed sentences and the code that they describe, the
  account of the narrow read against the reader's report, its brief and
  the writer's notes on how the read was run, and the changed tests. It
  did not run the build or the tests; it tried the two patterns that read
  a frame and a stroke on inputs of its own. It found the three points
  resolved and returned four points of its own, one of them graded
  necessary: this file said that each of the reader's three points was
  about one sentence on the corrections of the 21 points and that three
  sentences had been reworded, where the third point concerns two
  sentences, one of them on the corrections of the fresh reader's five
  points, and four had been reworded. The writer's model checked each
  against the files and corrected all four.
- **Claude Fable 5.2 in Claude Code** shortened the reader page on
  2026-12-26, after the publication, at Kenrin's request. The account of the
  rounds of reads and corrections left the page: the page now names the two
  models, their rows in Figure 10 and the limit of the checking, and links to
  this file, and its footer gives the dates in three entries. The lead now
  says that the gap is small compared with the intervals that Figure 10
  prints beside the index, being smaller than the half-width of every one of
  them. The page had said this under its limits, without the word “small”.
  The lead no longer mentions the dots of Figure 8. What was known before
  the checks were written down moved from the top of the page to its limits,
  without the sentence on the idea note of 2026-12-18, which the README and
  the report have. The steps of the check of the dots, and the notes and
  follow-up checks under the table of offsets, stay on the page, closed
  until a reader opens them. A short paragraph above the steps of the dots
  sums them up, and a line under the table says what its dash and its word
  “implied” mean. A note on the slider was shortened. How the box rounds a
  typed value, and what it does with a number written in another form, is no
  longer said on the page. Four sentences on the two ends of the range of
  constants were taken out; §4 of the report has them. Among the new wording
  are a sentence that opens “What the checks show” with the finding, and a
  paragraph on where an added number could come from. The paragraph repeats
  what §3.3 of the pre-registration and §8, §10 and §11 of the report say,
  and adds no source and no calculation. No number of the page changed. The
  report, the README and the results are as they were.
- **Claude Sonnet 5.6 in Claude Code**, a model of the writer's family, read
  the shortened page on the same day, in a new session: the changed wording
  against the report, the README, this file, the pre-registration and the
  text of p. 7 of the PDF, and the changed tests. It ran no build and no
  test, and it did not see the page in a browser. It returned 13 points, one
  of them graded necessary: in the new paragraph the words “This is a way
  such a number could arise” followed the sentence on the released program,
  as if the lack of a level there were that way. The writer's model checked
  each against the files and corrected twelve, one of them in part. Among
  them: the page had said “the final corrections” where this file speaks of
  the corrections of 19 points and of three more; the lead had called the
  gap small with nothing to compare it with; the footer had left out the
  revision by the reader's model; and the new sentence, the paragraph above
  the steps of the dots and the closing of the two parts had no test. The
  thirteenth point, on what the page no longer says of the slider's box, was
  left as it is and is said above. Nobody but the writer's model has read
  the corrections of these points.

The original writer and reader are in Figure 10 of the paper. Claude Fable
5.2 is in row 1, which has the highest index, as “Claude Fable 5.2 (Max)”.
GPT-6.3 Astra, the reader's model, is in row 2, as “GPT-6.3 Astra (Max)”.
“(Max)” is the paper's label; nothing here says that the writer or the reader
ran under the setting that it names. The reader was taken from another model
family than the writer; it is not a model from outside the table. The reader
had the results before it each time, so none of its reads is a blind
replication. The writer checked each of the reader's points against the files
before anything was changed. As of 2026-12-24, only the writer's model family
had checked the corrections to the eight points remaining after the third
read and to the 28 points of the fourth. GPT-6.3 Astra's review of 2026-12-25
covered those changes. The additions of its revision of that day were written
by the reader's model and checked by the writer's model with code of its own.
The corrections that followed were written by the writer's model. Two of them
are further calculations. For the calculations under other ways of rounding,
the build proves each minimum in exact arithmetic, the tests solve it again
with a second solver when SciPy is installed, and the reader's model derived
each minimum again from the PDF in its read of 2026-12-25. The reading of
Figure 7a as the index to two decimals is a comparison that the build repeats
and that the same read reproduced. The two readings of the PDF that this read
added were made by the reader's model and repeated by the writer's model with
code of its own. The corrections of the 17 points of this read were read
again by the reader's model, in the session of its revision. The corrections
of the 16 points of that second read were read by the reader's model as
well, in a new session, and the corrections of the 20 points of that third
read in another new session. Of the corrections of the 21 points of that
fourth read, the reader's model read a part on 2026-12-26, with a narrow
brief: the paragraph “Both at once”, the two points it had graded necessary,
and the account of who did what. The corrections of the other 19 points and
of the three points of that narrow read have been checked only within the
writer's model family. The same holds for the shortening of the reader page
on 2026-12-26. So every part of this audit was
written by one of the two models in rows 1 and 2 of Figure 10, and every check
of it came from their two model families. No human replication is claimed.

## Original paper

Arena Team wrote
[*Agent Arena: Large-Scale Randomized Controlled Trials for AI Evaluation*](https://arxiv.org/abs/2612.27331v1),
released the program [`arena-rank`](https://github.com/Arena-OSS/arena-rank),
and publishes the
[leaderboard files](https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset)
and the
[sample of 10,000 sessions](https://huggingface.co/datasets/lmarena-ai/agent-arena-10k)
that this audit reads.

The team ran the experiments and computed the scores. This project compares
printed and published numbers with each other and runs the released program on
the public sample. No experiment of the paper was run again. What this audit
had of the team's is named in the source notes: the paper, the released
program with the list of issues and pull requests of its repository, those
files with the cards of their two datasets, the list of commits of the
leaderboard files and three posts. The nine signal scores behind a published
index were not seen before rounding, for any day.

[Source notes](paper/PROVENANCE.md) · [Reader page](https://kenrin-zaibatsu.github.io/agent-arena-index-aggregation/) (its file: [`index.html`](index.html)) · [Third-party notices](THIRD_PARTY_NOTICES.md)
