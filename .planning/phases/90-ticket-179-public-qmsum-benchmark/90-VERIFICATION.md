---
phase: 90-ticket-179-public-qmsum-benchmark
verified: 2026-12-28T08:30:36Z
status: passed
score: 6/6 must-haves verified
covered_files: [
    ".github/workflows/qmsum.yml",
    ".planning/phases/90-ticket-179-public-qmsum-benchmark/90-01-PLAN.md",
    ".planning/phases/90-ticket-179-public-qmsum-benchmark/90-01-SUMMARY.md",
    "README.md",
    "bench/qmsum.py",
    "docs/audit/qmsum.json",
    "src/mnv/cli.py",
    "src/mnv/retrieval_eval.py",
    "tests/test_qmsum.py"
  ]
covered_digest: "v4:sha256:2753ceb7642ed7719de57cdd7e2a6709e87becdcf188b1cb75952f568ed42f8f"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 90 — Public QMSum benchmark

Initial verification passed. The active v12.0 roadmap places phase 90 after phase 89. It lists no separate success criteria. Plan 90-01 covers the sole mapped requirement, QLT-003 (public benchmark), from group 6 of quality-and-security. The six checks below follow plan order.

| Check | Verdict | Evidence |
| --- | --- | --- |
| 1. QLT-003 | Verified | bench/qmsum.py lines 24–42 and 189–198 use revision 83d7768c1f2b4dfeb091385d3dc7e239b8e5bb7e and three SHA-256 digests. The complete validation loop precedes benchmark(). |
| 2. QLT-003 scenario 1 | Verified | test_checksum_mismatch corrupted the final file. It asserted status 2, empty stdout, exactly one stderr line naming test.jsonl, no conversion, no evaluation and an empty output directory. |
| 3. QLT-003 scenario 2 | Verified | Both test_mapping cases read the actual gold through read_gold. The only range was train-1, first 3, last 7. DuckDB confirmed the endpoints at positions 3 and 7. |
| 4. D4 and EVAL-003 | Verified | test_mapping exercised real retrieval, checked all three credits and both licenses, and confirmed temporary gold removal with and without --out. The synthetic corpus scored 1.0 at rank 10. |
| 5. Lead comments 5 and 7 | Verified | test_scopes_and_splits inspected the stores and query IDs. One three-meeting index and three single-meeting indexes yielded the same six specific queries. Split and overall aggregates matched the evaluator. test_audit checked both recorded runs. |
| 6. QLT-003 and lead comments 5 and 7 | Verified | test_weekly exercised both scopes through main(). From 0.70, 0.68 returned 0 and 0.679999 returned 1. Null and string values failed. The comparison uses Decimal and reads only hash. The CLI rejects --check for model2vec. |

## Recorded measurements

The committed audit records 232 meetings and 1,576 queries per scope for each model. Train, val and test counts were 1,095, 237 and 244. A Python check using math.isclose confirmed all 20 overall metrics matched the query-weighted split means. The audit note explains the lower corpus score. Both runs identify the pinned revision. The default model identifies the pinned potion-base-8M weights. Offline flags are set in bench/qmsum.py lines 75–89.

| Manual run | Corpus recall@10 | Meeting recall@10 | Seconds |
| --- | ---: | ---: | ---: |
| hash | 0.33957275803722503 | 0.8749471235194586 | 1811.21 |
| cached model2vec | 0.36527072758037227 | 0.8879547377326565 | 2051.30 |

The audit is evidence of the recorded runs. This verification used synthetic inputs and did not repeat the downloads. The hosted duration remains unmeasured. The local hash run took over 30 minutes. The lead's 15-minute condition applies to hosted timing.

## Artifacts and wiring

GSD verify.artifacts passed all five files. The README section at lines 639–662 links the audit and BEN-001, gives reproduction commands and explains both scopes. The tests load the script directly. The workflow schedules Monday at 04:00 UTC and runs the hash command with the committed audit path. Its final command propagates the exit status.

GSD verify.key-links matched the workflow link. Its literal path check missed the Python package import. Manual verification confirmed the second link through mnv.retrieval_eval imports, the CLI dispatch at src/mnv/cli.py line 982 and the passing retrieval tests. Both links are wired.

The data flows from verified bytes through convert() to temporary segments and gold. score() ingests the source and reads JSON evaluation rows. summarize() uses the evaluator's aggregate function. check() compares the measured values with the audit. The script emits only aggregate results and attribution.

The diff from the planning commit through code review contains only the five planned files and the phase summary and review. No ranking, translation, search interface, benchmark fixture or third-party dataset changes appeared. The marker scan found no unresolved debt or empty implementations. No shell probes or deferred human checks were declared.

## Offline checks

`uv run --offline --no-sync pytest -q tests/test_qmsum.py::test_mapping tests/test_qmsum.py::test_checksum_mismatch tests/test_qmsum.py::test_scopes_and_splits tests/test_qmsum.py::test_audit tests/test_qmsum.py::test_weekly` passed 13 cases in 9.49 seconds. The parent worker owns the full suite, lint and OpenSpec checks.

No gaps or human verification items.
