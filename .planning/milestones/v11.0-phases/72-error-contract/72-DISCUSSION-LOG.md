# Phase 72: Error contract - Discussion Log

Audit only. Use the context file for planning.

2026-12-27 · Automatic discussion for ticket 167

| Classification question | Selection | Evidence |
| --- | --- | --- |
| Per invocation or per failure? | Per failure, with warnings separate | Final operator clarification, ONB-003, SRC-003, ENR-002 and COL-006. The CLI loops over errors and prints build warnings separately. |
| Where does the debug traceback originate? | Original exception when available, otherwise the labeled command handling point | Final operator clarification, ONB-003 and CFG-003. The CLI catches exceptions and also receives plain strings. |

The ticket resolves both choices. No interactive questions or additional defaults.
