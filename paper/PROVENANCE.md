# Sources

## Source of record

Arena Team, “Agent Arena: Large-Scale Randomized Controlled Trials for AI
Evaluation”, arXiv:2612.27331v1, 16 December 2026, 32 pages.
<https://arxiv.org/abs/2612.27331v1>

| File | Bytes | SHA-256 |
|---|---:|---|
| `2612.27331v1.pdf` | 2,939,429 | `ba48a73cca6267f33d834c3e9badabf3641fef69728dd5443bc8819d30b09c00` |

The file was copied on 2026-12-24 from a local study copy of the paper. Its
size and hash equal those recorded in the plan of 2026-12-22, a working note
that is not published (its hash is at the end of this file). “The plan” below
is that note. On the same day the file that arXiv serves
at <https://arxiv.org/pdf/2612.27331v1> had the same hash. PDF metadata: 32
pages, PDF 1.7, creator “arXiv GenPDF (tex2pdf:e5c83c7)”.

arXiv on 2026-12-24: the v1 address answers 200 and the v2 address answers 404.
The listing shows v1 only, submitted on 16 December 2026, under CC BY 4.0.

## Authors' code

<https://github.com/Arena-OSS/arena-rank>, default branch `main`, Apache 2.0.

| Checked | Head commit | Commit date (UTC) | Message |
|---|---|---|---|
| 2026-12-22 (planning) | `281c1e91d56bfbaf6868a3846d09b4026d253d95` | 2026-12-18 16:40 | Add the Agent Arena Index, with a notebook on the Agent Arena open data release (#28) |
| 2026-12-24 (when this folder was set up) | `281c1e91d56bfbaf6868a3846d09b4026d253d95` | 2026-12-18 16:40 | same |

No commit was added between the two checks, and the
last commit that touches `arena_rank/models/agent_index.py` is that same one.
The plan pins that file at 34,949 bytes, SHA-256
`c85d2b5ee7b4d6259aac5ef9ab90edd79bd2bf4e81dc9b436c79acb4e13e32eb`.

Fetched on 2026-12-24 into `external/arena-rank/` as a git checkout of that
one commit, with line-end conversion switched off:

    git init external/arena-rank
    cd external/arena-rank
    git remote add origin https://github.com/Arena-OSS/arena-rank.git
    git config core.autocrlf false
    git fetch --depth 1 origin 281c1e91d56bfbaf6868a3846d09b4026d253d95
    git checkout FETCH_HEAD

The file has the pinned size and hash. (A first checkout with git's default
conversion on Windows gave 35,706 bytes; it was replaced.) The checkout is not
published with this project. Also pinned in
`src/stage_b.py`: `examples/example_utils.py` (28,736 bytes, SHA-256
`3c62dca0ca948f65f57c1079a121fd3f7973e7cf4c96c2037709eaa291803de6`) and
`examples/agent_arena.ipynb` (4,224 bytes, SHA-256
`a6c2430b77493ce4b727e69ee6ffc08391d6ebca705091474d3397113458d6b6`). The
environment for running it is `.venv-stage-b/` (Python 3.12.13, 702 MB, not
published); `external/stage-b-environment.txt` lists the installed versions.

## Other outside sources named by the plan

| Source | Pin in the plan |
|---|---|
| `lmarena-ai/leaderboard-dataset` on Hugging Face (CC-BY-4.0) | revision `70449207fc59b03d3f41b4ad976e4f849596d83f`; the dataset changes daily, so the revision actually used is recorded when it is fetched |
| `lmarena-ai/agent-arena-10k` on Hugging Face (CC-BY-4.0) | revision `98b397aca56e6214c37f9c3c86c359be25511136`, 2026-12-17 |
| Arena posts | `arena.ai/blog/agent-arena-methodology`, `arena.ai/blog/introducing-the-agent-arena-index` (2026-11-18), `arena.ai/blog/new-tool-use-signals` (2026-12-16) |

## What was fetched on 2026-12-24

`external/MANIFEST.tsv` lists every file with its
size, SHA-256 and source; `src/fetch_external.py` made it and can make it
again. Every request was anonymous.

| What | Where | Size |
|---|---|---:|
| Ten `agent*` files, split `full`, and ten of split `latest`, at revision `3d1ce1904b8452159035df739af7ec47b849c77b` | `external/leaderboard-dataset/3d1ce19…/` | 1,548,950 and 126,298 bytes |
| `data/outcomes/train-00000.parquet`, `release_manifest.json`, `README.md` of the release at `98b397a` | `external/agent-arena-10k/` | 925,134, 8,825 and 6,160 bytes |
| The columns `session_id`, `date` and `model` of the eight session files of the release, read by range requests and stored as one local file of 10,000 rows | `external/agent-arena-10k/data/sessions/sessions-three-columns.parquet` | 388,220 bytes; its hash is of this local file |
| Three Arena posts as pages, with their text beside them | `external/arena-posts/2026-12-24/` | 665,590, 254,076 and 250,454 bytes |

Not fetched: the session files in full (1.19 GB) and the attachments (13.4 GB).

Read on the same day and not stored: the public commit list of the leaderboard
dataset (it has no update for 2026-12-16; the board of 2026-12-15 was committed
on 2026-12-16 at 04:04 UTC and the next one, of 2026-12-17, on 2026-12-18 at
04:02 UTC). Four addresses under `arena.ai/leaderboard` answered HTTP 403 with
a check for automated visitors; nothing was stored from them.

Licences: `arena-rank` Apache 2.0; the two datasets CC-BY-4.0. The posts state
no licence here; their copies are working files and are not published.

## What Stages B and C were sized at (read on 2026-12-24, before fetching)

File lists and sizes were read from the public listings of GitHub and Hugging
Face. No file content was stored. Two small text files of the repository
(`pyproject.toml`, `examples/agent_arena.ipynb`) were read on screen to see
what the notebook loads.

| What | Source | Size |
|---|---|---:|
| The repository at the pinned commit (37 files; the package, `examples/agent_arena.ipynb`, `examples/example_utils.py`, tests) | `Arena-OSS/arena-rank` at `281c1e9` | about 1.7 MB of files |
| A Python environment of its own with the package's requirements (numpy, pandas, polars, datasets, jax, jaxtyping, optax, scipy) | PyPI | not measured; several hundred MB |
| `data/outcomes/train-00000.parquet` | `lmarena-ai/agent-arena-10k` at `98b397a` | 925,134 bytes |
| `release_manifest.json`, `README.md` | same | 8,825 and 6,160 bytes |
| The columns that the notebook uses from the eight files `data/sessions/train-0000[0-7].parquet`, read by range requests | same | the eight files are 1,194,385,370 bytes in all; the columns needed are a small part |
| Ten files `agent*/full-00000-of-00001.parquet` | `lmarena-ai/leaderboard-dataset` at `3d1ce1904b8452159035df739af7ec47b849c77b` (the head on 2026-12-24; the plan saw `7044920`) | 1,548,950 bytes in all |
| Ten files `agent*/latest-00000-of-00001.parquet` | same | 126,298 bytes in all |
| Three Arena posts, saved as dated copies | `arena.ai/blog/…` | not known; web pages |

Not needed: the 41 files under `data/files/` of the release (13.4 GB, the
attachments of the sessions).

The ten `agent*` configurations of the leaderboard dataset on 2026-12-24:
`agent`, `agent_bash_recovery_steps`, `agent_bash_reliability`,
`agent_capability`, `agent_praise_complaint`, `agent_steerability`,
`agent_task_outcome`, `agent_task_outcome_explicit`, `agent_tool_efficiency`,
`agent_tool_hallucination`.

## Working files made from the PDF (not published)

`textlayer/p01.txt` to `p32.txt` hold the text of each page as PyMuPDF returns
it. `crops/` holds renderings of Figures 8 to 12 and Table 4, used for the
reading by eye.

## Working notes that are not published

| File | Bytes | SHA-256 |
|---|---:|---|
| `planning/PLAN-2026-12-22.md` | 17,835 | `eb93aa594279ef5a8db6c4ebf85d95e4f1dae42ac0931f178fb8d618a8498e75` |
| `planning/SEED-2026-12-18.md` | 2,849 | `03ed683d063ae7270c0f57f36762f4cc7962b7e46c32dd6258710cb717d32648` |

Both are unchanged copies, made on 2026-12-24, of the plan and of the idea note
before it.
