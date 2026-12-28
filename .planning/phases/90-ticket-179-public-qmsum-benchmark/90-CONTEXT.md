# Phase 90: Public QMSum benchmark - Context

**Gathered:** 2026-12-28
**Status:** Ready for planning

<domain>
## Phase Boundary

Ticket 179 covers QLT-003 (public benchmark) in milestone 12 after phase 89. Ticket 178 covers the generator and scale work. The ticket sets the schedule. Keep ranking and translation outside this phase.
</domain>

<decisions>
## Implementation Decisions

The lead's answers in ticket comments 5 and 7 resolve both questions.

### Query selection

- Use all specific queries from train, val and test. Report each split and the overall result for each search scope.
- Reserve train and val for any future ranking tuning. This phase measures quality only.

### Search scope

- Use one shared store for `corpus`. Explain that many questions omit the meeting name, which lowers corpus recall.
- Use a temporary store per source meeting for `meeting`, or reuse an existing meeting filter. Keep this within the benchmark.

### Baselines

- Apply the QLT-003 weekly comparison independently to each overall hash score. Use full precision for the comparison.
- Record both scores from one manual run with cached default model weights alongside the hash baseline. Only hash scores govern CI.
- If the hosted weekly run exceeds 15 minutes, report the timing and propose a fixed meeting sample for review.
- Comment 2 delegates the upstream revision and checksum selection to implementation.
</decisions>

<canonical_refs>
## Canonical References

Read before planning or implementation.

- `openspec/changes/quality-and-security/proposal.md` — scope
- `openspec/changes/quality-and-security/design.md` — D4, public data handling
- `openspec/changes/quality-and-security/specs/scale/spec.md` — QLT-003, public benchmark
- `openspec/changes/quality-and-security/tasks.md` — task group 6
- `openspec/specs/eval/spec.md` — EVAL-003, retrieval metrics
- `openspec/specs/benchmark/spec.md` — BEN-001, synthetic benchmark
- `.planning/ROADMAP.md` — phase 90 placement
- `.planning/phases/90-ticket-179-public-qmsum-benchmark/90-DISCUSSION-LOG.md` — ticket decisions
</canonical_refs>

<code_context>
## Existing Code Insights

`src/mnv/retrieval_eval.py` resolves stores before calling `find` for each row. Reuse its row metrics and aggregation for the split and overall results. The text display rounds values, so use the numeric report for CI.
</code_context>

<deferred>
## Deferred Ideas

Milestone 12 closeout owns archival of both changes.
</deferred>
