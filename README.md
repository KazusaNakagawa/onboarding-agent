# onboarding-agent

A terminal-based onboarding agent that ingests a repository and answers "how does this system work?" questions about it.

## Layout

```bash
onboarding-agent/
├── src/
│   ├── main.py      # Entry point
│   ├── indexer.py   # Repository → ChromaDB indexing
│   ├── retriever.py # RAG retrieval + Ollama generation
│   └── config.py    # Settings (model names, paths, etc.)
├── requirements.txt
├── results/         # Saved chat sessions (auto-generated)
└── .chroma_db/      # Vector DB (auto-generated)
```

## Prerequisites

- Ollama is running
- `qwen2.5:7b` and `nomic-embed-text` have been pulled

```bash
brew services start ollama
ollama pull qwen2.5:7b
ollama pull nomic-embed-text
```

## Setup

```bash
cd ~/work/onboarding-agent
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

### 1. Build the index (first run / after the target repo changes)

```bash
python src/main.py --index ~/work/ai-agent
```

Reads target files (`.py`, `.ts`, `.md`, `.yaml`, …) and stores embeddings in `.chroma_db/`. The first run can take several minutes. Subsequent runs perform incremental updates: files with unchanged content hashes are skipped, modified files have their old chunks replaced, and files that no longer exist are removed from the index.

### 2. Start chatting

```bash
python src/main.py
```

### 3. Index + chat in one command

```bash
python src/main.py --index ~/work/ai-agent --chat
```

## In-chat commands

| Command | Description |
|---------|-------------|
| `/exit` or `/quit` | Exit (the session is saved automatically) |
| `/sources` | Show the source files referenced by the last answer |
| `/help` | Show the help message |

## Automatic session saving

When you exit with `/exit` or Ctrl+C, the conversation is saved to **`results/`**:

```bash
results/
└── 2026-06-07_14-55.md   # YYYY-MM-DD_HH-MM.md
```

Saved as Q&A Markdown, with referenced files recorded under each answer:

```markdown
## Q1. Where is the entry point of this system?

(answer body)

**Referenced files:** `apps/web/src/app/page.tsx`, `apps/python/main.py`
```

## Conversation memory

Within a single session, the agent remembers the **5 most recent turns** to support follow-up questions like "how does that compare to the previous one?". The window size is controlled by `CONVERSATION_HISTORY_MAX` in `src/config.py`.

## Configuration (`src/config.py`)

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_MODEL` | `qwen2.5:7b` | Model used for answer generation |
| `OLLAMA_EMBED_MODEL` | `nomic-embed-text` | Model used for embeddings |
| `DEFAULT_REPO_PATH` | `~/work/ai-agent` | Default repository path |
| `RETRIEVAL_TOP_K` | `6` | Number of chunks retrieved per query |
| `CONVERSATION_HISTORY_MAX` | `5` | Number of turns retained (0 = none, None = all) |
| `EXCLUDE_FILES` | lock files | Filenames excluded from indexing (lock files, etc.) |
| `EXCLUDE_DIRS` | build / cache dirs | Directories excluded from indexing |

## Switching to a different repository

Pass any path to `--index`:

```bash
python src/main.py --index ~/work/other-repo --chat
```
