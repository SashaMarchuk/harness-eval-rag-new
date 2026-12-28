---
phase: 71-doctor
plan: "03"
subsystem: cli
tags: [doctor, diagnostics, offline]
requires: [71-02]
provides: [Doctor terminal encoding and CLI tab fixes]
affects: [cli]
key-files:
  modified: [src/mnv/cli.py, src/mnv/doctor.py, tests/test_cli_doctor.py]
requirements-completed: [ONB-002, SRC-012, CFG-003]
completed: 2026-12-27
status: complete
---

# Phase 71 plan 03

Ticket 236 used the lead revision d66f47d through integration commit 073c93d. Merge b6c6038 preserved the handoff dc6809f and its evidence. Drive diagnostics had yet to land. The branch remained the assigned worker branch.

## Execution

- ONB-002. The indexed sample and isolated empty cache produced five checks and two adjacent remedies. Exit 0 and empty stderr matched the revised scenario. The lead's specification matched byte for byte.
- ONB-002. Before the fix, ASCII stopped at the data folder failure with UnicodeEncodeError. After b4f8478, UTF-8 printed café and ASCII printed caf\xe9. Both printed the full remedy and remaining checks, with exit 1 and empty stderr. Latin-1 retained é and escaped the unsupported characters.
- The handoff replaced tabs with spaces. The restored CLI formatter matched main and the integration baseline for both commands. Both returned 2 with identical stdout and stderr bytes.
- SRC-012. The folder with notes.md produced one separate info line naming team and advising .md in suffixes. Exit 0.
- ONB-002 and CFG-003. The unknown key remedy named models.embed.typo. The closed port remedy contained the configured endpoint. Both returned 1 with empty stderr. The synthetic credential was absent from the streams and generated files. The provider tests covered request counts, offline skipping and failures.
- The existing collision and URL tests passed. The new regression checks masking after encoding. The short overlap with ordinary remedy text remains a remark. Any credential leak fails. Excess masking fails for configured credentials of eight or more characters.

## Gates

- Focused Doctor, console and configuration tests passed 155 cases, six more than the handoff.
- HF_HUB_OFFLINE=1 UV_OFFLINE=1 uv run pytest passed 2839 tests with one expected failure and five deselected model tests.
- uv run ruff check . passed.
- openspec validate --all --strict passed all 26 items.
- git diff --check 073c93d HEAD passed.

Revert b4f8478 to undo the terminal corrections while retaining the integration and handoff.
