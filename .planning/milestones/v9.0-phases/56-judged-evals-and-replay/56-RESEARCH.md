# Phase 56 research

## User Constraints

Use the locked decisions and discretion in [56-CONTEXT.md](56-CONTEXT.md). Follow group 3 in [tasks.md](../../../openspec/changes/add-answers-and-evals/tasks.md).

## Project Constraints (from AGENTS.md)

Use GSD and cite OpenSpec directly. Keep tests offline with the hash embedder. Test every change without weakening existing tests. Keep tracked paths portable, comments in English and work within the ticket. Run `uv run pytest` and `uv run ruff check .`. [VERIFIED: AGENTS.md:7-23]

## Summary

Extend the existing stage runner. Keep the replay adapter local to each run. Reuse the structured reply validator and expose the answer pipeline’s selected passages to the evaluator through an internal result.

## Architectural Responsibility Map

| Area | Owner | Source |
|---|---|---|
| Stage dispatch | CLI | [VERIFIED: src/mnv/cli.py:292-306,748-758] `choices=["retrieval"]` |
| Report and comparison | Evaluation runner | [VERIFIED: src/mnv/retrieval_eval.py:232-281] `_compare`, `_evaluate` |
| Structured messages | Role contracts | [VERIFIED: src/mnv/role_contracts.py:82-145] `chat_role_json` |
| Enrichment data | Store | [VERIFIED: src/mnv/enrich_store.py:149-190] `meeting_notes`, `items` |

## Standard Stack

Use the existing Python runtime and pytest suite. [VERIFIED: pyproject.toml:6,33,44-47] `requires-python = ">=3.11"`, `"pytest>=8"`, `addopts = "-m 'not model'"`. No package additions.

## Architecture Patterns

- EVAL-004. Keep the prompt key mapping through scoring. The public result carries citation metadata. The internal mapping can use synthetic IDs for colliding windows. [VERIFIED: src/mnv/answer.py:43-111] `context = _context(hits, config.answer) if relevant else {}`, `"citations": [_citation(context[key]) for key in ids] if cited else []`.
- EVAL-005 and EVAL-006. Use stored enrichment and restrict segment candidates to the target meeting. Check that the test store contains enrichment before scoring. [VERIFIED: src/mnv/enrich_store.py:38-45,149-190] `WHERE meeting_id = ? ORDER BY position`, `meeting_id VARCHAR PRIMARY KEY, summary VARCHAR NOT NULL`, `first_utterance INTEGER NOT NULL, last_utterance INTEGER NOT NULL`.
- EVAL-007. Intercept structured requests before provider construction. Preserve the correction path by wrapping the request callback. [VERIFIED: src/mnv/role_chat.py:14-44] `chat_json`, `validated_json_reply`. [VERIFIED: src/mnv/provider_json.py:157-175] `content = request(request_messages, schema)`.

## Don't Hand-Roll

Reuse the judgment contract and the existing position lookup. [VERIFIED: src/mnv/role_contracts.py:16-30,114-145] `"supported"`, `"expressed"`, `"correct"`. [VERIFIED: src/mnv/retrieval_eval.py:125-151] `positions[kind, item] = (first, last)`.

## Common Pitfalls

Comparison currently hardcodes the stage in its text header. Check both display paths. [VERIFIED: src/mnv/retrieval_eval.py:232-260] `f"retrieval: {len(gold)} rows"`.

The existing aggregation uses the first row for metric names. Test empty inputs and types appearing only in later rows. [VERIFIED: src/mnv/retrieval_eval.py:95-101] `for name in rows[0] if rows else score([], [], cutoffs):`.

## Code Examples

For CFG-001, compare the existing table to the dataclass before editing. [VERIFIED: README.md:76-83] `answer.retrieve_k` and `answer.min_relevance`. [VERIFIED: src/mnv/config.py:316-324] `retrieve_k: int = 20` and `min_relevance: float = 0.5`.

## Validation Architecture

Use `uv run pytest tests/test_*eval*.py tests/test_retrieval_gate.py tests/test_retrieval_compare.py` for focused checks. Include new stage and replay tests in that selection. Run `uv run pytest` for CI parity. [VERIFIED: .github/workflows/ci.yml:29] `run: uv run pytest`.

| Reference | Test focus |
|---|---|
| EVAL-004 | Prompt selection and scripted claims |
| EVAL-005 | Sentence boundaries and segment ranking |
| EVAL-006 | Competing matches and empty sets |
| EVAL-007 | Offline CLI, missing keys, recording and comparison |

Use the current retrieval gate as the regression check. [VERIFIED: tests/test_retrieval_gate.py:49-66] `test_live_baseline`, `test_gate_accepts_equality`, `test_gate_rejects_independent_regressions`.

## Security Domain

Apply input validation to gold and replay records. Use synthetic replies for committed fixtures. Keep diagnostics free of credentials and raw prompts. Follow CFG-003 and reuse the existing configuration digest. [VERIFIED: src/mnv/retrieval_eval.py:114-122] `del settings["credential_names"], settings["diagnostic_credential_names"]`.

## Sources

High confidence for local code findings. See the canonical references in the phase context and the cited source ranges. No external dependencies or open decisions identified.
