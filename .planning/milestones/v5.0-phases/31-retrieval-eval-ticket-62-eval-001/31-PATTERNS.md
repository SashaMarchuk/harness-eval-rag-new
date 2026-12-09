# Phase 31 retrieval evaluation pattern map

## File Classification

| Planned file | Role | Data flow | Tracked analog | Match |
| --- | --- | --- | --- | --- |
| `src/mnv/cli.py` | controller | request-response | Same module, semantic command | Exact |
| `src/mnv/eval.py` | service | batch | `src/mnv/semantic.py` | Role |
| `tests/test_eval.py` | test | batch | `tests/test_cli_semantic.py`, `tests/test_embeddings_model.py` | Role |
| `tests/eval/retrieval.json` | config | file-I/O | None | No fixture analog |

## Pattern Assignments

- **CLI.** Register path arguments using the convention at `src/mnv/cli.py:58`, `semantic_parser.add_argument("--store", type=Path, default=DEFAULT_INDEX_DIR)`. Dispatch before the index fallback at line 83. Follow the local imports and command-specific exception handling at lines 128–139.
- **Evaluator.** Call `semantic_search(store_dir, query, layer, limit)` at `src/mnv/semantic.py:31` and consume `hit.item_id` (line 24). The ranker already selects the stored backend and applies the stable sort at lines 37–51. For parent membership, use the read-only connection idiom at line 36, `with duckdb.connect(str(path), read_only=True) as conn:`, and fetch the utterance-to-segment mapping once per store.
- **Tests.** Use the sample-data path and installed console entry point from `tests/test_cli_semantic.py:12–13`. Lines 18–23 isolate ingest stdout via `capsys.readouterr()`. Lines 26–35 capture the actual console exit code and stdout. Use `@pytest.mark.model` from `tests/test_embeddings_model.py:7` on the real-backend case.

## Shared Patterns

CLI handlers report store failures on stderr and return integer status codes (`src/mnv/cli.py:135–139`). Keep presentation in the handler so tests can inspect numeric results before formatting.

## No Analog Found

The repository has no tracked nested JSON fixture under `tests/`. Populate the data from the [canonical questions](../../../openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md#scenario-the-questions). The evaluator and test module names above are proposed locations.

## Metadata

Mapped 2026-12-09. Four planned files, three with matches. Four tracked source and test analogs inspected.
