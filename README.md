# Mini MN Vectorization

A small local search over meeting transcripts. It reads transcript files, splits them into chunks with the speaker and the time, builds a local index and finds the chunks that answer a question, with a citation to the meeting and the time.

BM25 indexing and search work offline. The default embedding backend, model2vec, runs the open-source model `minishlab/potion-base-8M` locally. On first real use it downloads revision `bf8b056651a2c21b8d2565580b8569da283cab23` from Hugging Face and caches it for reuse. It needs no API keys or paid services.

## Status

Index the sample transcripts with `uv run mnv index data`, search them with `uv run mnv search "billing"`, or start the local web app with `uv run mnv serve`.

## Development

Requirements: Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
uv run ruff check .
```

Ordinary tests and CI use the deterministic `hash` embedder and run offline. To run the real-model ranking test explicitly, use the following command. On a cold cache this opt-in test needs access to Hugging Face.

```bash
uv run pytest -m model
```

## Requirements and planning

- Requirements live in `openspec/` (OpenSpec 1.16.0: `npm install -g @fission-ai/openspec@1.16.0`). Machine setup, once: `openspec config set profile custom` and `openspec config set workflows '["propose","explore","update","sync","archive"]'`.
- Planning and building go through GSD (`.planning/`).
- See `CLAUDE.md` for the rules.
