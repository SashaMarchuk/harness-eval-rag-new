---
status: complete
---
# Ticket 96 · OpenSpec length warnings

Compared the current specifications in editorial commit `f6cdcc2` with their originals in classification commit `88eedae`.

| Requirement | Body characters before → after | Original clauses in source order |
|---|---:|---|
| EMB-001 Embedders | 889 → 446 | Sentences 1–2 and 4 remain in the body. Sentence 3 maps to “Embedder dimensions and names”, sentence 5 to “Ingest embedder selection”, and sentence 6 to “Query embedder selection”. |
| STO-001 Layer store and mnv ingest | 589 → 482 | Sentences 1–4 remain in the body. Sentence 5 maps to “Unsupported store format”. |
| STO-002 Re-ingest is idempotent | 792 → 337 | Sentences 1–3 remain in the body. Sentence 4 maps to “Embedder mismatch on ingest or build”. The two clauses of sentence 5 map to “Query embedder selection” and “Query on an incompatible openai store”. |

All 18 original scenarios retain their exact text. The seven new scenarios cover the moved clauses. Only the two current specifications and GSD records changed.

Strict OpenSpec validation passed all 18 items. The two informational notices concern other active changes. The offline test suite passed 2,227 tests with five deselected. Ruff passed.
