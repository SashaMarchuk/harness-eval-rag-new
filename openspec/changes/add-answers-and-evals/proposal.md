# Add answers with citations and per-stage evals (milestone 9)

## Why
People also want direct answers, not only search hits, and every claim must point to the meeting, the speaker and the time it came from. A team must also measure and improve quality on its own data, stage by stage, instead of trusting defaults.

## What changes
- Answer mode: `mnv ask` and `POST /api/ask` retrieve with the caller's access, optionally rerank with the `classify` role, answer as cited claims, check each claim's support, and abstain when the meetings do not hold the answer (ANS-001 to ANS-005).
- Per-stage evals on a team's own gold files: retrieval, answer, summary and extraction, with comparison of two configurations and recorded replies for CI (EVAL-002 to EVAL-007).

## Impact
- New modules and tests. No new dependency.
- `POST /api/ask` is added to `mnv server` (milestone 8) with the same keys and audit (MCP-010 and ACC-003 modified).
- README: answer mode, the support check and its language limits, how a team writes gold files (with `mnv show` positions) and compares two configurations.

## Non-goals
- No web user interface for answers, and no chat history.
- No automatic gold-set generation; a team writes or reviews its own gold files.
- No evaluation library dependency.
