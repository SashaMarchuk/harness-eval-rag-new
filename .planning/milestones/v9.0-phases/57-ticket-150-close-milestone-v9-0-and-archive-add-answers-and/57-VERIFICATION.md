---
phase: 57-ticket-150-close-milestone-v9-0-and-archive-add-answers-and
verified: 2026-12-25T23:07:02.154Z
status: gaps_found
score: 6/6 phase must-haves verified, 1 ticket acceptance gap
covered_files: [".planning/MILESTONES.md",".planning/PROJECT.md",".planning/ROADMAP.md",".planning/STATE.md",".planning/milestones/v9.0-MILESTONE-AUDIT.md",".planning/milestones/v9.0-REQUIREMENTS.md",".planning/milestones/v9.0-ROADMAP.md",".planning/milestones/v9.0-phases/57-ticket-150-close-milestone-v9-0-and-archive-add-answers-and/57-01-PLAN.md",".planning/milestones/v9.0-phases/57-ticket-150-close-milestone-v9-0-and-archive-add-answers-and/57-01-SUMMARY.md",".planning/milestones/v9.0-phases/57-ticket-150-close-milestone-v9-0-and-archive-add-answers-and/57-02-PLAN.md",".planning/milestones/v9.0-phases/57-ticket-150-close-milestone-v9-0-and-archive-add-answers-and/57-02-SUMMARY.md",".planning/state.json","openspec/changes/add-answers-and-evals/specs/access/spec.md","openspec/changes/add-answers-and-evals/specs/answer/spec.md","openspec/changes/add-answers-and-evals/specs/eval/spec.md","openspec/changes/add-answers-and-evals/specs/mcp/spec.md","openspec/changes/add-answers-and-evals/tasks.md","tests/eval/answer-gold.jsonl","tests/eval/extraction-gold.jsonl","tests/eval/replay/replies.jsonl","tests/eval/retrieval-gold.jsonl","tests/eval/summary-gold.jsonl","tests/test_eval_ci.py","tests/test_retrieval_gate.py"]
covered_digest: "v4:sha256:3c8274188a7388f27d7db4f6f4cc64a70f9d0de4838061d849b214d490dda85a"
behavior_unverified: 0
overrides_applied: 0
gaps:
  - truth: "Ticket 150 OpenSpec archive"
    status: failed
    reason: "The change remains active. No dated archive exists. The audit schedules maintenance after merge."
    artifacts:
      - path: openspec/changes/add-answers-and-evals
        issue: "Active change at verification time"
    missing:
      - "Post-merge archive, canonical comparison and strict validation of the archived result"
---

# Phase 57 milestone closeout verification

The archived roadmap places the maintenance step after the merge. Both plans meet their GSD checks. Ticket 150 still lacks the OpenSpec archive. This is an observed gap. No human decision is required to identify it.

## Observable checks

| Plan | Result | Evidence |
| --- | --- | --- |
| 57-01 | Verified | The four delta files and the archived index match on 13 unique IDs, titles and paths. Seven checked task rows match the audit. The three merge records contain the corresponding reports. |
| 57-01 | Verified | The index diff changed only EVAL-002 and EVAL-003. Phase 55 lines for command, configuration, scoring and aggregation carry VERIFIED results. |
| 57-01 | Verified | The fresh retrieval gate and both offline suites passed. See commands below. |
| 57-02 | Verified | Every one of the 46 original files matches the merged baseline by relative path, mode and Git blob. The audit lists all 46. |
| 57-02 | Verified | The roadmap lists 4, 3, 5 and 2 completed plans. All 14 files exist. The project, milestone and state records show completion. |
| 57-02 | Verified | The audit and milestone log place OpenSpec maintenance after the closeout merge. The branch changes only planning files. |
| Ticket 150 | Failed | The live change remains in place. The archive and post-archive checks are missing. |

## Requirements and merged evidence

Checked the linked source files under `openspec/changes/add-answers-and-evals/specs/`. Compared each report to the file in its merge with `git show`. All three reports matched byte for byte and had status passed. The table links the seven task rows to the implementation records.

| Task | Merge and phase | IDs and test evidence |
| --- | --- | --- |
| 1.1 | PR #146, answers and command isolation, phase 54 | ANS-001 through ANS-005, MCP-010 and ACC-003. See `test_cited_answer`, `test_invented_citation`, `test_rerank_by_classify`, `test_two_claims`, `test_nothing_relevant`, `test_invalid_credentials_never_open_stores` and `test_answers_respect_access`. The final report includes plan 54-04 and the HTTP corrections. |
| 2.1 | PR #148, retrieval, phase 55 | EVAL-002, EVAL-003 and EVAL-007. The report covers `test_config_options_and_formats`, `test_dry_run`, `test_rank_two`, `test_metric_exclusions` and both comparison paths. |
| 2.2 | PR #148, retrieval | The gold fixture, measurement, thresholds and gate appear in that order in the merge history. The parity test passed for all 20 rows. |
| 2.3 | PR #148, retrieval | The first-parent diff includes README changes. The report covers the CLI examples. |
| 3.1 | PR #149, judged evaluations and replay, phase 56 | EVAL-004, EVAL-005, EVAL-006 and EVAL-007. The report covers `test_judgments`, `test_sentence_evidence`, `test_empty_inputs`, `test_record_miss_and_replay` and the corrected extraction means. |
| 3.2 | PR #149, judged evaluations and replay | `test_offline_stage` ran all three stages with both provider constructors blocked. The gold files and replies are tracked. |
| 3.3 | PR #149, judged evaluations and replay | `test_milestone_configuration` checked the README table. |

The 13 unique IDs count EVAL-007 once across phases 55 and 56.

## Artifacts and links

The GSD artifact checks passed for the milestone audit and roadmap. The literal key-link checks returned 1 for both plans. Manual link resolution confirmed the archived roadmap links to the audit and the audit links to the archived requirements index. The active index moved during closeout. All links in the three milestone documents resolve. The audit supplies four replacement references for the original phase 56 records. The original files retain their merged contents.

The active roadmap query returned no phase detail after closeout. The archived roadmap contains the phase goal and both plans. There are no later phases in this milestone. The phase changed documentation only. No executable probes, rendered data or human checks apply. The closeout records had no unresolved debt markers.

## Commands and results

- `git log --oneline --first-parent -10 c094dbe` confirmed the three merges and PR #142, the earlier closeout. `git merge-base --is-ancestor <merge> HEAD` passed for the answers merge `fd93cda`, retrieval merge `aa55b28` and replay merge `c094dbe`. The corresponding `git diff <merge>^1 <merge>` checks showed one, three and three task ticks.
- `git diff 9fc1c94 6134b5a -- .planning/REQUIREMENTS.md` compared the classification and audit commits. Only the two retrieval ticks changed.
- `git log --oneline --reverse 987122f^..aa55b28` confirmed the fixture, measurement, thresholds and gate sequence.
- `git ls-tree -r c094dbe -- .planning/phases` and `git ls-tree -r HEAD -- .planning/milestones/v9.0-phases` matched all 46 entries after prefix replacement. `git ls-files tests/eval` listed the four gold files, legacy retrieval data and recorded replies.
- `git diff --check c094dbe HEAD` and `git diff --cached --check` passed. `git diff --name-only c094dbe HEAD -- . ":!.planning"` returned no paths.
- `openspec validate --all --strict` passed all 19 items, including the active change.
- `uv run --offline --frozen ruff check .` passed.
- `uv run --offline --frozen pytest -q tests/test_no_local_paths.py` passed both tests.
- `uv run --offline --frozen pytest -q tests/test_http*.py tests/test_command_provider.py tests/test_cli_answer.py tests/test_answer.py tests/test_cli_serve.py` passed 158 tests.
- `uv run --offline --frozen pytest -q tests/test_eval*.py tests/test_retrieval*.py tests/test_ci_workflow.py` passed 176 tests with two model tests deselected. The gate accepted equality and caught independent regressions at 0.8999 and 0.8499.
- A fresh temporary index using `mnv ingest data --embedder hash --store <index>` and `mnv eval retrieval --gold tests/eval/retrieval-gold.jsonl --store <index> --json` through the CLI entry point returned 20 rows, zero exclusions, recall at five of 1.00 and mean reciprocal rank at ten of 0.95.
- `uv run --offline --frozen pytest -q` passed 2,653 tests with five model tests deselected in 301.20 seconds.
- `git ls-files "openspec/changes/archive/*add-answers-and-evals*"` returned no files. Strict validation covered the live change only. The separate maintenance step must verify the dated files, the canonical blocks and the resulting behavior.
