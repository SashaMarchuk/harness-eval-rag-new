---
phase: 84
slug: measure-both-modes-set-the-default
status: draft
nyquist_compliant: false
wave_0_complete: false
---

# Phase 84 validation

Run each probe in its task with offline settings. Use synthetic inputs and forbid live provider calls. Check TRN-005 and TRN-006 against the corrected scenarios.

| Task | Probe | Command |
|---|---|---|
| 84-01-01 | Trace a new store from configuration through ingest and find | `uv run pytest tests/test_translation_ingest.py tests/test_cli_ingest.py -x` |
| 84-01-02 | Run the OpenSpec correction task within this ticket | `openspec validate --all --strict` |
| 84-02-01 | Carry mode through each build plan | `uv run pytest tests/test_build_lifecycle.py tests/test_build.py -x` |
| 84-02-02 | Exercise preflight and rebuild paths | `uv run pytest tests/test_build_concurrency.py tests/test_translation_ingest.py -x` |
| 84-03-01 | Separate package detection from model loading | `uv run pytest tests/test_translation_groups.py tests/test_translation_ingest.py -x` |
| 84-03-02 | Connect command warnings and retries | `uv run pytest tests/test_cli_ingest.py tests/test_build_lifecycle.py tests/test_demo.py -x` |
| 84-03-03 | Verify warning-free demo and replay | `uv run pytest tests/test_demo.py tests/test_translation_ingest.py -x` |
| 84-04-01 | Apply mode provenance to semantic search and enrichment | `uv run pytest tests/test_question_mcp.py tests/test_bilingual_results.py tests/test_eval.py -x` |
| 84-04-02 | Exercise HTTP and web readers | `uv run pytest tests/test_question_web.py tests/test_question_answer.py tests/test_api.py tests/test_api_meeting.py -x` |
| 84-05-01 | Share query preparation between retrieval and find | `uv run pytest tests/test_retrieval_eval.py tests/test_question_translation.py -x` |
| 84-05-02 | Verify the answer evaluation path | `uv run pytest tests/test_question_answer.py tests/test_eval.py tests/test_retrieval_eval.py -x` |
| 84-06-01 | Show the effective mode in doctor | `uv run pytest tests/test_cli_doctor.py tests/test_doctor.py -x` |
| 84-06-02 | Update README examples and table | `uv run pytest tests/test_config_docs.py -x` |
| 84-07-01 | Run the two search paths against one corpus | `uv run pytest tests/test_language_modes.py -x` |
| 84-07-02 | Compute paired statistics and render both reports | `uv run pytest tests/test_language_modes.py tests/test_benchmark.py -x` |
| 84-08-01 | Record the cached model run and hash replay | `uv run pytest tests/test_language_modes.py -x` |
| 84-08-02 | Enforce the recorded floors | `uv run pytest tests/test_language_modes.py -x` |
| 84-08-03 | Run the final offline checks | `uv run pytest && uv run pytest bench && uv run ruff check . && openspec validate --all --strict` |

## Manual checks

Check the pinned translator and embedder caches before running 84-08-01. Stop on missing weights. Follow 84-08-01 for both benchmark runs. Compare the paired results against comment 3 of ticket 209. Review the audit files and the execution result together.

## Final checks

Run 84-08-03 with `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1` and `UV_OFFLINE=1`.

- `uv run pytest`
- `uv run pytest bench`
- `uv run ruff check .`
- `openspec validate --all --strict`
