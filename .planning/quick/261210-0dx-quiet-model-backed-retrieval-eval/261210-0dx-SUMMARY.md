---
status: complete
---

Code commit `348aab6` shares vector ranking between semantic search and eval. Each eval opens one read-only connection, initializes the store-selected backend once, and encodes each question once. Model-backed eval uses the pinned model2vec package's silent snapshot renderer. The installed CLI and store-error handling retain the existing diagnostics.

The [worker verification](261210-0dx-VERIFICATION.md) records both suites and the stream checks. The corrected candidate awaits independent harness validation.
