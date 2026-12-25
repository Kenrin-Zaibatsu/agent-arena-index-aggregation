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
  outputs with a fresh build. The tests now have a case for each outermost
  condition of each safeguard of the Figure 8 check, and the planted-fault
  check takes each of those conditions out by itself.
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
  report, and the planted-fault check counts the removal of one condition
  only when the cases written for it fail because nothing stopped, with the
  two exceptions that the next entry gives.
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
of the 16 points of that second read have been checked only within the
writer's model family. So every part of this audit was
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
