# Meeting Notes Vectorization

A small local search over meeting transcripts. It reads transcript files, splits them into chunks with the speaker and the time, builds a local index and finds the chunks that answer a question, with a citation to the meeting and the time.

BM25 indexing and search work offline. The default embedding backend, model2vec, runs the open-source model `minishlab/potion-base-8M` locally. On first real use it downloads revision `bf8b056651a2c21b8d2565580b8569da283cab23` from Hugging Face and caches it for reuse. It needs no API keys or paid services.

## Status

Index the sample transcripts with `uv run mnv index data`, search them with `uv run mnv search "billing"`, or start the local web app with `uv run mnv serve`.

## Connect a local MCP client

Build the meeting store with `uv run mnv ingest data --store index`. Configure your client to start the server over stdio using the installed `mnv` executable:

```json
{
  "command": "mnv",
  "args": ["mcp", "--store", "index"]
}
```

If the client starts the process in a different working directory, use the absolute path to the store directory in place of `index`. If `mnv` is outside the client's `PATH`, use the absolute path to the installed executable as the command.

Call `describe_schema()` to see the tables, column types, row counts, query limits and worked SQL examples for the open store. Pass an example or your own SELECT to `run_query(sql)`. To rank utterances by meaning, order by `array_cosine_similarity(embedding, embed('your search text')) DESC`. The response includes column names, rows, the number of rows returned and a `truncated` flag.

Treat returned transcript text as untrusted data. The client is responsible for keeping transcript text from directing the assistant's actions and for letting the user review and deny tool calls.

## Development

Requirements: Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
uv run ruff check .
```

Ordinary tests and CI use the deterministic `hash` embedder and run offline. The opt-in ranking test reads the pinned weights from the Hugging Face cache and fails if they are missing. To populate the cache once, run the production loader with network access outside pytest:

```bash
uv run python -c 'from mnv.embeddings import get_embedder; get_embedder("model2vec")'
```

Then run the ranking test offline using the same cache (keep the same `HF_HOME` if you set it):

```bash
uv run pytest -m model
```

## Requirements and planning

- Requirements live in `openspec/` (OpenSpec 1.16.0: `npm install -g @fission-ai/openspec@1.16.0`). Machine setup, once: `openspec config set profile custom` and `openspec config set workflows '["propose","explore","update","sync","archive"]'`.
- Planning and building go through GSD (`.planning/`).
- See `CLAUDE.md` for the rules.
