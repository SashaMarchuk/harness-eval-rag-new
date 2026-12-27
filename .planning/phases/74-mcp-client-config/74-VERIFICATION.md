---
phase: 74-mcp-client-config
verified: 2026-12-27T03:23:20Z
status: gaps_found
score: 3/4 must-haves verified
covered_files: [
    ".planning/phases/74-mcp-client-config/74-01-PLAN.md",
    ".planning/phases/74-mcp-client-config/74-01-SUMMARY.md",
    "README.md",
    "src/mnv/cli.py",
    "src/mnv/mcp_config.py",
    "tests/test_mcp_config.py"
  ]
covered_digest: "v4:sha256:957c4dba03fdf7eb8299251089f84ed04a8a97a5d04011146a60c3db5f038312"
behavior_unverified: 0
overrides_applied: 0
gaps:
  - truth: "MCP-012, scenario 1, initialize"
    status: failed
    reason: "The test negotiated server/discover. Its SDK session had initialize_result=None."
    artifacts:
      - path: tests/test_mcp_config.py
        issue: "Line 56 uses the SDK auto mode."
    missing:
      - "Use mode='legacy' for the snippet test and assert session.session.initialize_result is present."
---

# Phase 74 verification

Initial verification of ticket 169 (client configuration). The server passed an independent `initialize` probe for all ten cases. The committed test used a different handshake.

## Evidence

| Check | Verdict | Observed |
| --- | --- | --- |
| MCP-012, formats and paths | Verified | `tests/test_mcp_config.py:21-53` parses ten outputs. The four JSON clients and one TOML client matched the expected launcher and config paths for both settings. Lines 67–75 check environment and root option precedence. |
| MCP-012, MCP-001 (local server), MCP-007 through MCP-009 (tools) | Failed | Lines 56–62 list the three tools and read the seeded collection. The SDK selected `server/discover` in the actual Codex default test. |
| MCP-012, ONB-003 (error handling) | Verified | Lines 89–118 checked exit 1, empty stdout and exact stderr including all five choices. Both debug placements printed a traceback. The synthetic marker stayed hidden. |
| MCP-012, documentation | Verified | README lines 325–333 gave the command, file selection and five official links. The linked examples matched the renderer. |

## Artifacts and wiring

GSD `verify.artifacts` passed 3/3. The literal `verify.key-links` scan missed both indirect links. Manual tracing confirmed both.

- `src/mnv/cli.py:318-322,428-432` imports the module, registers the subcommand and prints the renderer output. `src/mnv/mcp_config.py:21-43` uses the interpreter directory and the selected file, then serializes the argument list. Lines 164–177 in the CLI handle errors.
- `tests/test_mcp_config.py:12-18,40-62` invokes the installed command and passes parsed parameters to the SDK. `pyproject.toml:28` links the executable to `mnv.cli:main`. The server path reaches `src/mnv/cli.py:537` over stdio.
- The README links showed `mcpServers` for [Claude Desktop](https://modelcontextprotocol.io/docs/2026-07-28/develop/build-server), [Claude Code](https://code.claude.com/docs/en/mcp) and [Cursor](https://cursor.com/guides/coding-agent-mcp). [Codex](https://developers.openai.com/codex/mcp) uses `mcp_servers` in TOML. The [VS Code workspace format](https://code.visualstudio.com/docs/agents/reference/mcp-configuration) uses `servers` with `type: stdio`.
- The diff from the classification baseline touched only the CLI and renderer under `src/`. No phase context decisions or shell probes were present.

## Behavioral checks

- `uv run --offline pytest -q tests/test_mcp_config.py::test_bad_input tests/test_mcp_config.py::test_debug` passed all six cases.
- With `uv run --offline python -c`, I wrapped `mcp.Client.__aenter__` in memory to print whether each result was present after entry. Pytest ran `tests/test_mcp_config.py::test_snippet[False-codex]` and passed. The observed flags were `initialize_result=False` and `discover_result=True`. SDK 2.3.0 uses `mode="auto"` by default in `mcp/client/client.py:335,462-465`. Its `_probe.py:54-112` can adopt discovery without calling `initialize`.
- A separate `uv run --offline python -c` probe generated all five snippets with and without `--config mnv.yaml` in a temporary directory. It parsed each entry, checked both paths, launched the decoded command and checked the tool set. With `mcp.Client(params)`, zero of ten sessions had an initialization result. With `mcp.Client(params, mode="legacy")`, ten of ten did. Both runs listed `describe`, `get` and `search`.
- The tests use independent expected values and real subprocesses. No disabled cases or unresolved debt markers appeared. The handshake gap is reproducible without human review.

## Repository checks

- `uv run --offline ruff check .` passed.
- `openspec validate --all --strict` passed all 25 checks.
- `uv run --offline pytest -q` exited 0 with 2701 passed, 5 deselected and 1 expected failure in 424.14 seconds.
