# Phase 58 — Benchmark and baseline research

## User Constraints

Use the ticket brief and its recorded assumptions. Limit work to group 1.

## Summary

Use the existing retrieval gate as the template. Run the manual check before freezing the set. Keep both stores temporary.

## Architectural Responsibility Map

| Capability | Owner | Supporting layer |
| --- | --- | --- |
| Corpus and evidence | Static fixtures | Production readers |
| Measurement | Local CLI | Temporary index |
| Regression check | Offline tests | Recorded results |

## Project Constraints (from AGENTS.md)

Use GSD and cite OpenSpec IDs. Keep tests offline and intact. Use English comments, avoid local paths and keep changes inside the ticket. Use `uv run pytest` and `uv run ruff check .`. [VERIFIED: AGENTS.md:7-25]

## Phase Requirements

| ID | Research support |
| --- | --- |
| BEN-001 | Reader and gold validation |
| BEN-002 | Manual measurement and offline gate |

## Standard Stack

Use the locked environment. [VERIFIED: pyproject.toml:1-15] `model2vec==0.12.1`. [VERIFIED: pyproject.toml:44-47] `addopts = "-m 'not model'"`.

## Architecture Patterns

Author transcripts → parse → validate gold → measure default → revise difficult cases if necessary → rerun both measurements → freeze results → run offline checks.

## Don't Hand-Roll

Use `read_transcript` and `meeting_id_from_name` for evidence lookup. [VERIFIED: src/mnv/ingest.py:55-74] `def read_transcript(`. [VERIFIED: src/mnv/ingest.py:802-805] `def meeting_id_from_name(name: str) -> str:`.

Use `read_gold` with the answer validator for the answer file. [VERIFIED: src/mnv/retrieval_eval.py:51-64] `def read_gold(path, validator=valid_query_row):`. [VERIFIED: src/mnv/answer_eval.py:8-9] `def valid_row(row):`.

## Common Pitfalls

Check upper bounds against actual parsed lengths and uniqueness across files separately. [VERIFIED: src/mnv/retrieval_eval.py:28-48] `type(first) is int and type(last) is int and 1 <= first <= last`.

Use explicit language and topic metadata keyed by meeting ID. Compare tokens across every relevant span. Count tag unions once per row. Include negative tests for malformed ranges and overlapping words.

## Code Examples

Adapt the existing temporary store and JSON capture. [VERIFIED: tests/test_retrieval_gate.py:16-20] `assert main(["ingest", str(ROOT / "data"), "--embedder", "hash", "--store", str(store)]) == 0`. [VERIFIED: tests/test_retrieval_gate.py:49-55] `assert main(["eval", "retrieval", "--gold", str(GOLD), "--store", str(index), "--json"]) == 0`.

Use a clean shell without configuration overrides. Set `HF_HUB_OFFLINE=1` for both manual commands. Use fresh stores and capture the JSON output outside the repository. [VERIFIED: src/mnv/cli.py:292-305] `eval_parser.add_argument("--json", action="store_true")`.

```sh
uv run mnv ingest tests/eval/bench/meetings --store "$default_store"
uv run mnv eval retrieval --gold tests/eval/bench/retrieval-gold.jsonl --store "$default_store" --json
uv run mnv ingest tests/eval/bench/meetings --embedder hash --store "$hash_store"
uv run mnv eval retrieval --gold tests/eval/bench/retrieval-gold.jsonl --store "$hash_store" --json
```

## Validation Architecture

| ID | Test | Proposed command |
| --- | --- | --- |
| BEN-001 | Corpus and evidence | `uv run pytest tests/test_benchmark.py -k corpus` |
| BEN-002 | Recorded metadata and live hash gate | `uv run pytest tests/test_benchmark.py -k baseline` |
| BEN-002 | Cached default | Manual CLI above |

Wave 0 gap — add the proposed test module. Check both boundary cases independently. Run the full suite, Ruff and `openspec validate --all --strict` at the phase gate.

## Security Domain

Apply ASVS V5 input validation to fixture metadata and evidence. Use temporary stores and omit secrets, hostnames and local paths from saved reports. This work adds no authentication, sessions, access control or cryptography.

## Sources

Use the active proposal, design decisions D1, D2 and D5, benchmark spec and current eval spec. See the local source references above.

## Metadata

Research date 2026-12-26. High confidence in local interfaces. Check the cache and measure scores during execution.
