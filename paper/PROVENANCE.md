# Sources

## Source of record

Arena Team, “Agent Arena: Large-Scale Randomized Controlled Trials for AI
Evaluation”, arXiv:2612.27331v1, 32 pages. arXiv's stamp on the first page
reads 16 Dec 2026, the day of submission; the title page is dated December
18, 2026. <https://arxiv.org/abs/2612.27331v1>

| File | Bytes | SHA-256 |
|---|---:|---|
| `2612.27331v1.pdf` | 2,939,429 | `ba48a73cca6267f33d834c3e9badabf3641fef69728dd5443bc8819d30b09c00` |

The file was copied on 2026-12-24 from a local study copy of the paper. Its
size and hash equal those recorded in the plan of 2026-12-22, a working note
that is not published (its hash is at the end of this file). “The plan” below
is that note. On 2026-12-24 the file that arXiv serves
at <https://arxiv.org/pdf/2612.27331v1> had the same hash. PDF metadata: 32
pages, PDF 1.7, creator “arXiv GenPDF (tex2pdf:e5c83c7)”.

arXiv on 2026-12-24: the v1 address answers 200 and the v2 address answers 404.
The listing shows v1 only, submitted on 16 December 2026, under CC BY 4.0.

## Authors' code

<https://github.com/Arena-OSS/arena-rank>, default branch `main`, Apache 2.0.

| Checked | Latest commit on `main` | Commit date (UTC) | Message |
|---|---|---|---|
| 2026-12-22 (planning) | `281c1e91d56bfbaf6868a3846d09b4026d253d95` | 2026-12-18 16:40 | Add the Agent Arena Index, with a notebook on the Agent Arena open data release (#28) |
| 2026-12-24 (when this folder was set up) | `281c1e91d56bfbaf6868a3846d09b4026d253d95` | 2026-12-18 16:40 | same |

The same latest commit was recorded at both checks. The last commit that
touches `arena_rank/models/agent_index.py` is that same one. The plan records
that file with 34,949 bytes and SHA-256
`c85d2b5ee7b4d6259aac5ef9ab90edd79bd2bf4e81dc9b436c79acb4e13e32eb`. While
planning on 2026-12-22 the repository's list of issues and pull requests was
also read, 29 entries; none of them reported the difference that this audit
is about.

Fetched on 2026-12-24 into `external/arena-rank/` as a git checkout of that
one commit, with line-end conversion switched off:

    git init external/arena-rank
    cd external/arena-rank
    git remote add origin https://github.com/Arena-OSS/arena-rank.git
    git config core.autocrlf false
    git fetch --depth 1 origin 281c1e91d56bfbaf6868a3846d09b4026d253d95
    git checkout FETCH_HEAD

The file has that size and hash. (A first checkout with git's default
conversion on Windows gave 35,706 bytes; it was replaced.) The checkout is not
published with this project, except its licence text:
`external/arena-rank-LICENSE.txt` is an unchanged copy of its `LICENSE` file
(11,357 bytes, SHA-256
`c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4`). The
checkout has no `NOTICE` file. `src/stage_b.py` also holds the expected size
and hash of two more of its files: `examples/example_utils.py` (28,736 bytes,
SHA-256
`3c62dca0ca948f65f57c1079a121fd3f7973e7cf4c96c2037709eaa291803de6`) and
`examples/agent_arena.ipynb` (4,224 bytes, SHA-256
`a6c2430b77493ce4b727e69ee6ffc08391d6ebca705091474d3397113458d6b6`).

The environment for running it is `.venv-stage-b/` (Python 3.12.13, 702 MB,
not published). It was made with uv, from the folder of this project and
after the checkout above:

    uv venv --python 3.12 .venv-stage-b
    uv pip install --python .venv-stage-b/Scripts/python.exe ./external/arena-rank pyarrow huggingface_hub pytest

`external/stage-b-environment.txt` lists the versions that were installed.

## Other outside sources named by the plan

| Source | Revision or address recorded in the plan |
|---|---|
| `lmarena-ai/leaderboard-dataset` on Hugging Face (licence tag `cc-by-4.0`) | revision `70449207fc59b03d3f41b4ad976e4f849596d83f`; the dataset changes, so the revision actually used is recorded when it is fetched |
| `lmarena-ai/agent-arena-10k` on Hugging Face (licence tag `cc-by-4.0`) | revision `98b397aca56e6214c37f9c3c86c359be25511136`, 2026-12-17 |
| Arena posts | `arena.ai/blog/agent-arena-methodology`, `arena.ai/blog/introducing-the-agent-arena-index` (2026-11-18), `arena.ai/blog/new-tool-use-signals` (2026-12-16) |

## What was fetched on 2026-12-24

`external/MANIFEST.tsv` lists the 24 files stored from the two datasets and
the three pages of the posts, 27 entries, each with size, SHA-256 and source.
The pages of the posts are not published, and the text taken from them is not
listed. The PDF and the released package have sections of their own above.
`src/fetch_external.py` wrote the list. Run again, it lists a file that is on
disk without fetching it and fetches one that is missing, and it labels the
page of a post as read on 2026-12-24 whatever the day. A file fetched later
can differ, and the build stops when the list is not the one whose hash is
written in `src/source.py`. Every request was anonymous.

| What | Where | Size |
|---|---|---:|
| Ten `agent*` files of split `full` and ten of split `latest`, at revision `3d1ce1904b8452159035df739af7ec47b849c77b`. A split is one of the files in which a configuration is published: `full` holds all its publish dates, `latest` the newest one | `external/leaderboard-dataset/3d1ce19…/` | 1,548,950 and 126,298 bytes |
| `data/outcomes/train-00000.parquet`, `release_manifest.json`, `README.md` of the release at `98b397a` | `external/agent-arena-10k/` | 925,134, 8,825 and 6,160 bytes |
| The columns `session_id`, `date` and `model` of the eight session files of the release, read by range requests (requests for parts of a file, so that it is not downloaded whole) and stored as one local file of 10,000 rows | `external/agent-arena-10k/data/sessions/sessions-three-columns.parquet` | 388,220 bytes; its hash is of this local file |
| Three Arena posts as pages, with their text beside them | `external/arena-posts/2026-12-24/` | 665,590, 254,076 and 250,454 bytes |

Not fetched: the session files in full (1.19 GB) and the attachments (13.4 GB).

Read on the same day and not stored: the public commit list of the leaderboard
dataset. As this audit noted it, the list shows no board dated 2026-12-16: the
commits of the board of 2026-12-15 ran from 04:04 to 04:05 UTC on 2026-12-16,
and those of the next one, of 2026-12-17, from 04:02 to 04:05 UTC on
2026-12-18. Also read and not stored: the card of that dataset
(`README.md`) at revision `3d1ce1904b8452159035df739af7ec47b849c77b`, 25,726
bytes, SHA-256
`c73ee44d730d426fa8c9947d610abfd4ccf6c181969bab20b42e66b90fee1840`. Its head
has the line `license: cc-by-4.0`, and its text has no section on licensing.
Four addresses under `arena.ai/leaderboard` answered HTTP 403 with a check for
automated visitors; nothing was stored from them.

Licences: `arena-rank` is under Apache 2.0, by its `LICENSE` file. The two
datasets carry the tag `cc-by-4.0`. The card of the sample of sessions, stored
as `external/agent-arena-10k/README.md`, says in its section “License” that
user prompts are under CC-BY-4.0 and that model outputs follow the terms of
their providers; the four files stored under `external/agent-arena-10k/` hold
neither. No licence statement was found for the posts. Their copies are
working files and are not published; §9 of the report quotes one sentence of
one of them.
`THIRD_PARTY_NOTICES.md` says the same file by file.

## Sizes read before fetching (2026-12-24)

These are the sizes that were checked before the inputs of two parts of the
audit were fetched: the run of the released program and the reading of the
published leaderboards (Stages B and C of the report). File lists and sizes
were read from the public listings of GitHub and Hugging Face. No file
content was stored. Three text files of the repository (`pyproject.toml`,
`examples/agent_arena.ipynb`, `examples/example_utils.py`) were read on
screen to see what the notebook loads.

| What | Source | Size |
|---|---|---:|
| The repository at the commit named above (37 files; the package, `examples/agent_arena.ipynb`, `examples/example_utils.py`, tests) | `Arena-OSS/arena-rank` at `281c1e9` | about 1.7 MB of files |
| A Python environment of its own with the package's requirements (numpy, pandas, polars, datasets, jax, jaxtyping, optax, scipy) | PyPI | not measured; several hundred MB |
| `data/outcomes/train-00000.parquet` | `lmarena-ai/agent-arena-10k` at `98b397a` | 925,134 bytes |
| `release_manifest.json`, `README.md` | same | 8,825 and 6,160 bytes |
| The columns that the notebook uses from the eight files `data/sessions/train-0000[0-7].parquet`, read by range requests | same | the eight files are 1,194,385,370 bytes in all; the columns needed are a small part |
| Ten files `agent*/full-00000-of-00001.parquet` | `lmarena-ai/leaderboard-dataset` at `3d1ce1904b8452159035df739af7ec47b849c77b` (the latest revision on 2026-12-24; the plan saw `7044920`) | 1,548,950 bytes in all |
| Ten files `agent*/latest-00000-of-00001.parquet` | same | 126,298 bytes in all |
| Three Arena posts, saved as dated copies | `arena.ai/blog/…` | not known; web pages |

Not needed: the 41 files under `data/files/` of the release (13.4 GB, the
attachments of the sessions).

The ten `agent*` configurations of the leaderboard dataset on 2026-12-24:
`agent`, `agent_bash_recovery_steps`, `agent_bash_reliability`,
`agent_capability`, `agent_praise_complaint`, `agent_steerability`,
`agent_task_outcome`, `agent_task_outcome_explicit`, `agent_tool_efficiency`,
`agent_tool_hallucination`.

## Follow-up analysis of the stored sources on 2026-12-25

The plot check in `src/figure8.py` reads PDF form 1232 on page 28 for
Figure 8. It compares horizontal positions with form 1210 on page 15
(Figure 7a) and checks the Alignment Index against form 1248 on page 30
(Figure 11). Since the corrections of 2026-12-25 it also reads the vertical
interval bars of form 990 on page 3 (Figure 1a) and of form 1276 on page 13
(the two panels of Figure 6a that draw all models), and the heights in
form 1210 (the three alignment signals in Figure 7a). The form identifiers
belong to this exact PDF. `results/stage_a.json` records under
`stage_a.figure8_plot` the tick positions and the 20 calibrated rows of
Figure 8, the 20 highest of the 73 positions of Figure 7a and the heights of
its 17 matched models, summaries of the comparisons for Figures 1a, 6a and 11
(counts, largest differences and the two edges between which each panel of
Figures 1a and 6a was read, not each bar or tick) and the optimization
certificates. The 0.10-point
allowance for drawing error is an assumption of that analysis.

Stage B now verifies the manifest itself before reading its entries and
loads just the listed sessions and outcomes files. Its rerun with the
stored estimator gave the same result file byte for byte. The November
and December diagnostics in `stage_c.post_hoc` in `results/stage_c.json`
use the existing `full` histories. No new data were acquired.

## Working files made from the PDF (not published)

`paper/textlayer/p01.txt` to `p32.txt` hold the text of each page as PyMuPDF
returns it. `paper/crops/` holds renderings of Figures 8 to 12 and Table 4,
used for the reading by eye.

## Working notes that are not published

| File | Bytes | SHA-256 |
|---|---:|---|
| `planning/PLAN-2026-12-22.md` | 17,835 | `eb93aa594279ef5a8db6c4ebf85d95e4f1dae42ac0931f178fb8d618a8498e75` |
| `planning/SEED-2026-12-18.md` | 2,849 | `03ed683d063ae7270c0f57f36762f4cc7962b7e46c32dd6258710cb717d32648` |

Both are unchanged copies, made on 2026-12-24, of the plan and of the idea note
before it.
