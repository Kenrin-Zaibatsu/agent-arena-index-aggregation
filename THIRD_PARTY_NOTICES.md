# Third-party notices

## Paper

Arena Team,
[*Agent Arena: Large-Scale Randomized Controlled Trials for AI Evaluation*](https://arxiv.org/abs/2612.27331v1),
arXiv:2612.27331v1 (2026), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

- [`ledger/cells.tsv`](ledger/cells.tsv) holds every value read from Figures 8
  to 12 of the paper (pp. 28 to 31), with the model's name, the page and the
  row. The build reads the figures from the PDF by two routes and compares
  the two readings.
- [`src/keyed.py`](src/keyed.py) holds the weights of Table 4 and of the
  Alignment Index, typed from p. 27. The build compares Table 4 with the PDF.
- [`src/statements.py`](src/statements.py) holds a few words of each of
  eighteen statements of pp. 28 to 31.
- The report and the reader page quote short passages of the paper, and the
  first table of the reader page shows the 20 rows of Figure 10 again from the
  ledger. No image of the paper is included.
- The PDF, its text layer and the renderings of its figures are not included.
  The [source notes](paper/PROVENANCE.md) give the PDF's size and hash, and
  the [README](README.md) says where to get it.

## Leaderboard files

[`lmarena-ai/leaderboard-dataset`](https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset)
on Hugging Face, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/),
revision `3d1ce1904b8452159035df739af7ec47b849c77b`.

- [`external/leaderboard-dataset/`](external/leaderboard-dataset/) holds
  twenty files of that revision, unchanged: the `full` and the `latest` file
  of each of the ten configurations whose names begin with `agent`.
  [`external/MANIFEST.tsv`](external/MANIFEST.tsv) gives the size, hash and
  source of each.
- The result files, §9 of the report and the reader page hold figures worked
  out from these files.

## Public sample of sessions

[`lmarena-ai/agent-arena-10k`](https://huggingface.co/datasets/lmarena-ai/agent-arena-10k)
on Hugging Face, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/),
revision `98b397aca56e6214c37f9c3c86c359be25511136`.

- Under [`external/agent-arena-10k/`](external/agent-arena-10k/), `README.md`,
  `release_manifest.json` and `data/outcomes/train-00000.parquet` are files
  of that revision, unchanged.
- `data/sessions/sessions-three-columns.parquet` in the same folder is not a
  file of the sample. It holds the columns `session_id`, `date` and `model`
  of the sample's eight session files, 10,000 rows, written as one file by
  [`src/fetch_external.py`](src/fetch_external.py).
- `results/stage_b.json` and §8 of the report hold figures that the released
  program worked out from these files.

## Released program

[`Arena-OSS/arena-rank`](https://github.com/Arena-OSS/arena-rank),
[Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0), commit
`281c1e91d56bfbaf6868a3846d09b4026d253d95`.

- No file of the package is included. The [source notes](paper/PROVENANCE.md)
  say how it was fetched.
- [`src/stage_b.py`](src/stage_b.py) records 30 single lines of the package's
  code with file and line number, and stops if one of them is not in the
  file. `results/stage_b.json` holds the same lines, and §8 of the report
  shows them.
- Parts of `src/stage_b.py` follow the data steps of the package's example
  (`examples/agent_arena.ipynb`, `examples/example_utils.py`) and name the
  lines they follow. Those parts are derived from code that its authors offer
  under the Apache License 2.0.

## Posts of the team

Three posts under `arena.ai/blog/` were read on 2026-12-24. No licence
statement was found for them, and no copy is included.
[`external/MANIFEST.tsv`](external/MANIFEST.tsv) lists the address, size and
hash of each stored copy, and §9 of the report cites one of the posts.

## Software

The build and the tests need Python 3.13 with PyMuPDF, pypdf, pandas, pyarrow
and pytest. Each is installed separately under its own terms: PyMuPDF under
the GNU AGPL 3.0 or a commercial licence of Artifex, pypdf and pandas under
the BSD 3-Clause licence, pyarrow under the Apache License 2.0, pytest under
the MIT licence. One test uses SciPy when it is installed, and some tests run
the reader page's script under Node.js when it is installed. The run of the
released program has an environment of its own, whose packages
[`external/stage-b-environment.txt`](external/stage-b-environment.txt) lists.
Nothing of these is included here.

For this project's own contributions, see [credits](CREDITS.md),
[software licence](LICENSE) and [report licence](REPORT-LICENSE).
