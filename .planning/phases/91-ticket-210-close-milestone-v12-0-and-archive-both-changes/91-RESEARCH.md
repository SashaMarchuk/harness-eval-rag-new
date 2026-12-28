# Phase 91 closeout research

## User Constraints

Use the final implementation merge as the evidence boundary. Keep milestone completion and OpenSpec maintenance separate. Use the ticket's order for both changes. No runtime edits or new dependencies.

## Summary

Use the prior closeout's audit table and compare archived paths, modes and Git blobs with the merged tree. Preserve historical links and record the new evidence separately. [VERIFIED: .planning/milestones/v11.0-MILESTONE-AUDIT.md:46-50] “The archive preserves all 107 merged files and six closeout files by path, mode and Git blob.” The old counts apply only to that milestone.

## Architectural Responsibility Map

| Scope | Owner | Check |
| --- | --- | --- |
| Milestone records | GSD | Compare evidence before and after relocation |
| Specification maintenance | OpenSpec | Compare both deltas and affected current specs |
| Regression evidence | Existing offline suite | Capture results without replacing baselines |

## Project Constraints (from AGENTS.md)

Keep requirement prose in OpenSpec. Read both proposals, designs and all four deltas. Use English and repository-relative paths. Test every change without skipping or weakening tests. Avoid network models and downloads. Keep the page media rule for page changes. Keep GSD out of OpenSpec edits. [VERIFIED: AGENTS.md:11-23] “GSD never edits `openspec/`.”

## Phase Requirements

Use these as audit keys. Match each row to the corresponding group in the two task lists. [VERIFIED: openspec/changes/translate-to-english/tasks.md:5-18 and openspec/changes/quality-and-security/tasks.md:5-21]

| Group | IDs | Evidence to inspect |
| --- | --- | --- |
| Translation 1 | TRN-002 | Phase 80 |
| Translation 2 | BEN-007 | Phase 81 |
| Translation 3 | TRN-001, TRN-003, TRN-005, TRN-007 | Phase 82 and subsequent corrections |
| Translation 4 | TRN-004, TRN-008 | Phase 83 and subsequent corrections |
| Translation 5 | TRN-006 | Phase 84 and benchmark replay |
| Quality 1 | SEC-001 | Phase 85 and follow-up |
| Quality 2 | SEC-002 | Ticket 175 merge and test evidence |
| Quality 3 | SEC-003, SEC-005 | Phase 87 and final security delta |
| Quality 4 | SEC-004 | Phase 88 |
| Quality 5 | QLT-001, QLT-002 | Phase 89 and scale workflow |
| Quality 6 | QLT-003 | Phase 90 |

## Standard Stack

Use the installed GSD and OpenSpec tools plus the locked Python environment. No package installation or runtime migration. Verify tool availability during execution.

## Architecture Patterns

Follow the first-parent implementation history through the merge named in the ticket. Compare every group with its final delta, report and tests. Include the opening phase separately. Reconcile the index and roadmap before completion. Save the audit with links to the relocated records. After GSD completion, perform separate OpenSpec maintenance and validate the final tree.

## Don't Hand-Roll

Use the existing floor comparisons and archive commands. Keep original records intact. Check the four affected current requirements individually against TRN-008 and the merged implementation.

## Common Pitfalls

- Verify the four plan and summary pairs in phase 83 against its report. [VERIFIED: .planning/phases/83-question-translation-and-results/83-VERIFICATION.md:6] “83-04-SUMMARY.md” occurs alongside the first three pairs.
- The first-parent history identifies pull request 259 for ticket 175 at merge d270c0e. Use that merge and the reader tests for SEC-002. Do not invent a phase 86 report. [VERIFIED: git log --first-parent --oneline 20a095c -40 and tests/test_reader_fuzz.py:325-330] “def test_every_reader_is_fuzzed():”
- Compare every security heading with the index, including SEC-005. Verify later provider replay and five translation limit changes against the final source and tests. Treat earlier reports as historical evidence.

## Validation Architecture

Run the full offline pytest suite, Ruff, tracked-path test and strict OpenSpec validation after maintenance. Compare both modes by group using recorded inputs. [VERIFIED: tests/test_language_modes.py:152-157] “driver.check_floors(actual, report["runs"]["hash"])”

Use the existing scale workflow with a temporary report. Keep the actual runner identity and record any mismatch. [VERIFIED: .github/workflows/scale.yml:30-33]

## Code Examples

```sh
uv run --offline --locked python bench/scale.py measure --meetings 1000 --seed 42 --out scale-1000.json
uv run --offline --locked python bench/scale.py check --baseline docs/audit/scale.json --current scale-1000.json
```

## Security Domain

The work touches documentation only. Check input integrity through the merged evidence and strict validation. Review SEC-001 through SEC-005 against the final security delta. No authentication, session, access or cryptographic changes. Reject unrelated changes and avoid copying raw logs into tracked files.

## Sources and confidence

High confidence for the local task lists, prior audit and checked recipes. Execution results remain open until the closeout runs. No new dependencies or external research.
