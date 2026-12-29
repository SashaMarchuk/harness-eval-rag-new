---
phase: 94-embedder-decision
plan: "05"
requirements-completed: [RNK-003]
---

# Phase 94 plan 05

Verified the audit and README against the recorded decisions. The checklist in OpenSpec belongs to ticket 202 (milestone closeout).

The old model remains intentional in the following tests.

- tests/test_embeddings.py checks the pinned revision, the offline loader, dimensions and model errors.
- tests/test_embeddings_model.py and tests/test_layers_model.py check the real English encoder and its existing layer outputs.
- tests/test_eval.py checks the English retrieval floors and the console contract.
- tests/test_cli_ingest.py, tests/test_cli_errors.py and tests/test_cli_doctor.py check the old pin, explicit selector precedence, diagnostics and the English cache status.
- tests/test_demo.py checks the demo's cache-only policy and the existing model selector.
- tests/test_embedding_audit.py, tests/test_benchmark.py and tests/test_language_modes.py preserve historical baselines and compare the pinned reference.
- tests/test_cli_semantic.py and tests/test_store_embedders.py cover existing store identities and their recorded backend.
- tests/test_translation_ingest.py checks replay with an explicit local model and no downloads.
