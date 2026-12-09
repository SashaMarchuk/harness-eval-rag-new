# Tasks

Built through GSD; see `.planning/`. Needs `add-enrichment-and-access` (milestone 8) merged and archived first. One ticket per group below, in this order.

## 1. Answer mode
- [ ] ANS-001 to ANS-005, `mnv ask`, `POST /api/ask`

## 2. Retrieval evals, comparison and CI
- [ ] EVAL-002, EVAL-003, EVAL-007
- [ ] `tests/eval/retrieval-gold.jsonl`; measure `recall@5` and `mrr@10` first, then write the thresholds into EVAL-007 in the same pull request
- [ ] README: writing gold files with `mnv show`, comparing two configurations

## 3. Judged evals
- [ ] EVAL-004, EVAL-005, EVAL-006
- [ ] Synthetic gold files for each stage under `tests/eval/`, and committed replay files for CI
