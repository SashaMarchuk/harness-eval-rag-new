# Tasks

Built through GSD; see `.planning/`. Needs `add-enrichment-and-access` (milestone 8) merged and archived first. One ticket per group below, in this order.

## 1. Answer mode
- [ ] ANS-001 to ANS-005, `mnv ask`, `POST /api/ask`; MCP-010 and ACC-003 (modified)

## 2. Retrieval evals and comparison
- [ ] EVAL-002, EVAL-003; EVAL-007 `--compare`, "Compare two embedders", "Missing stores" and the retrieval part of "CI gates"
- [ ] `tests/eval/retrieval-gold.jsonl`; measure `recall@5` and `mrr@10` first, then write the thresholds into EVAL-007 in the same pull request
- [ ] README: writing gold files with `mnv show`, comparing two configurations

## 3. Judged evals and replay
- [ ] EVAL-004, EVAL-005, EVAL-006; EVAL-007 `--replay`, `--record`, "A replay miss" and the replay part of "CI gates"
- [ ] Synthetic gold files for each stage under `tests/eval/`, and committed replay files for CI
- [ ] README: this milestone's keys in the configuration table (CFG-001)
