---
phase: 61-embedding-audit
plan: "01"
status: complete
completed: 2026-12-26
requirements-completed: [BEN-004]
---

> **Timing correction, 2026-12-27.** This record describes the earlier run. The [corrected audit](../../../docs/audit/embeddings.md) supersedes its cost figures and recommendation. After aligning dependency imports, the 32M base build took 14.05% longer than the reference. Keep potion-base-8M. All quality scores and size measurements matched.

# Embedding audit

Ticket 155 completed the embeddings portion of BEN-004 (area audits). The [audit](../../../docs/audit/embeddings.md) recommends potion-base-32M for a later milestone. Its build took 40.55% less time. Its recall@5 gain interval started at −0.0125. Query p95 rose 919.87%.

- c95d74a added offline adapters and fake encoder tests.
- aac0100 recorded four CPU runs and checked the gold IDs, exclusions, tags and baseline.
- 71ba82a documented the comparisons and decision.
- cd4ef70 recorded the exact quality replay and fresh costs.

The pinned cards confirmed MIT licensing. Candidate snapshots needed only the config, tensors and tokenizer. The initial retrieval attempt requested an absent optional modules file. Restricting the snapshot to those three files fixed the offline load. The multilingual snapshot completed before its measurement.

The replay matched all four scores by question, overall, by tag and by evidence language. Repeated comparison output matched the report. The decision used the original measurements.

## Checks

- `uv run pytest tests/test_embedding_audit.py -x` passed 7 tests.
- `uv run pytest bench/test_run.py bench/test_compare.py -x` passed 10 tests.
- `HF_HUB_OFFLINE=1 MNV_EMBEDDER=hash uv run pytest` passed 2680 tests with 5 model tests deselected by the repository default.
- `uv run ruff check .` passed.
- `openspec validate --all --strict` passed 23 checks.
- `git diff --exit-code ce9fa368 -- pyproject.toml uv.lock src/mnv` and `git diff --check ce9fa368` passed.

The execution used the assigned harness branch. To roll back, revert the execution commits in reverse order from the starting revision ce9fa368 (embedding audit plan).
