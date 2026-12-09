---
status: passed
---

# Corrective verification on t58

Worker validation at code commit `0e4a7f0`, descended from `df36f0a`.

| Check | Result |
|---|---|
| Offline locked sync and lock check | Passed, 55 packages resolved and 51 installed packages checked |
| Ruff | All checks passed |
| Registered SDK regressions and original server integration | 37 passed in 20.32s across test_mcp_query_safety.py, test_mcp_retrieval.py and test_mcp_server.py |
| Default pytest | 615 passed, 2 opt-in model cases deselected, 617 collected in total, 37.72s |
| Harness scheduling | w58-integrate-fixes acquired and released the full-test-suite heavy slot using the run's HO_USER_DIR |
| Whitespace and scope | Branch diff passes. The 24 original server integration cases are intact. Existing test files differ only by additions to test_mcp_retrieval.py. Dependency files, OpenSpec and store readers match df36f0a. |

Three queries returned DuckDB's exact binder diagnostic through the SDK. Genuine nonconstant embed arguments remained rejected. The delayed hash worker timed out in the five-to-ten-second window, the follow-up SELECT returned within one second, and its worker PID had exited. Tests also exercised stdin launch, stored backend selection, dimension validation, exact JSON text, per-query memoization and limits. The original server suite exercised four-tool discovery, stdio, live ingest and overlapping reads. Fetch rejected the colliding meeting/utterance ID with each expansion option.
