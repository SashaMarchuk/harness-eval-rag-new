# Phase 95 research

## User Constraints

Ticket 200 assigns runtime selection to the implementer. Route both packaging files through human review. Keep the manual CPU check separate.

## Summary

Use the audited revision as the reference. Compare installed CPU dependency sizes before choosing a runtime. Local evidence supports the baseline, while the lighter candidate needs verification.

## Architectural Responsibility Map

| Component | Owner | Evidence |
|---|---|---|
| Setting | Configuration | [VERIFIED: src/mnv/config.py:326-363] `rerank: str = "off"` and `"rerank": Field(lambda value: value in ("off", "classify")),` |
| Scoring | Answer path | [VERIFIED: src/mnv/answer.py:22-45] `order = sorted(range(len(hits)), key=scores.__getitem__, reverse=True)` |
| Context | Answer path | [VERIFIED: src/mnv/answer.py:45-54] `if len(selected) == settings.context_k:` |

## Project Constraints (from AGENTS.md)

Use GSD and cite OpenSpec IDs. Keep scope narrow. Preserve tests and use offline fakes. Use English and omit local paths. Run pytest and Ruff during execution.

<phase_requirements>
## Phase Requirements

| ID | Research support |
|---|---|
| ANS-003 | Audit reference and CLI fixture |
| ONB-003 | CLI error assertions |
</phase_requirements>

## Standard Stack

The audit identifies the reference checkpoint. [VERIFIED: bench/candidates/reranking/l6.py:3-8] `PACKAGES = {"torch": "torch", "transformers": "transformers"}` and `revision = "233902d25c440f23af6f7d6e94d2946bac0bee0a"`. The audit used raw logits with batched pairs and truncation at 512 tokens. [VERIFIED: docs/audit/reranking.md:29-31]

The translation extra already declares this stack. [VERIFIED: pyproject.toml:25-30] `translate = ["transformers==5.27.0", "torch==2.14.1", "sentencepiece==0.2.1"]`. The lock includes `name = "tokenizers"` and `name = "huggingface-hub"`. [VERIFIED: uv.lock:710-712,2706-2712]

## Package Legitimacy Audit

Local research only. Before adding a dependency, verify registry identity, provenance and compatibility. Include the findings in the packaging review.

## Architecture Patterns

Request → retrieval → existing eligibility checks → scoring branch → context selection → answer. Reuse the stable sort. Keep the probability threshold in the classifier branch. [VERIFIED: src/mnv/answer.py:22-45] `return [hits[i] for i in order], scores[order[0]] >= settings.min_relevance`.

## Don't Hand-Roll

Use library tokenization and model caching. Keep optional imports at the scoring boundary.

## Common Pitfalls

Check score shape and input order. Test cache reuse across requests. Separate raw logits from probabilities.

## Assumptions Log

| Claim | Verification |
|---|---|
| [ASSUMED] A CPU ONNX runtime may reduce installed size. | Check the pinned graph, tokenizer, CPU wheels and cached files. Compare total installed size and ranking against the audit baseline before selection. |

## Environment Availability

[VERIFIED: local version commands] uv 0.13.8, Python 3.15.2 and OpenSpec 1.16.0. Verify the project interpreter and model cache during execution.

## Validation Architecture

| ID | Fixture | Command |
|---|---|---|
| ANS-003 | [VERIFIED: tests/test_cli_answer.py:123-136] `def test_rerank_by_classify(recorded_answer, monkeypatch, capsys):` | `nice -n 10 uv run --offline pytest tests/test_cli_answer.py -x` |
| ONB-003 | Extend the CLI fixture | Same command |

Run the full offline suite after focused checks. Keep real inference manual. [VERIFIED: pyproject.toml:56-59] `addopts = "-m 'not model'"`.

## Security Domain

Apply input validation and dependency integrity checks. Use a fixed artifact revision and avoid remote code execution. Authentication, sessions, access control and cryptography are outside this change.

## Sources

See the audit, adapter and source references above. Runtime size and cache availability remain unverified.
