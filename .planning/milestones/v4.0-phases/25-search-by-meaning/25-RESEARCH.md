# Phase 25 research — Search by meaning

Researched 2026-12-09. Confidence is high for the repository interfaces. The validation below is proposed for execution.

## User Constraints

<phase_requirements>

| ID | Canonical definition | Research support |
|---|---|---|
| SEM-001 | [Semantic search across layers](../../../openspec/changes/add-layered-embeddings/specs/semantic-search/spec.md) | Persisted backend lookup, layer projections, CLI checks |

</phase_requirements>

<canonical_refs>

- openspec/changes/add-layered-embeddings/proposal.md
- openspec/changes/add-layered-embeddings/design.md
- openspec/changes/add-layered-embeddings/tasks.md
- openspec/changes/add-layered-embeddings/specs/embeddings/spec.md
- openspec/changes/add-layered-embeddings/specs/layers/spec.md
- openspec/changes/add-layered-embeddings/specs/store/spec.md
- openspec/changes/add-layered-embeddings/specs/semantic-search/spec.md

</canonical_refs>

## Summary

Add a semantic CLI handler and a small retrieval module. The main integration issue is the distinction between backend identity and alias. Ingest persists the backend class's name. The factory takes an alias and consults the environment when called without one. Resolve the stored name against the supported classes before constructing a backend. Reuse the class attributes to avoid duplicating the model revision. [VERIFIED: src/mnv/store.py:178-189] [VERIFIED: src/mnv/embeddings.py:25-30,40-52,77-95]

## Architectural Responsibility Map

| Owner | Proposed responsibility |
|---|---|
| CLI | Parse options and reject whitespace-only input before opening the store. Format hits and route diagnostics to stderr. |
| Retrieval | Resolve the backend, embed the query once, read the selected layers, rank globally and apply the limit once. |
| Storage | Use fixed SELECT projections against the schema defined by ingest. Open the existing database read-only. |

## Project Constraints (from AGENTS.md)

- Use `uv sync`, `uv run pytest` and `uv run ruff check .`. Pair changes with tests, preserving every existing assertion. Keep changes scoped to the ticket. [VERIFIED: AGENTS.md:7-16]
- Use the pinned local model in production and the offline hash fixture in ordinary tests and CI. Keys and paid services are outside the project constraints. [VERIFIED: AGENTS.md:12-14]
- Write PRs and code comments in English. User-visible page changes trigger the PR media rule. [VERIFIED: AGENTS.md:15-17]
- Keep requirement text in OpenSpec. Use its IDs, titles and references during milestone setup. Read the linked specs, list canonical refs during planning, implement through GSD and archive only after milestone PR merge. [VERIFIED: AGENTS.md:19-24]

## Standard Stack

Use the declared dependencies, including `"duckdb==2.0.1"`, `"model2vec==0.12.1"` and `"numpy>=2.4.6"`. No dependency changes are proposed. The console entry is `mnv = "mnv.cli:main"`. The local environment has uv 0.13.8, observed with `uv --version`. [VERIFIED: pyproject.toml:5-15]

## Architecture Patterns

1. Follow ingest's CLI dispatch and local import pattern. Reuse `_parse_limit` and the existing default store directory. Resolve the database exactly as ingest does with `destination = store_dir / STORE_FILE`, where `STORE_FILE = "layers.duckdb"`. [VERIFIED: src/mnv/cli.py:21-52,60-86] [VERIFIED: src/mnv/store.py:22-23,225-231]
2. Use a read-only connection and fixed layer queries. Map utterance rows to their speaker and text, segment rows to their stored speaker list and text, and meeting rows to title and summary. The schema declares `speakers VARCHAR[] NOT NULL` and `summary VARCHAR NOT NULL`. Meeting embeddings already include the title via `embedder.embed([f"{title}. {summary}"])[0]`. Use the stored vector. [VERIFIED: src/mnv/store.py:32-65] [VERIFIED: src/mnv/layers.py:156-172] [CITED: https://duckdb.org/docs/2.0/clients/python/dbapi.html]
3. Collect scores from the requested projections and sort by descending unrounded score and then ascending item ID. Format scores only at the CLI boundary. Use a one-dimensional dot product so a zero query vector yields tied scores. The hash implementation starts with zeros and normalizes only where the norm differs from zero. [VERIFIED: src/mnv/embeddings.py:20-37] [CITED: https://numpy.org/doc/stable/reference/generated/numpy.dot.html]

## Don't Hand-Roll

Reuse `format_time` and `strip_control_chars` for CLI rendering. Reuse the store constants, embedding factory and existing argparse validation. The BM25 formatter and snippet helper have different formatting semantics. [VERIFIED: src/mnv/search.py:95-118] [VERIFIED: src/mnv/cli.py:21-30]

## Common Pitfalls

- Passing the persisted `"hash-256-v1"` directly to the alias factory fails. Resolve both supported identities explicitly. Reject unknown metadata before any model load. [VERIFIED: src/mnv/embeddings.py:25-27,48-50,77-95]
- BM25 filters `if score > 0`, shortens snippets with `textwrap.shorten`, and prints two lines. Use a literal character slice and a single result line for this handler. Include zero and negative scores in the candidate set. [VERIFIED: src/mnv/search.py:75-79,102-118] [VERIFIED: openspec/changes/add-layered-embeddings/specs/semantic-search/spec.md:3-9]

## Code Examples

Proposed retrieval and presentation boundary. Keep the item ID in the sort key even when reading from multiple tables.

```python
query_vector = embedder.embed([query])[0]
score = float(np.dot(stored_vector, query_vector))
ranked = sorted(hits, key=lambda hit: (-hit.score, hit.item_id))[:limit]
```

## Validation Architecture

Use the existing pytest configuration and fixtures. Ordinary tests select the hash backend and offline mode. [VERIFIED: pyproject.toml:31-34] [VERIFIED: tests/conftest.py:4-8]

| SEM-001 reference | Proposed test |
|---|---|
| Spec lines 6–19 | Ingest the sample corpus into a temporary store. Exercise the CLI with both sample queries, check exact result IDs and counts, and cover each projection. Include a long text whose cutoff falls inside a word. |
| Spec lines 21–24 | Build with hash, switch the environment after ingest and fail the test if the real model constructor runs. |
| Spec lines 26–33 | Check missing-store exit code, one diagnostic and absence of newly created files. Parameterize invalid inputs with a missing store to prove argparse validation happens first. |
| Spec line 4 | Use a nonblank stop-word query for a complete score tie and assert global ID order across layers. Include a controlled fixture whose raw scores differ but display identically to expose pre-sort rounding. Exercise the default cap and upper bound. |

Wave 0 should introduce a CLI test module alongside the existing tests. Use the installed console script for a smoke case and `main(argv)` with captured streams for the argument matrix, following the existing CLI tests. [VERIFIED: tests/test_cli_ingest.py:14-37] [VERIFIED: tests/test_cli_search.py:38-63]

- Per task, run `uv run pytest -q tests/test_cli_semantic.py` (proposed file).
- At the phase gate, run `uv run pytest` and `uv run ruff check .`. [VERIFIED: AGENTS.md:7-10]

## Security Domain

For this local command, apply input validation and output encoding at the CLI boundary. Select SQL from fixed projections, keep query text out of SQL, and open DuckDB read-only. Use the existing control-character replacement for transcript-derived display fields. The repository already exercises a read-only connection in its ingest tests. [VERIFIED: tests/test_cli_ingest.py:28-40] [VERIFIED: src/mnv/search.py:107-118]

## Resolved decisions

RESOLVED — The implementer may choose a readable field separator. The spec identifies the contents and order without prescribing a delimiter. [VERIFIED: openspec/changes/add-layered-embeddings/specs/semantic-search/spec.md:6-9]
