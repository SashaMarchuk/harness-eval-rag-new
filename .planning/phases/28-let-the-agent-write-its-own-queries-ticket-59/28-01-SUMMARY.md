---
phase: 28-let-the-agent-write-its-own-queries-ticket-59
plan: "01"
requirements-completed: [MCP-002, MCP-003]
---

# Phase 28 execution

Implementation commit f41b99d retains the plan at de60468 and query helpers at 986c363. The server integration uses #58 through 855f40c, including its existing search and fetch registrations. The bounded executor and regression tests use #60 through 919225e. Both revisions descend from the prerequisite snapshots in the ticket. The executor uses the shared store embedder helper on its guarded connection. The server returns its measured JSON and uses the same timeout setting as the schema.

The six public scenarios connect with the SDK client to the sample hash store. All three published examples return rows. The client observes 28 utterances, the expected incident-retro utterance, Priya's ordered counts of 3 and 4, and the literal vector marker. Additional projections cover ordinary arrays, empty results and truncation.

| Command | Result |
|---|---|
| `uv sync` | Installed locked dependencies |
| `uv run pytest -q tests/test_mcp_query.py::test_one_example_ranks_by_meaning tests/test_mcp_query.py::test_rank_utterances_by_meaning tests/test_cli_semantic.py` | 20 passed |
| `uv run pytest -q tests/test_mcp_query.py` | 14 passed |
| `uv run pytest -q tests/test_mcp_query.py tests/test_mcp_query_safety.py tests/test_mcp_query_safety_core.py tests/test_cli_semantic.py` | 104 passed |
| `uv run pytest` | 680 passed, 2 opt-in model tests deselected |
| `uv run ruff check .` | All checks passed |
