# Phase 57 closeout research

## User Constraints

Use the three implementation merges as the audit baseline. Keep OpenSpec maintenance separate and observe the merge gate. Limit changes to closeout records.

## Summary

Use the active proposal, design, four delta specs and task list under `openspec/changes/add-answers-and-evals/`. Match the 13 index IDs and seven checked tasks by group. Count EVAL-007 once across both evaluation groups. [VERIFIED: .planning/REQUIREMENTS.md:3-15 and openspec/changes/add-answers-and-evals/tasks.md:5-16]

## Architectural Responsibility Map

| Capability | Primary tier | Secondary tier | Rationale |
|---|---|---|---|
| Audit | Git history | GSD | Compare each merge with its first parent. |
| Closure | GSD | Git | Preserve the evidence as tracked blobs. |
| Maintenance | OpenSpec | Git | Compare the archived change and resulting specs with the baseline. |

## Project Constraints (from AGENTS.md)

Use offline checks with the default suite. Keep English records, relative paths and all tests. Keep requirement text in OpenSpec. Cite IDs and list canonical references in plans. Reserve OpenSpec edits for post-merge maintenance. [VERIFIED: AGENTS.md:12-26]

## Architecture Patterns

| Group | Merge | Evidence |
|---|---|---|
| 1 | PR #146, fd93cda | Phase 54 and ticket 147 supplement. [VERIFIED: .planning/phases/54-ticket-143-answer-mode-and-cited-responses/54-VERIFICATION.md:104-117] |
| 2 | PR #148, aa55b28 | Phase 55, including plan 55-01 for both unchecked rows. [VERIFIED: .planning/phases/55-retrieval-evals-and-comparison/55-VERIFICATION.md:61-66] |
| 3 | PR #149, c094dbe | Phase 56, including corrective round one. [VERIFIED: .planning/phases/56-judged-evals-and-replay/56-VERIFICATION.md:172-180] |

Check each merge with `git diff --name-only <merge>^1 <merge>`. Compare the baseline and archive using `git ls-tree -r`, matching relative paths and blob IDs for all 46 tracked files in phases 54–56. [VERIFIED: git ls-files .planning/phases/5[456]* and git diff --name-only c094dbe HEAD]

## Common Pitfalls

The merged index still shows `- [ ] **EVAL-002**` and `- [ ] **EVAL-003**`. Use the corresponding `VERIFIED` rows in phase 55 before marking either complete. [VERIFIED: .planning/REQUIREMENTS.md:10-11 and .planning/phases/55-retrieval-evals-and-comparison/55-VERIFICATION.md:61-64]

Use PR #142 (154ccac) as the archive precedent. Check archived links against canonical headings, retain the original phase records and verify state totals. [VERIFIED: .planning/milestones/v8.0-phases/53-ticket-141-close-milestone-v8-0/53-VERIFICATION.md:22-26,35]

## Validation Architecture

| Scope | Check |
|---|---|
| Group 1 | Follow the supplemental command in phase 54. |
| Groups 2 and 3 | Run `uv run --offline pytest -q tests/test_eval*.py tests/test_retrieval*.py tests/test_ci_workflow.py` and inspect gate and replay cases. |
| Final | Run `openspec validate --all --strict`, `uv run --offline pytest -q`, `uv run --offline ruff check .`, `git diff --check` and `uv run --offline pytest -q tests/test_no_local_paths.py` after staging. |

Existing checks cover the gate and replay fixtures. [VERIFIED: .planning/phases/56-judged-evals-and-replay/56-VERIFICATION.md:87-90,178-180 and tests/test_no_local_paths.py:28-44]

## Security Domain

Check archive integrity and tracked paths. The scope covers documentation only. Keep the command isolation evidence with phase 54.

## Environment Availability

Local tools report OpenSpec 1.16.0 and uv 0.13.8. [VERIFIED: openspec --version and uv --version]

## Sources

Use the merged reports and first-parent diffs above. No package installation or external research is needed.
