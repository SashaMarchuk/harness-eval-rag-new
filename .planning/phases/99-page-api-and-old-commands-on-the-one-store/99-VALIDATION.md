---
phase: 99
slug: page-api-and-old-commands-on-the-one-store
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-29
---

# Phase 99 validation

Use pytest with pyproject.toml, temporary directories and the hash embedder. Set HF_HUB_OFFLINE=1. Run the task command after each change and the full suite after each wave and before verification. Record elapsed time during execution.

| Task | Plan | Wave | Reference | Check | Status |
|---|---|---|---|---|---|
| 99-01-01 | 01 | 1 | IDX-001, ONB-002 | `nice -n 10 uv run pytest tests/test_cli_index.py tests/test_cli_doctor.py tests/test_doctor.py` | pending |
| 99-01-02 | 01 | 1 | SRCH-001, SRCH-002 | `nice -n 10 uv run pytest tests/test_cli_search.py tests/test_cli_find.py tests/test_cli_config.py` | pending |
| 99-02-01 | 02 | 2 | API-001, API-002 | `nice -n 10 uv run pytest tests/test_api.py tests/test_api_meeting.py tests/test_cli_serve.py` | pending |
| 99-02-02 | 02 | 2 | WEB-001, WEB-002, WEB-003 | `nice -n 10 uv run pytest tests/test_web.py tests/test_web_meeting.py tests/test_question_web.py tests/test_null_display.py` | pending |
| 99-03-01 | 03 | 3 | IDX-001, ONB-001 | `nice -n 10 uv run pytest tests/test_demo.py tests/test_index.py tests/test_search.py` | pending |
| 99-04-01 | 04 | 4 | Group 1 | `nice -n 10 uv run pytest` | pending |

Existing infrastructure covers wave 0. Run `nice -n 10 uv run ruff check .`, `nice -n 10 openspec validate --all --strict` and `nice -n 10 uv run pytest tests/test_no_local_paths.py` at the final gate.

## Manual verification

Review README.md against decision D-06. For PRC-001, the UI step captures the sample search page after checking the meeting link. Shipping checks the image in the pull request description.

- [ ] All task checks passed.
- [ ] Full suite and final gates passed.
- [ ] Manual evidence recorded.
