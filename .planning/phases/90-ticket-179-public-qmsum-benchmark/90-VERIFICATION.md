---
phase: 90-ticket-179-public-qmsum-benchmark
verified: 2026-12-28T11:21:49Z
status: passed
score: 6/6 must-haves verified
covered_files: [".github/workflows/qmsum.yml",".planning/phases/90-ticket-179-public-qmsum-benchmark/90-01-PLAN.md",".planning/phases/90-ticket-179-public-qmsum-benchmark/90-01-SUMMARY.md","README.md","bench/qmsum.py","docs/audit/qmsum.json","src/mnv/cli.py","src/mnv/retrieval_eval.py","tests/test_qmsum.py"]
covered_digest: "v4:sha256:5a83c2a1ce5eb23810b7c86a406182ac54f9e86cd816d7743a52f590b175fefd"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 6/6
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 90 — Public QMSum benchmark

Re-verification passed after the weekly comparison fix in dd3f817. The active v12.0 roadmap places phase 90 after phase 89. It lists no separate success criteria. Plan 90-01 covers the sole mapped requirement, QLT-003 (public benchmark), from group 6 of quality-and-security. The six checks below follow plan order.

| Check | Verdict | Evidence |
| --- | --- | --- |
| 1. QLT-003 | Verified | bench/qmsum.py lines 24–42 and 189–198 use revision 83d7768c1f2b4dfeb091385d3dc7e239b8e5bb7e and three SHA-256 digests. The complete validation loop precedes benchmark(). |
| 2. QLT-003 scenario 1 | Verified | test_checksum_mismatch corrupted the final file. It asserted status 2, empty stdout, exactly one stderr line naming test.jsonl, no conversion, no evaluation and an empty output directory. |
| 3. QLT-003 scenario 2 | Verified | Both test_mapping cases read the actual gold through read_gold. The only range was train-1, first 3, last 7. DuckDB confirmed the endpoints at positions 3 and 7. |
| 4. D4 and EVAL-003 | Verified | test_mapping exercised real retrieval, checked all three credits and both licenses, and confirmed temporary gold removal with and without --out. The synthetic corpus scored 1.0 at rank 10. |
| 5. Lead comments 5 and 7 | Verified | test_scopes_and_splits inspected the stores and query IDs. One three-meeting index and three single-meeting indexes yielded the same six specific queries. Split and overall aggregates matched the evaluator. test_audit checked both recorded runs. |
| 6. QLT-003 and lead comments 5 and 7 | Verified | All four test_weekly_audit_boundary cases passed. For each recorded hash score, subtracting 0.02 returned 0 and subtracting 0.020001 returned 1. The CLI tests returned 0 for corpus at 0.68 and 1 for meeting at 0.679999 from 0.70. check() compares each score with before - 0.02 at line 164. The CLI rejects --check for model2vec. |

## Recorded measurements

The committed audit records 232 meetings and 1,576 queries per scope for each model. Train, val and test counts were 1,095, 237 and 244. A Python check using math.isclose confirmed all 20 overall metrics matched the query-weighted split means. The audit note explains the lower corpus score. Both runs identify the pinned revision. The default model identifies the pinned potion-base-8M weights. Offline flags are set in bench/qmsum.py lines 75–89.

| Manual run | Corpus recall@10 | Meeting recall@10 | Seconds |
| --- | ---: | ---: | ---: |
| hash | 0.33957275803722503 | 0.8749471235194586 | 1811.21 |
| cached model2vec | 0.36527072758037227 | 0.8879547377326565 | 2051.30 |

The audit is evidence of the recorded runs. This verification used synthetic inputs and did not repeat the downloads. The hosted duration remains unmeasured. The execution record in 90-01-SUMMARY.md reports a successful local weekly command in 2,703 seconds. The lead specified “more than 15 minutes on the hosted runner” for a fixed sample proposal. The local timing cannot establish that condition.

## Artifacts and wiring

GSD verify.artifacts passed all five files. The README section at lines 691–714 links the audit and BEN-001, gives reproduction commands and explains both scopes. The tests load the script directly. The workflow schedules Monday at 04:00 UTC and runs the hash command with the committed audit path. Its final command propagates the exit status.

GSD verify.key-links matched the workflow link. Its literal path check missed the Python package import. Manual verification confirmed the second link through mnv.retrieval_eval imports, the CLI dispatch at src/mnv/cli.py line 1009 and the passing retrieval tests. Both links are wired.

The data flows from verified bytes through convert() to temporary segments and gold. score() ingests the source and reads JSON evaluation rows. summarize() uses the evaluator's aggregate function. check() compares the measured values with the audit. The script emits only aggregate results and attribution.

The implementation commit 8cc7ad6 changed only the five planned files. The alias protection and boundary fixes in e6e736c and dd3f817 touched the script and tests. The reconciliation brought in separate milestone work. The diff from reconciliation to this review contains only the script, tests and review. No ranking, translation, search interface, benchmark fixture or third-party dataset changes appeared. The marker scan found no unresolved debt or empty implementations. No shell probes or deferred human checks were declared.

## Advisory

None.

## Offline checks

The offline collection command `uv run --offline --no-sync pytest --collect-only -q tests/test_qmsum.py` found 30 cases. Seven separate commands used `uv run --offline --no-sync pytest -q tests/test_qmsum.py::<name>`. All 11 selected cases passed.

| Test | Passed |
| --- | ---: |
| test_checksum_mismatch | 1 |
| test_mapping | 2 |
| test_scopes_and_splits | 1 |
| test_audit | 1 |
| test_weekly_audit_boundary | 4 |
| test_weekly[0.68-0-corpus] | 1 |
| test_weekly[0.679999-1-meeting] | 1 |

The parent worker ran `uv run ruff check .` successfully. `openspec validate --all --strict` passed all 26 checks.

The full suite, `uv run --offline --no-sync pytest -q`, passed 3,954 tests in 539.49 seconds. Five were deselected and one failed as expected. All 30 QMSum cases passed.

No gaps or human verification items.
