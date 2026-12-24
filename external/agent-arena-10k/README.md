---
configs:
- config_name: sessions
  default: true
  data_files:
  - split: train
    path: data/sessions/*.parquet
- config_name: files
  data_files:
  - split: train
    path: data/files/*.parquet
- config_name: outcomes
  data_files:
  - split: train
    path: data/outcomes/*.parquet
license: cc-by-4.0
pretty_name: Agent Arena 10k
---

# Agent Arena 10k

10,000 real conversations between people and AI agents on [Arena](https://arena.ai) Agent Mode, from 32 models, with the files the agents worked on and the outcome labels behind the Arena agent leaderboard.

| | |
|---|---|
| Sessions | 10,000 (312–313 per model) |
| Models | 32 |
| Outcome labels | 160,092 across 9 signals |
| Dates | 2026-05-31 to 2026-12-12 |
| Size | 14.6 GB (sessions 1.2 GB, files 13.4 GB) |

**Messages**

| Role | Part | Count |
|---|---|---|
| **All messages** | | **808,598** |
| User | | 61,354 |
| Assistant | | 276,294 |
| | with thinking | 207,987 |
| | with tool calls | 218,061 (470,950 calls) |
| | with response text | 171,845 |
| Tool | results, one per call | 470,950 |

An assistant message can have thinking, tool calls and response text at once, so the three parts overlap.

**Files**

| Type | Formats | Count | Size |
|---|---|---|---|
| **All files** | | **124,932** | **16.7 GB** |
| Images | PNG 14,030; JPEG 5,932; WebP 205; GIF 6 | 20,173 | 8.4 GB |
| Code | Python, HTML, JavaScript, TypeScript, CSS, PHP, Lua, C#, Kotlin, Java and others | 58,490 | 3.1 GB |
| Text | Markdown 18,899; plain text and logs | 25,272 | 0.7 GB |
| Data | JSON, CSV, XML, YAML | 10,215 | 1.5 GB |
| PDF | | 3,680 | 1.7 GB |
| Office documents | Word 3,717; Excel 1,370; PowerPoint 38 | 5,125 | 0.7 GB |
| Archives | zip 762; jar 280 | 1,042 | 0.3 GB |
| Fonts | TTF, WOFF2, WOFF, OTF | 935 | 0.2 GB |

Sizes are of the original files. The parquet files compress them to 13.4 GB.

## Load it

```python
from datasets import load_dataset

sessions = load_dataset("lmarena-ai/agent-arena-10k", "sessions", split="train")
outcomes = load_dataset("lmarena-ai/agent-arena-10k", "outcomes", split="train")
files = load_dataset("lmarena-ai/agent-arena-10k", "files", split="train", streaming=True)  # 13 GB

s = sessions[0]
print(s["model"], "|", s["title"])
for m in s["messages"][:5]:
    print(m["role"], (m["content"] or "")[:80])
```

## What's inside

Three tables. `session_id` links sessions to outcomes; `file_sha256` links sessions to files.

- **`sessions`**: one row per conversation. It has the model, a short title, topic tags, and the full conversation in `messages`, in the OpenAI chat format: `user`, `assistant` (with `reasoning_content` and `tool_calls`) and `tool` messages. `turns` holds the same conversation as a graph, including turns the user undid and the feedback they gave at check-ins (approve, edit, disapprove).
- **`files`**: one row per file a session attached, read or wrote. Text is in `text`, images in `image`, and other formats (PDF, Office, zip, fonts) as bytes in `data`.
- **`outcomes`**: one row per label. Each row has a `signal`, a `label` and a numeric `score`, and points at the task, turn or tool call it describes.

## Outcome signals

| Signal | What it measures | Score |
|---|---|---|
| `task_outcome_explicit` | The user's Yes or No on whether the task was completed | 1 = yes, 0 = no |
| `praise_complaint` | Whether the user's messages in a task held more praise or more complaints | 1 = praise, 0 = complaints |
| `steerability` | Whether the user had to correct the agent after a turn | 0 = no, -1 = corrected, -3 = corrected repeatedly |
| `tool_reliability_*` (5 signals) | Whether a tool operation worked: `write_manage`, `execute`, `build_test`, `process_control`, `web_retrieval` | 1 = worked, 0 = failed because of the agent |
| `read_efficiency` | Share of the bytes the agent read that it had not already read | 0 to 1 |

## Example: task completion rate by model

```sql
-- DuckDB, on a downloaded copy
SELECT s.model, round(avg(o.score), 3) AS completed, count(*) AS tasks
FROM 'data/outcomes/*.parquet' o
JOIN 'data/sessions/*.parquet' s USING (session_id)
WHERE o.signal = 'task_outcome_explicit'
GROUP BY s.model ORDER BY completed DESC;
```

## Browse it

The repo includes a small viewer that shows each conversation with its tool calls, files and labels.

```bash
hf download lmarena-ai/agent-arena-10k --repo-type dataset --local-dir agent-arena-10k
pip install -r agent-arena-10k/viewer/requirements.txt
streamlit run agent-arena-10k/viewer/app.py -- agent-arena-10k
```

## Models

- **Anthropic** (4): Claude Fable 5.2 (high), Claude Haiku 5.5 (High), Claude Opus 5.5 (High), Claude Sonnet 5.5 (High)
- **Google** (4): Gemini 3.8 Flash (High), Gemini 4 Carbon (high), Gemini 4 Neon (high), Gemma 4 31B
- **OpenAI** (4): GPT-6 Luna (Max), GPT-6.1 Terra (Max), GPT-6.2 Astra (Max), GPT-6.2 Sol (Max)
- **Alibaba** (2): Qwen3.7-Max, Qwen3.8-Max
- **DeepSeek** (2): DeepSeek-V4-Pro (max), DeepSeek-V4.1-Flash-20261017 (Max)
- **Meta** (2): Muse Ember (Max), Muse Wonder (Max)
- **MiniMax** (2): MiniMax-M2.7, MiniMax-M3
- **SpaceXAI** (2): Grok 4.6 (xHigh), Grok 4.7 (xHigh)
- **Xiaomi** (2): MiMo-V2.6-Flash, MiMo-V2.6-Pro
- **Z.ai** (2): GLM-5.3 (Max), GLM-5.3-Flash
- **Amazon** (1): Ergo 1.0
- **Meituan** (1): LongCat 2.0
- **Mistral** (1): Mistral Large 4
- **Moonshot** (1): Kimi K3 (Max)
- **Nvidia** (1): NVIDIA-Nemotron-3.5-Super-VL-120B-A12B (NVFP4)
- **Thinking Machines** (1): Inkling 2 Small

## Good to know

- Sessions were screened to remove personal information and sensitive content. Some files were left out; a file reference with `file_status` other than `shipped` has no row in `files`.
- A user message that is only a file upload holds a note from the Arena app in place of text, in `<arena-system-message>` tags, naming the uploaded files. A message can also end with a note about the page element the user selected. The user did not type these notes. `first_user_message` leaves them out.
- Not every tool call has a tool reliability label.

## License

User prompts are licensed under CC-BY-4.0. Model outputs are governed by the terms of use of the respective model providers.
