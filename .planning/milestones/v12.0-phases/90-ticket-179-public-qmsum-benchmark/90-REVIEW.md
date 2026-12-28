---
phase: 90-ticket-179-public-qmsum-benchmark
reviewed: 2026-12-28T11:06:23Z
depth: standard
files_reviewed: 5
files_reviewed_list:
  - bench/qmsum.py
  - tests/test_qmsum.py
  - docs/audit/qmsum.json
  - .github/workflows/qmsum.yml
  - README.md
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

## Narrative Findings (AI reviewer)

No open findings. Reviewed dd3f817 (weekly recall boundary fix) against QLT-003 (public benchmark) and EVAL-003 (retrieval scoring).

The lead specified that the weekly floor “applies to both numbers with the `hash` embedder.” The check compares each score directly with its computed floor. The new tests use both recorded values and exercise equality and a larger drop independently. The scheduled job selects hash, and the audit includes the separate model2vec run.

The local run time in the audit does not establish the hosted runner time.

### CR-01 — Output can destroy the audit (fixed)

**File:** bench/qmsum.py:177-196

**Issue:** Passing the audit directory as output without a check replaces both recorded runs. With a check, a hard link to the baseline passes the resolved path comparison. Writing the report then corrupts the baseline before comparison.

**Fix:** The script compares file identities before starting downloads. Tests cover direct paths, symbolic links and hard links. Each case exits with code 2 and preserves the baseline.
