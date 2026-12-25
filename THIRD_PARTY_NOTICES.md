# Third-party notices

## Paper

Arena Team,
[*Agent Arena: Large-Scale Randomized Controlled Trials for AI Evaluation*](https://arxiv.org/abs/2612.27331v1),
arXiv:2612.27331v1 (2026), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
That is the licence which arXiv's listing showed on 2026-12-24 and which the
PDF's own metadata names. The paper's byline is “Arena Team”; a footnote on
its first page names the 17 people who developed the paper and its
methodology on the team's behalf.

- [`ledger/cells.tsv`](ledger/cells.tsv) holds the score labels read from Figures 8
  to 12 of the paper (pp. 28 to 31), with the model's name, the page and the
  row, and [`results/stage_a.json`](results/stage_a.json) holds the five
  figures again. The build reads the figures from the PDF by two routes and
  compares the two readings.
- [`src/keyed.py`](src/keyed.py) holds the weights of Table 4 and of the
  Alignment Index, typed from p. 27. The build compares Table 4 with the PDF.
- [`src/statements.py`](src/statements.py) holds a few words of each of
  eighteen statements of pp. 28 to 31, and `results/stage_a.json` holds the
  same words.
- The report and the pre-registration quote short passages of the paper, and
  [`CLAIM_INVENTORY.md`](CLAIM_INVENTORY.md) quotes one sentence of p. 7. The
  reader page quotes the paper's title and uses its names for models and
  signals.
- [The Figure 8 check](src/figure8.py) reads vector positions in Figures 1a,
  6a, 7a, 8 and 11; in Figure 7a both the horizontal positions and the
  heights. `results/stage_a.json` records calibrated positions and derived
  quantities, among them the three drawn heights of 17 models that Figure 12
  names. The reader page plots the two minimum errors from this analysis.
- The first table of the reader page shows the printed index of each of the
  20 rows of Figure 10 beside this audit's weighted average. The second shows
  the index and the nine scores of each row again, without their ± values.
  The build writes both tables and the ledger from the same reading of the
  PDF. No image of the paper is included.
- The report, the README and the pre-registration repeat printed values of
  the figures where they compare them, and
  [`results/stage_c.json`](results/stage_c.json) holds, for the 20 models of
  Figure 10, the printed half-width of the index and differences between
  printed values and values of the leaderboard files.
- The PDF, its text layer and the renderings of its figures are not included.
  The [source notes](paper/PROVENANCE.md) give the PDF's size and hash, and
  the [README](README.md) says where to get it.

## Leaderboard files

[`lmarena-ai/leaderboard-dataset`](https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset)
on Hugging Face, revision `3d1ce1904b8452159035df739af7ec47b849c77b`. The
dataset's card at that revision carries the licence tag `cc-by-4.0`
([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)) and has no section
on licensing. The card was read on 2026-12-24 and is not stored here; the
statement of the licence rests on that tag.

- [`external/leaderboard-dataset/`](external/leaderboard-dataset/) holds
  twenty files of that revision, unchanged: the `full` and the `latest` file
  of each of the ten configurations whose names begin with `agent`.
  [`external/MANIFEST.tsv`](external/MANIFEST.tsv) gives the size, hash and
  source of each.
- The build reads the ten `full` files, and the run of the released program
  reads one of them. The ten `latest` files are stored and read by neither.
- Nine `full` histories enter the calculations in the result files, §9 of the
  report and the reader page. The November comparison adds
  `agent_tool_hallucination` to the original eight. Only
  `agent_bash_recovery_steps` is read without entering a formula.

## Public sample of sessions

[`lmarena-ai/agent-arena-10k`](https://huggingface.co/datasets/lmarena-ai/agent-arena-10k)
on Hugging Face, revision `98b397aca56e6214c37f9c3c86c359be25511136`. Its
card, stored here as
[`external/agent-arena-10k/README.md`](external/agent-arena-10k/README.md),
carries the licence tag `cc-by-4.0`
([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Its section
“License” says: “User prompts are licensed under CC-BY-4.0.” Model outputs, it
says, are governed by the terms of use of the model providers.

- Under [`external/agent-arena-10k/`](external/agent-arena-10k/), `README.md`,
  `release_manifest.json` and `data/outcomes/train-00000.parquet` are files
  of that revision, unchanged.
- `data/sessions/sessions-three-columns.parquet` in the same folder is not a
  file of the sample. It holds the columns `session_id`, `date` and `model`
  of the sample's eight session files, 10,000 rows, written as one file by
  [`src/fetch_external.py`](src/fetch_external.py).
- None of the four files holds a user prompt or a model output. The outcomes
  file has one row per label: a signal, a label (one of four words) and a
  score, with ids and index numbers that place it in its session. It has rows
  for 9,980 of the 10,000 sessions. The three-column file holds the id, the
  date and the model of each session. `release_manifest.json` holds counts,
  the list of the signals and, for each model, its organization, its licence,
  counts, an index score and a rank.
- The stored card describes the whole release. The session files in full, the
  attachments and the viewer that it names are not here.
- The four files are passed on here under CC BY 4.0, and that rests on the
  card's tag: its section “License” gives no terms of its own for the labels,
  the scores and the documentation that these files hold.
- `results/stage_b.json`, §8 of the report and one paragraph of the reader
  page hold scores that the released program worked out from the outcomes
  file and the three-column file, and figures that this audit's own script
  worked out from those scores. One comparison there also uses the `full`
  file of `agent_capability` from the leaderboard files. §8 also has an
  example on made-up numbers and says so; its figures are in the result file
  under `missing_signal`.

## Released program

[`Arena-OSS/arena-rank`](https://github.com/Arena-OSS/arena-rank),
[Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0), commit
`281c1e91d56bfbaf6868a3846d09b4026d253d95`.

- [`external/arena-rank-LICENSE.txt`](external/arena-rank-LICENSE.txt) is an
  unchanged copy of the package's `LICENSE` file at that commit. It is the
  standard text of the licence and names no copyright holder. The package has
  no `NOTICE` file at that commit, and no other text file of it holds the
  word “copyright”.
- No other file of the package is included. The
  [source notes](paper/PROVENANCE.md) say how it was fetched.
- [`src/stage_b.py`](src/stage_b.py) records 30 single lines of the package's
  code with file and line number, 25 of `arena_rank/models/agent_index.py`
  and 5 of `examples/example_utils.py`, and stops if one of them is not in
  the file. `results/stage_b.json` holds the same lines, and §8 of the report
  shows them. One test in [`tests/test_stage_bc.py`](tests/test_stage_bc.py)
  holds the text of two further lines of `agent_index.py`.
- Three passages of `src/stage_b.py` were written for this project after the
  data steps of the package's example (zero-based cells 3, 5 and 7 of
  `examples/agent_arena.ipynb`, and lines 598–611 and 631–686 of
  `examples/example_utils.py` at the recorded commit). Each passage names
  its cell. The loader restricts the sample reads to the verified files. This project
  treats the recorded lines and those three passages as taken or derived from
  code that its authors offer under the Apache License 2.0.

## Posts of the team

Three posts under `arena.ai/blog/` were read on 2026-12-24. No licence
statement was found for them. No copy of a post is included. §9 of the report
quotes one sentence of the post of 2026-12-16 and summarizes it, the reader
page says what the team announced in it, and the pre-registration summarizes
two of the posts and quotes a few words of them.
[`external/MANIFEST.tsv`](external/MANIFEST.tsv) lists the address, size and
hash of the copy of each page that this audit keeps.

## Software

The build was tested with Python 3.13 and needs PyMuPDF, pypdf, pandas and
pyarrow. The tests and the planted-fault check also need pytest.
Each is installed separately under its own terms. PyMuPDF is available under
the GNU AGPL 3.0 or a commercial licence of Artifex, pypdf and pandas under
the BSD 3-Clause licence, pyarrow under the Apache License 2.0, pytest under
the MIT licence. Some tests use SciPy when it is installed, and some tests run
the reader page's script under Node.js when it is installed. The run of the
released program has an environment of its own, whose packages
[`external/stage-b-environment.txt`](external/stage-b-environment.txt) lists.
Nothing of these is included here.

For this project's own contributions, see [credits](CREDITS.md),
[software licence](LICENSE) and [report licence](REPORT-LICENSE).
