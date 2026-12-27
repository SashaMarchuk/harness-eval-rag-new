---
phase: 73-short-help
plan: "01"
status: complete
---

# Short help

Phase 73 short help, plan 01. Implementation b098bbb. Covered ONB-004 (short help) and the help error cases of ONB-003 (error contract). Updated the README. Demo and doctor use display text until their handlers land. Full help reads the live registry, including an injected command in the test.

- uv run --offline pytest -q tests/test_cli_help.py -k short_help: failed before implementation, then 1 passed.
- uv run --offline pytest -q tests/test_cli_help.py: four failures before full help registration, then 6 passed. Checked synthetic index and search, missing configuration and single-line diagnostics.
- uv run --offline mnv --help: eight rows in order and one guidance line.
- uv run --offline mnv help --all: 23 registered commands.
- Installed mnv COMMAND --help returned 0 for users, teams, grants, keys, config, index, search, semantic, eval, sync, add, build, enrich, route, review, server and help.
- UV_OFFLINE=1 uv run pytest: 2689 passed, 5 deselected, 1 expected cross-language failure.
- uv run --offline ruff check .: passed after correcting import order.
- openspec validate --all --strict: 25 passed.
- git diff --check: passed.
