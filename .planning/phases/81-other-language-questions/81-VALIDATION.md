---
phase: "81"
slug: other-language-questions
status: complete
nyquist_compliant: false
wave_0_complete: true
created: "2026-12-28"
---

# Phase 81 — Validation Strategy

Use pytest with pyproject.toml and offline hash embeddings. Run the task checks after each task and the full offline suite after the wave. Record elapsed time during execution.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---|---|---|---|---|---|---|---|---|---|
| 81-01-01 | 01 | 1 | BEN-007 | — | Local fixtures | inventory | `uv run --offline pytest tests/test_benchmark.py::test_size_and_spread` | yes | passed |
| 81-01-02 | 01 | 1 | BEN-007 | — | Range validation | counts | `uv run --offline pytest tests/test_benchmark.py::test_other_language_counts` | yes | passed |
| 81-01-03 | 01 | 1 | BEN-007 | — | Local evaluation | integration | `uv run --offline pytest tests/test_config_docs.py tests/test_benchmark.py` | yes | passed |

The count test is created with the new rows. Review question meaning against the cited utterances manually. Follow the plan for CLI evaluation, input isolation, Ruff and strict OpenSpec checks. Run `HF_HUB_OFFLINE=1 uv run --offline pytest` before verification.

## Validation Sign-Off

- [x] Task checks and full suite pass
- [x] No watch flags or remote calls
- [x] Record feedback latency and validation status

[Verification results and timings](81-VERIFICATION.md)

## Planning checks

GSD found 11 failure conditions. Its path probe does not apply to these commands. The table covers each command occurrence. The verification report records the runtime results.

| Tasks | Command | Status | Evidence or reason |
|---|---|---|---|
| 1 | pytest inventory | VALIDATED | Existing test_size_and_spread in tests/test_benchmark.py |
| 1, 3 | mnv ingest | UNVALIDATABLE | Temporary store and new fixtures require execution |
| 1, 3 | mnv eval retrieval | UNVALIDATABLE | New gold file and index require execution |
| 2 | pytest counts | UNVALIDATABLE | Task 2 creates the test |
| 2 | pytest benchmark | VALIDATED | Existing tests/test_benchmark.py |
| 3 | pytest configuration and benchmark | VALIDATED | Both test files exist |
| 3 | pytest suite | VALIDATED | pyproject.toml selects offline tests |
| 3 | Ruff | VALIDATED | AGENTS.md specifies the lint command |
| 3 | OpenSpec | VALIDATED | Existing openspec directory and strict check in the ticket |
