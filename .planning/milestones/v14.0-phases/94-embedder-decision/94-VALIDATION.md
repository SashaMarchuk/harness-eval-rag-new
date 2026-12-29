---
phase: 94
slug: embedder-decision
status: draft
nyquist_compliant: false
wave_0_complete: false
---

# Phase 94 validation

Run each task's offline checks before the next task. Run the full suite at closure. Record manual replay evidence separately.

| Plan | RNK-003 check | Tests |
|---|---|---|
| 94-01 | D5 source and encoder reuse | bench/test_embedder_decision.py |
| 94-02 | D4 replay, trial comparison and Recorded decision | bench/test_embedder_decision.py, tests/test_embedding_audit.py |
| 94-03 | New stores, download, doctor and STO-002 | tests/test_store_embedders.py, tests/test_cli_doctor.py |
| 94-04 | Old store scenarios, mixed search and access | tests/test_store_embedders.py |
| 94-05 | README, configuration, review exceptions and full checks | tests/test_embedding_audit.py, tests/test_embeddings_model.py |
