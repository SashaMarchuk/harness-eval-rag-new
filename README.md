# Mini MN Vectorization

A small local search over meeting transcripts. It reads transcript files, splits them into chunks with the speaker and the time, builds a local index and finds the chunks that answer a question, with a citation to the meeting and the time.

No API keys and no network: the index is BM25 over plain text, so results are deterministic.

## Status

Early. The repository has the project skeleton, sample transcripts in `data/` and the requirements. Nothing is built yet.

## Development

Requirements: Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
uv run ruff check .
```

## Requirements and planning

- Requirements live in `openspec/` (OpenSpec 1.16.0: `npm install -g @fission-ai/openspec@1.16.0`). Machine setup, once: `openspec config set profile custom` and `openspec config set workflows '["propose","explore","update","sync","archive"]'`.
- Planning and building go through GSD (`.planning/`).
- See `CLAUDE.md` for the rules.
