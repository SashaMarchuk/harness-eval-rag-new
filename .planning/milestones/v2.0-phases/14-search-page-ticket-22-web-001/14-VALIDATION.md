---
phase: "14"
slug: "search-page-ticket-22-web-001"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-06"
---

# Phase 14 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Source: 14-RESEARCH.md "Validation Architecture".

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest with `fastapi.testclient.TestClient` (httpx2) |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`, `[tool.ruff]`) |
| **Quick run command** | `uv run pytest tests/test_web.py tests/test_api.py -q` |
| **Full suite command** | `uv run pytest && uv run ruff check .` |
| **Estimated runtime** | ~3 seconds |

---

## Sampling Rate

- **After every task commit:** Run the quick run command and `uv run ruff check .`
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite green; `git diff --stat -- pyproject.toml uv.lock` empty
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

Filled by the planner's task IDs; rows by behaviour (WEB-001 = `openspec/changes/add-web-ui/specs/web/spec.md`). See 14-RESEARCH.md "Phase Requirements to Test Map" for the full list (plain page, blank query, scenario, fields, five results, no match, missing and damaged index, escaping, echo, no links, API and CLI regression, no new dependency).

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_web.py` — tests for WEB-001 and D-09..D-15

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Search works end to end in a real browser; screenshot for the PR | WEB-001, PRC-001 | Needs a running server and a browser; `uvicorn` is not installed (no new dependency in this phase) | Done in the UI check step: serve `create_app()` over a built index, open `/`, search `status page`, take a screenshot |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
