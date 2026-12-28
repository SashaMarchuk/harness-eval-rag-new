# Phase 80 — Translator choice research

## User Constraints

Checkout-only research. No network, measurements, installs or commit. The planner should use the source text directly.

<canonical_refs>
- openspec/changes/translate-to-english/proposal.md
- openspec/changes/translate-to-english/design.md
- openspec/changes/translate-to-english/specs/translation/spec.md
- openspec/changes/translate-to-english/specs/benchmark/spec.md
</canonical_refs>

<phase_requirements>
## Phase Requirements

| ID | Research support |
|---|---|
| TRN-002 | D3, candidate checks and artifact validation |
</phase_requirements>

## Project Constraints (from AGENTS.md)

Use GSD and leave OpenSpec intact. Keep requirement prose there. Limit work to the ticket. Test every change without weakening coverage. Use offline fixtures, deterministic embeddings and cached weights only for explicit model tests. Use English for comments and PRs. Check files for secrets and absolute home paths before staging. Apply the media rule for page changes. [VERIFIED: AGENTS.md:7-25] “uv sync”, “uv run pytest”, “uv run ruff check .”, “tests/test_no_local_paths.py”, “PRC-001”.

## Summary

Build the offline scoring and validation path first. Reserve a separate execution step for verified inputs and actual runs. Keep the selected identity in an import-safe module that the later role can consume. [ASSUMED] A1

## Architectural Responsibility Map

| Capability | Primary tier | Secondary tier | Rationale |
|---|---|---|---|
| Input preparation | Local benchmark | External artifact host | Verify downloaded bytes before parsing. [ASSUMED] A1 |
| Inference and scoring | CPU worker | Local cache | Isolate runtime dependencies from the test suite. [ASSUMED] A1 |
| Selection and reporting | Pure Python | Repository artifacts | Recompute from persisted values. [ASSUMED] A1 |

## Standard Stack

Reuse the project runner and test configuration. The local probe returned “uv 0.13.8”. [VERIFIED: pyproject.toml:45-48] “testpaths = ["tests"]”, “addopts = "-m 'not model'"”. [VERIFIED: .github/workflows/ci.yml:25-41] “PYTEST_ADDOPTS: tests bench -k '${{ matrix.shard }}'”.

## Architecture Patterns

[ASSUMED] A1. Input manifest → integrity check → CPU adapter → metrics → validate complete run → D3 selector → report and identity. Abort on invalid input or no winner. Stage outputs before publishing. Keep the runtime identity independent of benchmark imports.

## Candidate verification

[ASSUMED] A2. Screen OPUS-MT multilingual-to-English checkpoints, including opus-mt-mul-en and opus-mt-tc-big-mul-en, plus an independent multilingual checkpoint. Treat these as leads only. For each exact revision inspect publisher terms, upstream weight rights, language coverage, tokenizer routing and CPU format. Save evidence links and file sizes. Reject unclear rights and incomplete coverage. Check for duplicate weights across conversions. Verify the dataset source and hashes separately. No candidate or dataset revision was verified here.

## Don't Hand-Roll

[ASSUMED] A2. Prefer a validated corpus chrF implementation. Record the metric signature and runtime versions. Verify any new dependency through the package gate before installation. Check the documented command in a clean environment.

## Common Pitfalls

[ASSUMED] A1. Check alignment and lengths before pairing rows. Use explicit protected spans with occurrence counts to catch duplicates and substring matches. Use exact counts and unrounded scores for selection. Test ties, empty inputs, invalid scores and stale files. Record CPU, thread count, batch size, warmup, elapsed time and input word count. Count only files needed for inference.

## Code Examples

Reuse lazy loading and explicit snapshot identity. [VERIFIED: src/mnv/embeddings.py:61-68] `repo_id=MODEL_ID,`, `revision=REVISION,`, `local_files_only=local_files_only,`. Use the benchmark loader pattern. [VERIFIED: bench/candidates/reranking/minilm.py:17-25] `options = {"local_files_only": True, "trust_remote_code": False}`.

## Validation Architecture

[ASSUMED] A1. Add offline checks under the default test root. Inject fake adapters and fail on network access. Use independent fixtures for scoring and selection. Read the committed artifacts directly and compare the computed identity with the report and runtime pin. Cover both TRN-002 scenarios. Run focused tests per task, then the repository checks above with both test roots. Keep real runs outside pytest.

## Security Domain

[ASSUMED] A1. Apply input validation to manifests and result files. Verify digests before loading weights. Reject untrusted executable model code and unsafe extraction paths. No authentication or session changes proposed.

## Assumptions Log

- A1 — Proposed implementation and checks. Confirm against the actual runtime and artifact layout.
- A2 — Candidate and metric leads. Verify upstream evidence before selection or installation.

## Screening procedure

Wave 1 task 2 resolves the roster. Check each immutable revision's model card and upstream license before downloading weights. Confirm commercial rights, free access, all four language routes and CPU support. Record evidence and exclude uncertain or duplicate entries. Stop before measurement if fewer than three distinct candidates qualify. Identities remain pending until screening.

## Sources and Metadata

2026-12-28. High confidence in repository patterns from the cited files. Low confidence in external leads pending verification. No external package audit or measurements performed.
