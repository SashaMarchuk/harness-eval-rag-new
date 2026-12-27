---
phase: 71-doctor
fixed_at: 2026-12-27T18:55:17Z
review_path: .planning/phases/71-doctor/71-REVIEW.md
iteration: 1
findings_in_scope: 3
fixed: 3
skipped: 0
status: all_fixed
---

# Phase 71 Doctor review fixes

## Ticket 236

- CR-01. Doctor masks matching spans in local remedies before terminal encoding. A missing-folder test checks the action and the safe part of the path.
- CR-02. Doctor checks the assembled output and inserts a marker wherever a match crosses a variable field boundary. Four cases cover labels, adjacent checks and the final newline.

- CR-03. The renderer now masks matching spans after terminal escaping. The ASCII path regression failed before this change and passed afterward.

All 66 Doctor tests passed. The follow-up review found no open issues.

## Earlier review history


# Phase 71 Doctor review fixes

## Fixed issues

### CR-01 — A match across the remedy boundary removed part of the endpoint

Commit `9693b5d` updates `src/mnv/doctor.py` and `tests/test_cli_doctor.py`.
Doctor masks the endpoint and surrounding text separately. If the combined text still matches a credential, Doctor prints the masked endpoint alone after the prefix.

## Checks

Eight focused tests passed. The two new cases cover both endpoint boundaries. The follow-up review found no open issues.
