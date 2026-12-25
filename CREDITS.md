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
  In none of its reads did it run the released program or see the team's
  posts. Its reports are not published.
- **Claude Fable 5.2 in Claude Code** reviewed the idea and wrote the plan on
  2026-12-22, when it also first saw the main numbers; the plan is a working
  note that is not published. On 2026-12-24 it wrote the pre-registration,
  read the figures by two routes, wrote the analysis, ran the released
  program, fitted the published leaderboard files, and wrote the report, the
  reader page, the tests and the texts written for the release. It made the
  corrections after each of those reads.
- **GPT-6 in Codex** reviewed the corrected files on 2026-12-25, including
  the changes after the third and fourth reads. It ran the released estimator,
  checked the stored boards and the paper, and added the post hoc Figure 8
  analysis and the checks of 18 and 22 November and 17 December. It also
  corrected the input checks and residual fields, updated the texts and
  tests, and rebuilt the release files. It had seen the results before
  performing these checks.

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
read and to the 28 points of the fourth. The review on 2026-12-25 covered
those changes. No human replication is claimed.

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
leaderboard files and three posts. The index and its nine signal scores of one
and the same day were not seen before rounding.

[Source notes](paper/PROVENANCE.md) · [Reader page](https://kenrin-zaibatsu.github.io/agent-arena-index-aggregation/) (its file: [`index.html`](index.html)) · [Third-party notices](THIRD_PARTY_NOTICES.md)
