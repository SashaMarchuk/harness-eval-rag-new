---
phase: 89-ticket-178-synthetic-generator-and-scale-floors
verified: 2026-12-28T05:13:40Z
status: passed
score: 5/5 must-haves verified
covered_files: [
    ".github/workflows/scale.yml",
    ".planning/phases/89-ticket-178-synthetic-generator-and-scale-floors/89-01-PLAN.md",
    ".planning/phases/89-ticket-178-synthetic-generator-and-scale-floors/89-01-SUMMARY.md",
    "README.md",
    "bench/generate.py",
    "bench/scale.py",
    "bench/test_scale.py",
    "docs/audit/scale.json"
  ]
reviewed_commit: 2abf5efe38897a74f62c3c2ec07e2dc485c8031a
re_verification:
  previous_status: passed
  previous_score: 5/5
  gaps_closed: []
  gaps_remaining: []
  regressions: []
behavior_unverified: 0
overrides_applied: 0
---

# Phase 89 verification

Rechecked ticket 178 after integration. The roadmap lists both IDs and no separate success criteria. Plan 89-01 covers both IDs in the scale delta. Phase 79 records the milestone setup for ticket 204. The worktree contains no GSD fingerprint tool. The reviewed commit identifies the exact file versions via `git ls-tree -r HEAD`.

## Evidence

| Plan reference | Status | Observation |
| --- | --- | --- |
| QLT-001 | Verified | Two CLI calls with the same output path and seed produced 12 matching filenames and byte sequences. Three readers parsed the files. The tests matched three opening questions and multiple lengths. The generator uses a local random seed and 12–60 turns. |
| QLT-002 audit | Verified | Both records passed validation. The ticket owner confirmed the hosted run in comment 7. The candidate workflow ran both sizes. The measurement code times 100 separate CLI calls, uses the median and sorted sample 95, reads child peak RSS and sums store files. |
| QLT-002 CI | Verified | Four boundary tests passed. Each first excess returned exit 1 with the correct metric. Runner, architecture, seed and workload mismatches returned exit 2. |
| QLT-002 incremental | Verified | The test parsed every initial and repeated ingest status, matched the processed names to the edited files and asserted 10 processed and 990 unchanged. |
| D3 and scope | Verified | The workload test raised median latency to p95 and lowered the larger baseline to 0.001 seconds. The check passed in both record orders. The manual workflow uploads both reports. The ticket commits changed only scale, documentation and planning files. |

## Hosted evidence

Comment 7 confirms run 52209414820 on candidate a08429bb73d88fb631c3068cd371fd4bf8e1fc9e. Both records match that identity, seed 42, hash, multilingual and 100 queries. Both show ubuntu-latest, ubuntu26 image 20261214.36.1, x86_64, AMD EPYC 7763, four logical CPUs, Python 3.11.18, uv 0.14.0 and dependency versions.

| Meetings | UTC on 2026-12-28 | Ingest seconds | p50 seconds | p95 seconds | Peak bytes | Store bytes |
| --- | --- | --- | --- | --- | --- | --- |
| 1,000 | 02:26:07 | 143.552795405 | 0.7283816439999953 | 0.7562635200000045 | 318357504 | 13643776 |
| 10,000 | 02:29:47 | 1408.406444178 | 1.9155601449999722 | 1.96111969399999 | 903725056 | 109850624 |

The hosted measurements preceded commit d94647b, which added the comparison at 03:02:32 UTC. The generator and measurement path match the candidate. The integration merge added separate translation work. The local test used the actual ingest and re-ingest commands. The hosted figures come from the committed audit and the owner's confirmation. The 10,000 case used that approved report. The audit matches the version in d94647b.

I ran `scale.validate` on both records and `scale.check` with the hosted 1,000 row as the current report. All four checks passed. The printed limits were 215.32919310750003 seconds for ingest, 1.1343952800000068 seconds for p95, 382029004.8 bytes for peak memory and 16372531.2 bytes for the store.

## Artifacts and links

I traced all six artifacts and three links directly in the worktree.

- `bench/scale.py` imports `generate` and passes the count and seed into `bench/generate.py`. Its configuration selects hash and adds multilingual mode when the configuration class exposes language. The current class lacks that option.
- `.github/workflows/scale.yml` runs measurement and comparison on pull requests and main pushes. It passes `docs/audit/scale.json` as the baseline. The comparison loads both rows and selects the 1,000 row by count.
- `bench/test_scale.py` exercises the CLI and reads the audit. README lines 616–637 document commands, measurement scope and the manual workflow.

## Checks

Ran `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run --offline --locked pytest -q bench/test_scale.py::<name>` with dedicated temporary directories for the named checks. The full run covered all six test functions.

| Name | Passed |
| --- | --- |
| test_deterministic | 1 |
| test_smoke | 1 |
| test_audit | 2 |
| test_ci_floor | 4 |
| test_ci_workload | 1 |
| test_incremental | 1 (100.30 seconds) |

The debt marker scan found no unresolved markers. The plan declares no separate probe scripts. No gaps found.

The full offline run used `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TMPDIR="$PWD" uv run --offline --locked pytest -q tests bench`. This included the ten scale cases alongside the default `tests` directory. Pytest reported 3,899 passed, five model tests deselected by default and one expected failure in 619.39 seconds.

`HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TMPDIR="$PWD" uv run --offline --locked ruff check .` passed. `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` passed all 26 checks. `git diff --check` passed.
