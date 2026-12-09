---
status: complete
---

# Ticket 58 corrective integration

- `2562190` ports the #60 correction from `919225e..40c3a97` (code commits `bb328d3` and `3c90952`). The registered query uses the corrected binder check and a deadline-controlled embedding subprocess through t58's guarded reader and original JSON formatter. Stored embedder and dimension validation is shared with the existing query helper.
- `0e4a7f0` ports the lookup correction from `d4c9060` and its SDK regression using t58's retrieval fixture. The guarded connection and existing expansion logic serve unambiguous IDs.
- [Verification evidence](261210-0tc-VERIFICATION.md) covers the worker's checks on this branch. The earlier independent verdict is retained for its original commit.
