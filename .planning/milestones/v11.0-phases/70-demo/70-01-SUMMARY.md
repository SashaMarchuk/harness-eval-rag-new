---
phase: 70-demo
plan: "01"
status: complete
requirements-completed: [ONB-001]
completed: 2026-12-27
---

# Phase 70, plan 01

The milestone prerequisite passed `git merge-base --is-ancestor afc2f4e HEAD`. The demo implementation is in db5d635. Commit 895a26b isolated the cleanup test from the process-wide model cache. The README documents the command. The wheel test checked two TXT meetings, one WebVTT meeting and the provenance README.

## Offline measurements

The operator supplied model-cache.md after the first execution. I checked all five files in the pinned minishlab/potion-base-8M snapshot at revision bf8b056651a2c21b8d2565580b8569da283cab23. The weights occupied 30,236,760 bytes. The installed stack used model2vec 0.12.1, huggingface-hub 2.6.0, DuckDB 2.0.1 and NumPy 2.5.5.

I ran the installed `mnv demo` with `sandbox-exec -p '(version 1)(allow default)(deny network*)'` and `HF_HUB_OFFLINE=1`. Each run used a new empty directory for the working directory, home and temporary files. The cached run used `HF_HOME="$cache"` and `HF_HUB_CACHE="$cache/hub"` with the operator's cache. Both exited 0 with empty stderr and no files left in the isolated directory.

- Empty cache, 0.64 seconds. One notice read "Model unavailable. Using keyword search only."
- Pinned cache, 0.80 seconds. No notice. A separate Python profile confirmed calls to `_hybrid_hits`, `hits_for_store` and `merge_hits`.

Both runs answered "When is the launch date?" with June 18 from Launch review, Maya, 01:15. Design review and Support sync followed. The last three lines were `mnv index data`, `mnv search "billing"` and `mnv serve`.

## Checks

- `uv run --offline pytest tests/test_demo.py -k fresh_machine` passed one test.
- `uv run --offline pytest tests/test_demo.py` passed five tests, including the download guard and hybrid score checks with a local test double.
- `uv run --offline pytest tests/test_cli_errors.py` passed two tests.
- `uv run --offline ruff check .` passed.
- `openspec validate --all --strict` passed all 25 checks.
- `uv run --offline pytest` returned 2690 passed, 5 deselected and 1 expected failure in 404.67 seconds.
