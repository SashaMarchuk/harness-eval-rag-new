---
phase: 69-ticket-163-close-milestone-v10-0-and-archive-the-component-a
verified: 2026-12-26T22:23:29.254152+00:00
status: passed
score: 3/3
covered_files: [".github/workflows/ci.yml",".github/workflows/pr-media.yml",".planning/milestones/v10.0-MILESTONE-AUDIT.md",".planning/milestones/v10.0-REQUIREMENTS.md",".planning/milestones/v10.0-ROADMAP.md",".planning/milestones/v10.0-phases/69-ticket-163-close-milestone-v10-0-and-archive-the-component-a/69-01-PLAN.md",".planning/milestones/v10.0-phases/69-ticket-163-close-milestone-v10-0-and-archive-the-component-a/69-01-SUMMARY.md","bench/results/chunking/current.json","bench/results/chunking/fixed.json","docs/audit/REPORT.md","openspec/changes/archive/2026-12-27-audit-open-alternatives/design.md","openspec/changes/archive/2026-12-27-audit-open-alternatives/proposal.md","openspec/changes/archive/2026-12-27-audit-open-alternatives/specs/benchmark/spec.md","openspec/changes/archive/2026-12-27-audit-open-alternatives/tasks.md","openspec/specs/benchmark/spec.md","tests/test_benchmark.py"]
covered_digest: "v4:sha256:ae7b2dc8737b485d368c99248336cb9e5531ca9402d2e43d945959f6f33318e0"
behavior_unverified: 0
overrides_applied: 0
---

# GSD execution checks

The [audit](../../v10.0-MILESTONE-AUDIT.md) maps the eleven merges to six benchmark IDs. The index contains six checked entries. The hash floors, repeated comparison and three hosted revisions passed. The original evidence inventory contains 93 files. The [handoff](69-01-SUMMARY.md) identifies the last implementation merge and the separate maintenance checks.

This gate covers the GSD inputs. The worker checks the resulting archive and maintenance commit separately before reporting execution.

## Independent verification of ticket 163

Verified 2026-12-26T22:55:52Z. The execution gate above covers the inputs. This verification checked the final archive and maintenance against the merged tree. All three plan checks passed.

### Merged evidence

I checked the [audit ledger](../../v10.0-MILESTONE-AUDIT.md) against Git. For each row, `git show` matched the pull request, `git merge-base --is-ancestor` confirmed inclusion in the last implementation merge, and `git cat-file -e` found the source at the listed merge. All local ledger links resolved. The table follows the ten task groups and the separate investigation.

| Group | Phase | Pull request | Merge | Evidence |
| --- | --- | --- | --- | --- |
| 1 | 58 | 181 | cdb6ae4 | BEN-001 and BEN-002. 40 meetings, 240 retrieval rows, 60 answer rows. Default recall@5 was 0.5625. |
| 2 | 59 | 186 | 051aa12 | BEN-003 and BEN-006. Runner parity, repeatability and shard coverage passed. |
| 3 | 60 | 191 | f5b1042 | BEN-004. Chunking has four result files. |
| 4 | 61 | 192 | 46b879e | BEN-004. Embeddings has four result files. |
| 5 | 62 | 189 | f4d280d | BEN-004. Store has four result files. |
| 6 | 63 | 193 | a0459ad | BEN-004. Lexical fusion has five result files. |
| 7 | 64 | 187 | 4140bf7 | BEN-004. Reranking has five result files. Later replay resolved the original gap. |
| 8 | 65 | 188 | e82e612 | BEN-004. Metrics has four result files and a library comparison. |
| 9 | 66 | 190 | 49eab96 | BEN-004. Readers and packaging have seven and thirteen JSON files. The audit records macOS and Linux timings and the Windows limitation. |
| 10 | 67 | 195 | 653a836 | BEN-005. Ticket 161 merged the eight decisions and follow-up work. |
| Investigation | 68 | 211 | 56fe77e | Ticket 194 merged the cross-language evidence. The embedding decision remains provisional. |

Ten prior verification records passed. Phase 64 preserved its original `gaps_found` verdict for the missing MiniLM L2 replay. I compared both current and L2 JSON files in `bench/results/reranking/` against `cross-language/`. All 240 rows per arm and all other fields matched except build time, peak memory and both latency measurements. The replay supplied the missing evidence. I checked ticket 194 comment 8 with `gh issue view` and confirmed the accepted strict expected failure in `tests/test_cross_language.py`.

### Archive and completion

- `git ls-tree -r` matched 93 original files from the final implementation merge to their archived paths, modes and blobs. The archive adds five phase 69 files. All six index entries are checked. The roadmap and both state files agree on completion. The milestone record lists 12 phases and 16 plans.
- The GSD artifact check rejected the archive directory as a file. The link check required a repository-root path. I verified the directory contents directly and resolved the relative link in `.planning/ROADMAP.md` to `.planning/milestones/v10.0-ROADMAP.md`. The phase goal is in that archived roadmap.
- `gh pr view 151` confirmed the prior timing exception. The last implementation merge preceded the GSD closeout commit `206f514` and separate OpenSpec maintenance commit `c3c4995`. The closeout commit remains on the worker branch.
- Git showed four exact OpenSpec renames. The active change is gone. The six canonical blocks match the archived delta byte for byte. The only other difference outside planning and OpenSpec is the corrected design link in the decision report. No product, test, dependency, workflow or unrelated specification changes appeared. `git diff --check 56fe77e HEAD` passed.

### Offline checks

- With `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1`, `uv run --offline pytest -q` returned 2,683 passed, five model tests deselected and one expected failure. The separate `uv run --offline pytest -q bench` run passed 87 tests.

- `openspec validate --all --strict` passed all 25 items. `uv run --offline ruff check .` passed.
- `uv run --offline pytest -q tests/test_no_local_paths.py tests/test_benchmark.py::test_ci_floors` passed all three tests. A separate run of the hash fixture measured recall@5 of 0.4666666666666667 against 0.4466666666666667 and mrr@10 of 0.3915839947089947 against 0.3715839947089947.
- `uv run --offline python bench/compare.py bench/results/chunking/current.json bench/results/chunking/fixed.json` returned zero gains and zero interval endpoints for all four quality metrics. Build time fell 76.32%, query p95 rose 11.40% and peak memory fell 1.67%. The recorded fixed chunking decision follows design D4 on cost.

### Hosted timing

I checked `gh run list` and `gh run view --json jobs,headSha,conclusion` against the workflow timeouts. All 15 jobs for the last three revisions of the benchmark runner pull request 183 passed. The durations matched the ledger. The shortest margin was 294 seconds. The latest three repository pull request revisions also passed all 15 jobs.

| Revision | CI run | Four job durations in seconds | Media run | Seconds | Minimum spare seconds |
| --- | --- | --- | --- | --- | --- |
| 238e5d8 | 52013187345 | 190, 224, 196, 69 | 52013187403 | 4 | 296 |
| 85619df | 52001784607 | 271, 194, 54, 227 | 52001784651 | 5 | 295 |
| f8b396a | 52001245908 | 54, 178, 263, 206 | 52001245962 | 5 | 295 |

I checked both workflows at each revision with `git show`. The CI timeout was 1,200 seconds. The media timeout was 300 seconds. Both sets cleared the 180-second margin.
