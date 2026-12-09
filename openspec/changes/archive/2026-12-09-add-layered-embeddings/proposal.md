# Add layered embeddings (milestone 4)

## Why
BM25 finds a chunk only when the question uses the same words as the transcript. People ask in their own words: "customers billed two times" should find "charged twice". The project also needs a store that an agent can query later (milestone 5).

This milestone turns the project into the first half of a real retrieval system. It takes a transcript, cuts it into three layers, embeds every item with a local open-source model and saves everything in one local database file.

The three layers:
1. **Utterance**: one line of speech, with speaker and time.
2. **Segment**: a run of utterances about one topic.
3. **Meeting**: the whole meeting, as a short extractive summary plus metadata (title, date, participants).

Every item links to its parent: utterance -> segment -> meeting.

## What changes
- **Project rule change (AGENTS.md).** The rule "Keep it small and deterministic: no API keys, no network calls, no embeddings." is replaced by this text:
  > Keep it small and deterministic: no API keys and no paid services. Embeddings come from a local open-source model (model2vec `minishlab/potion-base-8M` at a pinned revision), downloaded once from Hugging Face on first real use. Tests and CI use the deterministic `hash` embedder and never download a model or call the network, except tests marked `model`, which do not run by default.
- An embedder interface with two embedders: `model2vec` (the default at runtime) and `hash` (deterministic, no files, used by tests and CI) (EMB-001).
- Tests and CI never download a model; a model that cannot load gives a clear error, never a silent fallback (EMB-002).
- Three layers built from one transcript (LAY-001, LAY-002, LAY-003).
- A local DuckDB store `index/layers.duckdb` and a command `mnv ingest <path>` that adds or replaces transcripts (STO-001).
- Re-ingesting is idempotent. A store built with one embedder refuses another (STO-002).
- A command `mnv semantic "<query>"` that searches the layers by meaning (SEM-001).
- New dependencies: `duckdb`, `model2vec`, `numpy`.

## Impact
- AGENTS.md: the rule above. README.md: the "No API keys and no network" paragraph and the commands list. `openspec/config.yaml`: the `context` line says "BM25" and "deterministic" only; it gains "plus layered embeddings in a local DuckDB store".
- `pyproject.toml` and `uv.lock`: three new runtime dependencies; a pytest marker `model`, excluded by default.
- New code under `src/mnv/` and new tests. Existing commands keep their behaviour: `mnv index`, `mnv search`, `mnv serve`, the API and the pages do not change, and the BM25 index stays as it is.

## Non-goals
- No MCP server and no agent query tool (milestone 5).
- No change to `mnv index`, `mnv search`, the API or the web page.
- No LLM, no API key, no hosted embedding service. Summaries are extractive.
- No audio, no speaker diarisation, no upload through the web page.
