---
phase: 71-doctor
fixed_at: 2026-12-27T07:12:00Z
review_path: .planning/phases/71-doctor/71-REVIEW.md
iteration: 1
findings_in_scope: 1
fixed: 1
skipped: 0
status: all_fixed
---

# Phase 71 Doctor review fixes

## Fixed issues

### CR-01 — A match across the remedy boundary removed part of the endpoint

Commit `9693b5d` updates `src/mnv/doctor.py` and `tests/test_cli_doctor.py`.
Doctor masks the endpoint and surrounding text separately. If the combined text still matches a credential, Doctor prints the masked endpoint alone after the prefix.

## Checks

Eight focused tests passed. The two new cases cover both endpoint boundaries. The follow-up review found no open issues.
