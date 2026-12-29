---
phase: 95-local-reranker
verified: 2026-12-29T01:14:51Z
status: passed
score: 5/5 must-haves verified
covered_files: [".planning/phases/95-local-reranker/95-01-PLAN.md",".planning/phases/95-local-reranker/95-01-SUMMARY.md","README.md","pyproject.toml","src/mnv/answer.py","src/mnv/cli.py","src/mnv/config.py","src/mnv/rerank.py","tests/test_cli_answer.py","tests/test_config.py","tests/test_config_docs.py","tests/test_console_script.py","tests/test_eval_ci.py","uv.lock"]
covered_digest: "v4:sha256:dfca030689b76f83da3612d98b56ec135ff057dee7ea907e4103e509bdd78854"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 95 — Local reranker verification

Initial review of plan 95-01 and task group 3. The roadmap lists ANS-003 (optional reranking) only. The linked [delta](../../../openspec/changes/ranking-for-every-language/specs/answer/spec.md) and [ONB-003 error contract](../../../openspec/specs/onboarding/spec.md) supplied the scenarios. No other requirements map to this phase.

## Observations

| Plan reference | Status | Evidence |
| --- | --- | --- |
| ANS-003, first truth | Verified | `test_rerank_off[None]` and `test_rerank_off[off]` matched the answer prompt IDs to search results. Both scorers had failure hooks. |
| ANS-003, second truth | Verified | `test_rerank_by_classify` checked all three prompts against their passage texts and the question. `test_rerank_by_local` checked the question and input order. Both recorded prompt IDs in positions 2, 3, 1 for scores 0.1, 0.9, 0.5. `test_rerank_ties[classify]` and `test_rerank_ties[local]` recorded 3, 1, 2 with the first two inputs tied. |
| ANS-003, third truth | Verified | `test_rerank_lazy_load` observed zero requests for empty input. Two scoring calls used one tokenizer request, one graph request and one CPU session. The test matched the model and revision literally. The README at lines 95 and 415 lists the modes, default, model, English-only label and install command. Both documentation checks passed. |
| ANS-003, fourth truth and ONB-003 | Verified | `test_rerank_missing_extra` removed the runtime import. The CLI returned 1 and wrote exactly `mnv: error: local reranking requires the rerank extra. Run uv sync --extra rerank` plus one newline. The answer command never ran. |
| ANS-003, plan prohibition | Verified | The merge-base comparison found 62 reachable dependencies plus the root on both sides. Only the root's optional metadata differed. Tests used fake scorers and stubbed downloads. |

## Artifacts and data flow

The GSD artifact check passed 3/3. Its key link query returned 0/3 because it searched for target paths in source files. Manual tracing confirmed all three links.

- `src/mnv/config.py:326,363` supplies the default and accepted values. `src/mnv/answer.py:24,33–47` reads the same settings. The configuration override test exercised both file and environment input.
- `src/mnv/cli.py:940` calls `answer_result`. Retrieved texts and the prepared question enter `_rank` at `src/mnv/answer.py:133`. The local branch calls `rerank.score` at line 38. The scorer converts paired inputs into tensors and returns finite session logits. The stable descending sort feeds context selection and the answer role. The CLI handles `RerankError` at line 259.
- `pyproject.toml:27` matches `uv.lock:1325–1329` and the extra markers at lines 1353, 1360 and 1366. The new lock records are ONNX Runtime and FlatBuffers. The recorded incremental wheel contents total 85,035,149 bytes on macOS ARM64 with Python 3.13. The audited L6 stack alone lists 381,769,749 direct package bytes in `docs/audit/reranking.md:82`.

## Test quality and checks

The eight named CLI cases above each passed separately with `nice -n 10 env HF_HUB_OFFLINE=1 UV_OFFLINE=1 .venv/bin/pytest -q -p no:cacheprovider tests/test_cli_answer.py::<case>`. No disabled cases, circular expectations or unresolved debt markers appeared in the ticket changes. The tests compare captured values against fixed orders, independent search results and exact error text. The phase declares no shell probes or separate context decisions.

The parent worker ran these additional offline checks at the reviewed revision.

- Focused pytest on `test_cli_answer.py`, `test_config.py`, `test_config_docs.py` and `test_answer.py` with `-k 'rerank or readme_configuration_table or readme_answer_workflow'` passed 14 cases with 117 deselected.
- A synthetic WordLevel tokenizer with pair special tokens exercised production scoring against a fake ONNX session. Inputs of 512, 513 and 4,008 tokens produced tensors of shape (3, 512) and three scores.
- `uv lock --check` resolved 118 packages. `uv run ruff check .` passed. `openspec validate --all --strict` passed 27 checks.

## Operator checkpoint

Ticket 200 comment 6 records the decision. “I approve the pyproject.toml and uv.lock changes at this revision.” The approved package revision was `0f2428d`. The comparison `git diff --exit-code 0f2428d HEAD -- pyproject.toml uv.lock` returned 0. The operator reported a successful locked install.

The operator populated the cache during first use and ran a separate offline CPU check. “The independent manual test passed.” The pinned revision `233902d25c440f23af6f7d6e94d2946bac0bee0a` ran with CPUExecutionProvider. The question was “When was the release?” The three passages were “The team discussed the roadmap.”, “The release was on May 12, 2026.” and “The meeting covered staffing.” Both runs returned finite logits `[-11.00515365600586, 8.491653442382812, -11.08843994140625]`. The second passage ranked first. The cache recorded one miss and two hits.

The current worktree lacked the runtime and run cache. This verification used the operator's accepted evidence for the manual check. No weights were downloaded during verification.

The full offline suite passed with `nice -n 10 uv run pytest -q`. It recorded 4,161 passes, one expected failure and five deselected model cases in 545.62 seconds.

## Conclusion

All five plan checks passed. No open human checks or gaps remain for ANS-003.
