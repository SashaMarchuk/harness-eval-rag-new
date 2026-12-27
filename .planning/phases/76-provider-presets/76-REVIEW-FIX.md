---
phase: 76-provider-presets
fixed_at: 2026-12-27T06:33:25.797Z
review_path: .planning/phases/76-provider-presets/76-REVIEW.md
iteration: 1
findings_in_scope: 1
fixed: 1
skipped: 0
status: all_fixed
---

# Phase 76 provider preset fixes

## WR-01 (provider override hides an invalid file key)

The loader now selects the file schema from the expanded preset type in `src/mnv/config.py`. It keeps the original declaration for overrides. The regression test in `tests/test_provider_presets.py` checks that a command override cannot hide an invalid `argv` key for either Ollama or OpenAI.

## Verification

Before the fix, the Ollama case failed and the OpenAI case passed. After the fix, all 148 configuration and preset tests passed offline in the ticket worktree. Python syntax checks and Ruff passed for both files. The review coordinator handles the commit.
