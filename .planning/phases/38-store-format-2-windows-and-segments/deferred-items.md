# Phase 38 deferred items

Out-of-scope findings logged during execution. They are not fixed here.

| Found in | Item | Evidence |
|----------|------|----------|
| 38-01 | `tests/test_command_provider.py::test_timed_out_invocation_preserves_other_active_slot` failed once in one full `uv run pytest -q` run (1716 passed). It passed 5 of 5 times alone, and the whole file passed 57 of 57. It imports no store, layer or MCP code, so it looks like a timing flake under full-suite load. A later full run did not reproduce it. | 38-01-SUMMARY.md "Issues Encountered" |
