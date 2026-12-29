# Phase 93 research

Read proposal and design before the delta specs. Scope is group 1 in tasks.md.

- src/mnv/find.py projects evidence before hits_for_store. Capture indexed text before projection. The find wrapper currently passes config=None. The CLI, retrieval evaluation and MCP already pass config to search.
- tests/test_cross_language.py uses the embeddings adapter and a deterministic query vector. The displacement control needs its own explicit ranking. Preserve the original test assertion.
- bench/qmsum.py converts each meeting separately. Keep those boundaries. The synthetic gold uses meeting IDs in relevant spans. Keep linked meeting IDs in one fold.
- bench/compare.py already provides paired resampling. Use the same question IDs and the archived design D4. Keep model checks offline.
- tests/test_benchmark.py reads docs/audit/baseline.json. README.md contains the configuration table. Keep the threshold code and CI workflow intact.
