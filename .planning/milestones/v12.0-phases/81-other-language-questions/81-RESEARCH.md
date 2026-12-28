# Phase 81 — Other-language questions

## User Constraints

Use ticket 206 and the classification result. Work locally with synthetic text. Keep translation and mode comparisons in their own lanes.

## Summary

**Confidence** High. Use a separate question file with the shared meeting inventory. Check its rows independently against parsed transcripts. [VERIFIED: tests/test_benchmark.py:20-58] The existing fixtures use `GOLD = BENCH / "retrieval-gold.jsonl"` and `parsed[key] = read_transcript(path)`.

## Architectural Responsibility Map

| Capability | Primary tier | Secondary tier | Rationale |
|---|---|---|---|
| Fixtures | Local files | Test suite | [VERIFIED: tests/test_benchmark.py:31-34] `key = meeting_id_from_name(path.name)` |
| Evaluation | CLI | Local index | [VERIFIED: tests/test_benchmark.py:68-74] The test invokes `"eval", "retrieval", "--gold", str(GOLD), "--store", str(store), "--json"`. |

<phase_requirements>
## Phase Requirements

| ID | Source | Research support |
|---|---|---|
| BEN-007 | [Benchmark delta](../../../openspec/changes/translate-to-english/specs/benchmark/spec.md) | Inventory and separate count test |
| EVAL-003 | [Evaluation](../../../openspec/specs/eval/spec.md) | Existing reader and range checks |
</phase_requirements>

## Project Constraints (from AGENTS.md)

Use GSD and cite OpenSpec IDs. Keep requirements in OpenSpec. Include tests, preserve existing checks and exclude local paths. Use English comments and offline tools. [VERIFIED: AGENTS.md:5-23] See `uv run pytest` and `uv run ruff check .`.

## Standard Stack

Use existing locked tools. [VERIFIED: uv.lock:1736-1737] `name = "pytest"` and `version = "9.2.0"`. [VERIFIED: uv.lock:2154-2155] `name = "ruff"` and `version = "0.17.6"`. No package additions or registry checks needed.

## Architecture Patterns

Local question file → reader → row validation → inventory lookup → parsed utterances → count assertions. Separately, ingest the shared directory into a fresh hash index and run retrieval against the explicit new path.

## Don't Hand-Roll

Reuse the reader and fixture checks. [VERIFIED: src/mnv/retrieval_eval.py:29-64] The reader uses `1 <= first <= last` and `all(valid_range(item) for item in row["relevant"])`. [VERIFIED: tests/test_benchmark.py:43-54] The fixture checks `assert span["last"] <= len(meetings[key].utterances), span` and `assert all(row["relevant"] for row in retrieval)`.

## Common Pitfalls

- The inventory parser handles every pipe row. Keep new question statistics in prose. Add Ukrainian stop words to the fixture and matching README list. Use unpaired meetings and update reader, language and meeting totals. [VERIFIED: tests/test_benchmark.py:100-169] See `language in STOP_WORDS`, `if pair == "-":`, `assert records.keys() == meetings.keys()` and `assert counts["retrieval"] == len(gold[0])`. [VERIFIED: tests/eval/bench/README.md:3-30] Revise `All questions are in English.` and keep `| retrieval | 240 |` for the original file.
- Count each question once per meeting category using inventory metadata. Keep question language separate. Check actual answer text against each slice during authorship. [VERIFIED: tests/test_benchmark.py:129-131] Use `return utterances[span["first"] - 1:span["last"]]`.
- Preserve both existing inputs. [VERIFIED: bench/run.py:112-115] `gold = read_gold(args.set / "retrieval-gold.jsonl")`. [VERIFIED: bench/lexical_search.py:87-89] `gold = read_gold(ROOT / "tests/eval/retrieval-gold.jsonl")`.
- Add a visible note to the configuration table caption about the hash benchmark override. Preserve loader keys and defaults. [VERIFIED: README.md:48]  ``| `models.<role>` | Embed | Any | `model2vec` |``. [VERIFIED: tests/test_config_docs.py:120-129] `assert documented == expected`. Keep the note outside the parsed rows.

## Code Examples

[VERIFIED: README.md:341-352] Adapt `uv run mnv ingest data --embedder hash --store index` and `uv run mnv eval retrieval --gold gold.jsonl --store index` to the benchmark corpus and new file. Use a clean working directory with no inherited provider configuration. [VERIFIED: tests/test_benchmark.py:64-67] Follow `env.delenv("MNV_CONFIG", raising=False)` and `env.setenv("HF_HUB_OFFLINE", "1")`.

## Validation Architecture

Use the existing pytest configuration. [VERIFIED: pyproject.toml:45-48] `addopts = "-m 'not model'"`.

| ID | Check | Proposed command |
|---|---|---|
| BEN-007 | Counts and evidence | `uv run --offline pytest tests/test_benchmark.py::test_other_language_counts` |
| BEN-001, BEN-002 | Inventory and floors | `uv run --offline pytest tests/test_benchmark.py` |
| RNK-001 | Input isolation | Review the existing readers and original file diff |

Wave 0 gap is the new count test. Run it with the benchmark changes, then run the full offline suite, lint and strict spec validation.

## Security Domain

Apply input validation to local rows and ranges. Use synthetic data and local-only evaluation. Authentication, sessions, authorization and cryptography are outside this fixture change. [VERIFIED: src/mnv/retrieval_eval.py:52-64] The reader checks `if not isinstance(row, dict) or not validator(row):`.

## Sources and Open Questions

Primary sources are the linked specs, design D2, repository tests and CLI examples above. No unresolved scope questions. No new dependencies.
