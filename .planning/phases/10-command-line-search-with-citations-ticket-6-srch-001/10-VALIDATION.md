---
phase: "10"
slug: "command-line-search-with-citations-ticket-6-srch-001"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-06"
---

# Phase 10 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> Requirement text: openspec/changes/add-search-core/specs/search/spec.md (SRCH-001).

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest >=8 |
| **Config file** | pyproject.toml (`[tool.pytest.ini_options] testpaths = ["tests"]`) |
| **Quick run command** | `uv run pytest tests/test_search.py tests/test_cli_search.py -q` |
| **Full suite command** | `uv run pytest && uv run ruff check . && test ! -e index` |
| **Estimated runtime** | ~3 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_search.py tests/test_cli_search.py -q && uv run ruff check .`
- **After every plan wave:** Run `uv run pytest && uv run ruff check .`
- **Before `/gsd-verify-work`:** Full suite must be green, and `test ! -e index` at the repository root
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

Task IDs are filled in from the PLAN.md files; behaviours come from 10-RESEARCH.md "Validation Architecture".

| Behavior | Requirement | Test Type | Automated Command | File Exists | Status |
|----------|-------------|-----------|-------------------|-------------|--------|
| Scenario: after `mnv index data`, `mnv search "database connections outage"` cites `2026-11-17-incident-retro` first | SRCH-001 | integration | `uv run pytest tests/test_cli_search.py -k outage -q` | ❌ W0 | ⬜ pending |
| Each result: meeting id, speaker, `hh:mm:ss`, snippet; best first | SRCH-001 | integration | `uv run pytest tests/test_cli_search.py -k "citation or order" -q` | ❌ W0 | ⬜ pending |
| BM25 scores match hand computation; tie-break by chunk index; result cap | SRCH-001 | unit | `uv run pytest tests/test_search.py -q` | ❌ W0 | ⬜ pending |
| No match (unknown word, empty, punctuation-only): clear message, exit 0 | SRCH-001 | integration | `uv run pytest tests/test_cli_search.py -k no_match -q` | ❌ W0 | ⬜ pending |
| Missing / invalid / wrong-version index: `mnv: error:` on stderr, exit 1 | SRCH-001 (discretion) | integration | `uv run pytest tests/test_cli_search.py -k "missing_index or invalid or version" -q` | ❌ W0 | ⬜ pending |
| `mnv index` regression | IDX-001 | regression | `uv run pytest tests/test_cli_index.py tests/test_console_script.py -q` | ✅ | ⬜ pending |
| Console script end to end | SRCH-001 | e2e subprocess | `uv run pytest tests/test_console_script.py -k search -q` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_search.py` — unit tests for scoring, ranking, formatting, index loading
- [ ] `tests/test_cli_search.py` — `main(["search", ...])` on copied sample data under `tmp_path` with `monkeypatch.chdir`
- [ ] `tests/test_console_script.py` — one added search test (add, do not weaken)

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
