---
phase: 78-ticket-172-close-milestone-v11-0-and-archive-first-answer-in
verified: 2026-12-28T00:07:41Z
status: passed
score: 3/3 must-haves verified
covered_files: [".planning/ROADMAP.md",".planning/STATE.md",".planning/milestones/v11.0-MILESTONE-AUDIT.md",".planning/milestones/v11.0-REQUIREMENTS.md",".planning/milestones/v11.0-ROADMAP.md",".planning/milestones/v11.0-phases/78-ticket-172-close-milestone-v11-0-and-archive-first-answer-in/78-01-PLAN.md",".planning/milestones/v11.0-phases/78-ticket-172-close-milestone-v11-0-and-archive-first-answer-in/78-01-SUMMARY.md",".planning/state.json","README.md","openspec/changes/archive/2026-12-28-first-answer-in-minutes/specs/mcp/spec.md","openspec/changes/archive/2026-12-28-first-answer-in-minutes/specs/onboarding/spec.md","openspec/changes/archive/2026-12-28-first-answer-in-minutes/specs/providers/spec.md","openspec/changes/archive/2026-12-28-first-answer-in-minutes/specs/sources/spec.md","openspec/specs/mcp/spec.md","openspec/specs/onboarding/spec.md","openspec/specs/providers/spec.md","openspec/specs/sources/spec.md"]
covered_digest: "v4:sha256:9f6da988f0698a9b2b559acd4529d83d63dee408405fceae5f211470a5c15e74"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 3/3
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 78 milestone verification

The [archived roadmap](../../v11.0-ROADMAP.md) records the closeout goal. The [audit](../../v11.0-MILESTONE-AUDIT.md) and [index](../../v11.0-REQUIREMENTS.md) connect the seven groups to all nine IDs and 19 scenarios.

## Observable truths

| Check | Status | Evidence |
| --- | --- | --- |
| Merged results | Verified | First-parent history through f8cbfc3 matches all eight audit rows. The ten linked final reports passed. |
| Archive and completion | Verified | Git tree comparison found 107 identical paths, modes and blobs for phases 70–77. Phase 69.1 remains separate. The 15 plan stems match their summaries. The roadmap and both state files show nine completed phases. |
| Separate maintenance | Verified | The GSD closeout commit 657f624 precedes OpenSpec commit 9f0deb7. All seven archived files match the merged tree. The active directory is gone. All nine approved blocks match the live specs. Only the Doctor link changed outside planning and OpenSpec. |

## Requirements coverage

| Phase | Ticket | Merge | IDs | Evidence |
| --- | --- | --- | --- | --- |
| 70 | 165 | f3cc997 | ONB-001 | Offline demo and packaged samples |
| 71 | 236 | f8cbfc3 | ONB-002 | Unknown key, closed port and offline store checks |
| 72 | 227 | ac842a0 | ONB-003 | Report 72-11 covers both modes and 636 collision cases after earlier fixes |
| 73 | 168 | 5ff3273 | ONB-004 | Short help and hidden commands |
| 74 | 169 | 516e2c0 | MCP-012 | Five clients initialized and listed tools |
| 75 | 222 | 17f0fd8 | SRC-002, SRC-010, SRC-012 | Sync, Markdown reader and Doctor checks, including follow-up 75-02 |
| 76 | 224 | 7bd6bf6 | CFG-010 | Final report covers twelve replays and resolves the earlier scope gap |
| 77 | 214 | 7b486d0 | Maintenance | Fault injection and 50 consecutive passes |

## Artifact and link checks

The GSD file check passed the audit. It requires a regular file, so I checked the phase directory with `git ls-tree -r`. The literal link matcher missed the relative roadmap path. Resolving it from the source directory reached the archived roadmap. All milestone links in the live roadmap, state, audit and index resolved. No unresolved debt markers, deferred items or human checks surfaced. This documentation change has no rendered data or separate probes.

## Post-archive checks

- `uv run --offline pytest -rx -q` passed 3745 tests. Five model tests were deselected. The cross-language ranking test had the expected failure under ticket 194.
- `openspec validate --all --strict` passed 26 items.
- `uv run --offline ruff check .` passed.
- `uv run --offline pytest tests/test_no_local_paths.py tests/test_cli_errors.py -q` passed 823 cases.
- `uv run --offline mnv demo` exited 0 with three expected hits and next commands using cached weights.
- `git diff --check 5573a7b HEAD` passed.

## Original baseline record

The original report is preserved in commit 657f624.

---
phase: 78-ticket-172-close-milestone-v11-0-and-archive-first-answer-in
verified: 2026-12-27T23:43:24Z
status: passed
score: 3/3 pre-archive checks
---

# Phase 78 pre-archive verification

The [audit](../../v11.0-MILESTONE-AUDIT.md) maps all seven groups and the macOS maintenance phase to their merge records. The integration tree at f8cbfc3 and the planned tree at 9cde811 agree on all 107 original files. The 14 plan and summary pairs match by stem. All nine IDs and 19 scenarios match the approved change.

## Offline checks

I set HF_HUB_OFFLINE and TRANSFORMERS_OFFLINE to 1. The tests used the default offline selection.

- `openspec validate --all --strict` passed all 26 items.
- `uv run --offline pytest -rx` returned 3745 passed, 5 deselected, 1 xfailed in 385.39s (0:06:25). The expected failure is the strict ranking case in `tests/test_cross_language.py`.
- `uv run --offline ruff check .` passed.
- `uv run --offline pytest tests/test_no_local_paths.py` passed both tests.
- `uv run --offline pytest tests/test_cli_errors.py` passed all 821 tests, including both modes.
- I compared complete stderr bytes in both diagnostic modes. All 18 Drive and trace controls passed. Mixed matches changed only the source field.
- I ran the installed `mnv demo` under the offline project environment with network access denied. Both fresh directories stayed empty. Both runs exited 0 with empty stderr. The empty cache printed the keyword-only notice. The cached run omitted it. I checked the five files for the pinned potion-base-8M revision bf8b056651a2c21b8d2565580b8569da283cab23 using the operator's cache guidance.
- Both runs printed Launch review (Maya, 01:15), Design review (Lin, 02:05) and Support sync (Omar, 00:32). The next commands were `mnv index data`, `mnv search "billing"` and `mnv serve`.
- I ran `mnv index data` on a synthetic transcript. `mnv doctor --offline` returned 1 with store and MCP failures. After `mnv ingest data --embedder hash`, Doctor returned 0 with both checks passing.

The maintenance handoff requires the archive comparisons and repeated gates after this baseline.
