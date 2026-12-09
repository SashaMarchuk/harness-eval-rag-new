# Phase 31 research — Retrieval eval (ticket 62)

Research date 2026-12-09. Confidence is high for the existing ranking, store schema and test entry points. CLI results must be collected from the implementation.

## User Constraints

Use the local repository, both existing embedding backends and the fixed sample corpus. The owner's PR evidence is the three rates printed by the implemented CLI for each backend, alongside the commands that produced them. Schedule real-model validation outside CI. [CITED: phase assignment]

<canonical_refs>

- openspec/changes/add-mcp-retrieval/proposal.md
- openspec/changes/add-mcp-retrieval/design.md
- openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md
- openspec/changes/add-mcp-retrieval/specs/mcp/spec.md
- openspec/specs/semantic-search/spec.md

</canonical_refs>

<phase_requirements>

| ID | Title | Canonical source |
| --- | --- | --- |
| EVAL-001 | Retrieval eval set and thresholds | [Delta spec](../../../openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md) |

</phase_requirements>

## Project Constraints (from AGENTS.md)

- Use `uv sync`, `uv run pytest` and `uv run ruff check .`. Cover changes with tests and retain all current assertions. [VERIFIED: AGENTS.md:7-15]
- Keep the implementation small, deterministic, local and free of keys or paid services. Default CI and tests use hash and stay offline. Mark real-model tests `model` and use the pinned local embedder. [VERIFIED: AGENTS.md:12-14]
- Limit work to the ticket. Write PRs and comments in English. User-visible page changes require PR media. [VERIFIED: AGENTS.md:15-17]
- Keep full requirements in OpenSpec. Retain existing requirement IDs and milestone references, read the delta before planning, execution and verification, and list proposal, design and delta specs as canonical refs. Implement through GSD. Archive only after milestone merge. [VERIFIED: AGENTS.md:19-24]

## Summary

Implement a small local evaluator around the same ranking function the CLI already uses. Compute each layer's hit from its own ranking, using the expected utterance's stored parent to score the segment. The present entry point is `semantic_search(store_dir: Path, query: str, layer: str, limit: int) -> list[SemanticHit]`. It sorts using `(-hit.score, hit.item_id)`. [VERIFIED: src/mnv/semantic.py:31-51]

Keep the fixture transcription and test assertions traceable to the [eval scenarios](../../../openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md). The design labels its historical measurements “Measured with a prototype”. Collect new command output for the PR. [VERIFIED: openspec/changes/add-mcp-retrieval/design.md:60-70]

## Architectural Responsibility Map

| Capability | Owner | Integration |
| --- | --- | --- |
| Input paths, output, exit status | CLI | Add parser and explicit dispatch before the existing fallback `return _run_index(args)`. [VERIFIED: src/mnv/cli.py:33-83] |
| Query ranking | Existing semantic module | Reuse the ordered `SemanticHit` results and their `item_id: str` field. [VERIFIED: src/mnv/semantic.py:21-31] |
| Ground truth for a segment | DuckDB store | Read `utterance_id VARCHAR PRIMARY KEY`, `meeting_id VARCHAR NOT NULL` and `segment_id VARCHAR NOT NULL` from the utterance rows. [VERIFIED: src/mnv/store.py:56-65] |
| Scores and acceptance | Evaluator and pytest | Count successes by question and divide once by the fixture length. Put numeric gates in tests. [CITED: openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md#scenario-the-metrics] |

## Standard Stack

Use the existing Python CLI, UTF-8 JSON, DuckDB, embedding implementations and pytest. Add no dependency for this phase. Declared runtime includes `"duckdb==2.0.1"` and `"model2vec==0.12.1"`. The installed script is declared as `mnv = "mnv.cli:main"`. [VERIFIED: pyproject.toml:5-15]

## Architecture Patterns

    CLI → load fixture and open existing store read-only → map utterance IDs to parent segments
        → for each question use SEM-001 per layer → compare expected IDs
        → count hits, divide by number of questions → print three lines

Use a JSON list with explicit question, meeting ID and utterance ID fields. Retain every row in spec order, including repeated expected IDs. Derive the default store from `DEFAULT_INDEX_DIR = Path("index")`. Keep explicit file and store overrides testable. [CITED: openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md#scenario-the-questions] [VERIFIED: src/mnv/index.py:17-23]

## Don't Hand-Roll

Reuse SEM-001 for scoring, ties and backend identity. Use the actual stored parent for each backend because ingest passes the active embedder to `build_meeting_layers(source.stem, transcript, embedder)`. Keep MCP server implementation in its own tickets. [VERIFIED: src/mnv/store.py:83-96] [VERIFIED: src/mnv/semantic.py:31-51] [CITED: openspec/changes/add-mcp-retrieval/design.md#d4-simple-paths-next-to-sql]

## Common Pitfalls

- A combined-layer shortlist can omit good candidates for individual metrics. Use separate layer cutoffs from the scenarios and assert ordered CLI output independently of the numeric gates. [CITED: openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md#scenario-the-metrics]
- Three ranker calls per question invoke `get_embedder(_BACKENDS[row[0]])` each time. The real constructor calls `snapshot_download(` and `StaticModel.from_pretrained(path, force_download=False)`. For repeated local measurements use the existing model cache. If optimization proves necessary, share ranking logic and keep backend selection scoped to the selected store. [VERIFIED: src/mnv/semantic.py:31-50] [VERIFIED: src/mnv/embeddings.py:52-66]
- Use separate stores for backend comparison. Ingest checks `if stored_name != backend.name:` before writing to an existing store. [VERIFIED: src/mnv/store.py:184-197]

## Code Examples

Use one fixed, read-only lookup for parent membership and an independent per-layer ranking, for example:

```python
parents = dict(conn.execute("SELECT utterance_id, segment_id FROM utterances").fetchall())
segment_ids = [hit.item_id for hit in semantic_search(store_dir, question, "segment", 3)]
segment_hits += parents[expected_utterance_id] in segment_ids
```

The stored columns are `utterance_id VARCHAR PRIMARY KEY` and `segment_id VARCHAR NOT NULL`. The cutoff comes from the canonical metrics scenario. [VERIFIED: src/mnv/store.py:56-60] [CITED: openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md#scenario-the-metrics]

## Environment Availability

The research machine reports `uv 0.13.8`; uv locates a matching Python. The cache directory for `REVISION = "bf8b056651a2c21b8d2565580b8569da283cab23"` lists the four named artifacts. Cache listing confirms file presence only. Actual model loading and rates belong to execution. [VERIFIED: local uv and cache probes, 2026-12-09] [VERIFIED: src/mnv/embeddings.py:40-41] [VERIFIED: src/mnv/embeddings.py:52-65]

## Validation Architecture

The framework is pytest, locked as `version = "9.2.0"`. Pytest declares `addopts = "-m 'not model'"`; the default fixture sets `monkeypatch.setenv("MNV_EMBEDDER", "hash")` and `monkeypatch.setenv("HF_HUB_OFFLINE", "1")`. CI currently invokes `uv run pytest`. [VERIFIED: uv.lock:792-794] [VERIFIED: pyproject.toml:31-34] [VERIFIED: tests/conftest.py:4-8] [VERIFIED: .github/workflows/ci.yml:22-29]

| EVAL-001 evidence | Plan for verification |
| --- | --- |
| Fixed dataset | Verify the ordered question and expected ID triples independently against the canonical list. Retain punctuation and the five final paraphrases. [CITED: openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md#scenario-the-questions] |
| Metric correctness | Test ranks at the inclusion and exclusion boundaries, expected parent membership and denominator on a small overridden file with known results. Check all three reported rates. [CITED: openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md#scenario-the-metrics] |
| CLI and ordinary CI | Use the real sample ingest with hash. Check successful exit, exactly three ordered lines with two decimals, thresholds from the spec, repository defaults and explicit path overrides. Follow the real console test using `MNV = Path(sys.executable).with_name("mnv")`. [VERIFIED: tests/test_cli_semantic.py:12-35] [CITED: openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md#scenario-output] |
| Real model | Add a marked `@pytest.mark.model` eval test. Run the marked suite outside ordinary CI, applying the two corresponding thresholds. The meeting rate is reported only. [VERIFIED: tests/test_embeddings_model.py:7-14] [CITED: openspec/changes/add-mcp-retrieval/design.md#d5-the-eval-fixed-questions-fixed-thresholds-measured-first] |

**Proposed test commands.** Use `uv run pytest tests/test_eval.py` during implementation if the test module is placed there. Run `uv run pytest` and `uv run ruff check .` at the phase gate. For the model gate use `uv run pytest -m model` once outside CI. [VERIFIED: AGENTS.md:7-14] [CITED: openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md#scenario-thresholds-with-the-real-model]

**Proposed PR evidence commands**, run from the repository root after implementation. Save the three actual stdout lines under each backend in the PR validation section. These commands use fresh temporary directories and the default eval file.

```sh
eval_stores=$(mktemp -d)
uv run mnv ingest data --embedder hash --store "$eval_stores/hash"
uv run mnv eval --store "$eval_stores/hash"
uv run mnv ingest data --embedder model2vec --store "$eval_stores/model2vec"
HF_HUB_OFFLINE=1 uv run mnv eval --store "$eval_stores/model2vec"
```

Ingest exposes `"--embedder", choices=("hash", "model2vec")` and `"--store", type=Path`. The eval invocation comes from the delta spec. Wave 0 adds the fixture and tests alongside the command. [VERIFIED: src/mnv/cli.py:40-43] [CITED: openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md]

## Security Domain

Scope the local CLI's input handling to file reads and JSON decoding. Use a fixed parent lookup, read-only DuckDB and existing store error handling. The existing search uses `duckdb.connect(str(path), read_only=True)`. User-controlled questions are passed as text to the embedder. No new HTTP, session, authentication, or cryptographic interface is proposed. [VERIFIED: src/mnv/semantic.py:31-47]

## Assumptions and Open Questions

The suggested JSON key names and test module location are implementation choices. Current backend rates are unmeasured in this research pass. Verify from the CLI before PR submission.
