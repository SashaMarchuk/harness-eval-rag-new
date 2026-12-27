# Phase 75 — Markdown transcripts

The branch diff covers the command line. No browser screen or page module changed. I used the terminal and the command tests for this review. There is no phase UI specification. The scores cover the changed terminal output only.

| Area | Score | Observation |
| --- | --- | --- |
| Copywriting | 4/4 | The notice names the folder source and the exact setting to edit. |
| Visuals | 4/4 | The help list identifies doctor and demo by command name. |
| Color | 4/4 | The plain text label conveys severity without color. |
| Typography | 4/4 | The notice uses the terminal font and keeps the setting name readable. |
| Spacing | 4/4 | The notice occupies one line. Sync uses the existing tab-separated columns. |
| Experience design | 4/4 | The doctor test reports one notice for two unread files. The mixed folder tests show the change after opt-in. |

## Evidence

- `uv run --no-sync mnv --help` displayed `doctor     check your setup` and `demo       search bundled sample meetings`.
- `uv run --no-sync pytest -q tests/test_doctor.py tests/test_demo.py tests/test_cli_sync.py` passed 62 tests. The doctor test checked `info: team: add .md to suffixes to read Markdown files` and empty standard error.
- The sync tests checked `skipped` and `new` for notes.md. The demo tests checked the launch date in the keyword and hybrid results.
- Reviewed against SRC-002 (accepted files), SRC-010 (Markdown transcripts) and SRC-012 (Markdown opt-in).
