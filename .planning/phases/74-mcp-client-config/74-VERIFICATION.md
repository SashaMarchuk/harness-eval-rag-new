---
phase: 74-mcp-client-config
verified: 2026-12-27T05:12:57Z
status: passed
score: 4/4 must-haves verified
covered_files: [
    ".planning/phases/74-mcp-client-config/74-01-PLAN.md",
    ".planning/phases/74-mcp-client-config/74-01-SUMMARY.md",
    "README.md",
    "src/mnv/cli.py",
    "src/mnv/mcp_config.py",
    "tests/test_mcp_config.py"
  ]
covered_digest: "v4:sha256:ed6c465cfece72e04df1f8e0cded993de90797196e2bea1acb0a4c042dbcd54f"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 4/4
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 74 verification

Ticket 169 (MCP client configuration), plan 74-01. I checked the proposal, design and task group 5 against the linked OpenSpec files. I repeated the checks after the short help merge. The test calls the session directly and observes each outbound method.

## Evidence

| Check | Verdict | Observation |
| --- | --- | --- |
| MCP-012, format and paths | Verified | `tests/test_mcp_config.py:21-53` parsed JSON for claude-desktop, claude-code, cursor and vscode, and TOML for codex. All ten outputs matched the installed launcher and temporary file paths exactly. Both paths were absolute. Each client used `mnv.yaml` once and a relative filename with spaces and Unicode once. Lines 79–87 checked environment and root option precedence. |
| MCP-012, MCP-001 and MCP-007 through MCP-009 | Verified | Lines 53–76 launched each parsed entry from another directory. All ten sessions returned tool capabilities and sent `initialize`, `notifications/initialized`, `tools/list` in that order. The returned names were exactly `describe`, `search`, `get`. Each `describe` returned one meeting in the seeded collection. |
| MCP-012, ONB-003 | Verified | Lines 101–130 checked exit 1, empty stdout and exactly one stderr line for an unknown name. The line was `mnv: error: unknown client. Choose claude-desktop, claude-code, cursor, codex, vscode`. Both debug positions added a traceback and hid the synthetic marker. Lines 90–98 checked the missing default file. |
| MCP-012, documentation | Verified | README lines 327–335 show the invocation, selection rules and five links. I opened each reference. [Claude Desktop](https://modelcontextprotocol.io/docs/2026-07-28/develop/build-server), [Claude Code](https://code.claude.com/docs/en/mcp) and [Cursor](https://cursor.com/guides/coding-agent-mcp) use `mcpServers`. [Codex](https://developers.openai.com/codex/mcp) uses TOML `mcp_servers`. [VS Code](https://code.visualstudio.com/docs/agents/reference/mcp-configuration) documents `servers` and `type: stdio` for the workspace file. |

## Artifacts and wiring

GSD `verify.artifacts` passed 3/3. The literal path scan in `verify.key-links` missed both indirect links. Manual tracing and subprocess tests verified both.

- `src/mnv/cli.py:319–323,434–438` imports, registers and calls the renderer. `src/mnv/mcp_config.py:21–43` derives paths from the interpreter and selected file. The CLI prints the serialized result. Lines 166–177 handle diagnostics.
- `tests/test_mcp_config.py:12–18,40–70` runs the installed entry point mapped by `pyproject.toml:28` to `mnv.cli:main`. The decoded arguments reach the stdio server through `src/mnv/cli.py:475–476,540–543`.
- The ticket diff from the plan through the second execution touched only the CLI and renderer under `src/`. The subsequent help merge added `src/mnv/help_cli.py` and kept the original subcommand registration. The README adds the client table. No phase context decisions, shell probes, deferred checks or unresolved debt markers appeared.

## Test quality and checks

The 18 active cases for MCP-012 and ONB-003 use independent expected values and real subprocesses with the hash embedder. No disabled or circular cases appeared. The tests compare decoded values against independent literals and fixture paths. The test records messages and forwards them unchanged.

- `uv run --offline pytest -q tests/test_mcp_config.py` passed 18 cases in 15.39 seconds.
- `uv run --offline pytest -q 'tests/test_mcp_config.py::test_snippet[False-codex]'` and `uv run --offline pytest -q 'tests/test_mcp_config.py::test_bad_input[args1-unknown client.]'` each passed.
- `uv run --offline ruff check .` passed.
- `openspec validate --all --strict` passed all 25 checks.
- `uv run --offline pytest -q` exited 0 in 343.16 seconds with 2707 passed, 5 deselected and 1 expected failure.
- `git diff --check a8c3eec HEAD` passed against the classification baseline.

## Advisory

None. No human checks remain.
