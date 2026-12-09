# Add transcript sources, model providers and multilingual layers (milestone 6)

## Why
Milestones 4 and 5 index two clean transcript formats from one local folder with a fixed local embedder, and expose them to one local agent. Real teams record meetings with several tools, keep the files in shared cloud folders, speak more than one language, often record the same meeting twice, and want to choose their own models. A self-hosted service for a small team needs:
- intake from where transcripts already live, in the formats real tools export, without silently losing text;
- separate collections, so unrelated meetings never mix, with rules that decide where a file belongs and a person deciding what the rules cannot;
- model choice per task through the de-facto standard interface (an OpenAI-compatible endpoint), so any hosted or local server works, with a command-line escape hatch;
- layers that work for long, multilingual meetings, including transcripts without punctuation.

## What changes
- Model providers per role, configured in one YAML file: `embed`, `summarize`, `answer`, `judge`, `rerank`, `classify`. Provider types `openai` (any OpenAI-compatible server), `command` (a local program that reads a prompt and prints JSON) and, for `embed`, the built-in `hash` and `model2vec` embedders (CFG-001 to CFG-009).
- The store records the embedding model and dimension and refuses mixed vectors; the dimension is no longer fixed at 256 (EMB-001 modified).
- Sources: a local folder, a Google Drive folder (read-only) and single-file upload; `mnv sync` keeps a manifest of what was fetched (SRC-001 to SRC-003).
- Readers for the formats common tools export, a parse report per file, and no silently dropped line (SRC-004 to SRC-006; ING-001 and ING-002 modified).
- Collections: one self-contained store per collection; ordered routing rules; an optional `classify` pre-score; a review queue; duplicate recordings linked inside a collection (COL-001 to COL-006; STO-001 modified).
- Turn windows of a fixed token budget, segmentation on windows, Unicode keyword search with DuckDB full-text search, hybrid ranking by reciprocal rank fusion, and context headers (LAY-004 to LAY-006, SEM-002 to SEM-004; LAY-002 removed).

## Impact
- New modules under `src/mnv/` and new tests. New runtime dependencies: `pyyaml`, `httpx`, `python-docx`, and the Google API client (`google-api-python-client`, `google-auth`) as an optional extra `gdrive`.
- `openspec/config.yaml`, `AGENTS.md` and `README.md`: providers are optional; the core still runs offline with local embedders; tests and CI still never call a network model.
- Collections are built by `mnv build` into `index/<collection>/layers.duckdb`; `mnv ingest <path> --store DIR` keeps working for a single store. Stores move to format 2 and must be rebuilt.
- Milestone 5 (`add-mcp-retrieval`) reads one store; it keeps working on any one store. Its tools are revised in milestone 7.

## Non-goals
- No LLM summaries or extraction (milestone 7). No users, keys or network server (milestone 7).
- No keyword segmentation for Chinese, Japanese or Korean: those scripts are searched by meaning only.
- No audio transcription: input is text transcripts.
- No automatic scheduled sync: `mnv sync` is run by a person or by the host's own scheduler.
- No other cloud sources than Google Drive in this milestone; the source interface allows more later.
