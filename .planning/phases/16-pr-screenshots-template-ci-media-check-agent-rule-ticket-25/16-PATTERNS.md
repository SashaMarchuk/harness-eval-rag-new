# Phase 16: PR screenshots (PRC-001) - Pattern Map

**Mapped:** 2026-12-06
**Files analyzed:** 6 (5 new, 1 modified)
**Analogs found:** 5 / 6 (the PR template has no analog)

All analog paths below are git-tracked (checked with `git ls-files`). Requirement text is in the linked spec, not here: `openspec/changes/add-web-ui/specs/contributing/spec.md` (PRC-001). `ci.yml` must stay byte-for-byte unchanged.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `.github/workflows/pr-media.yml` | config (CI workflow) | event-driven | `.github/workflows/ci.yml` | exact (role), copy the pins |
| `.github/scripts/check_pr_media.py` | utility (pure check + thin CLI shell) | transform + request-response (event file, git) | `src/mnv/cli.py` (`main(argv) -> int` shape) | role-match |
| `.github/pull_request_template.md` | config (doc template) | none | none | no analog |
| `CLAUDE.md` (one bullet) | config (agent rule) | none | `CLAUDE.md` lines 10-14 | exact |
| `tests/test_pr_media_check.py` | test | transform + file-I/O (tmp git repo) | `tests/test_cli_index.py` (+ `tests/test_ci_workflow.py` for path constant) | role-match |
| `tests/test_pr_media_workflow.py` | test | file-I/O (text shape check) | `tests/test_ci_workflow.py` | exact |

## Pattern Assignments

### `.github/workflows/pr-media.yml` (config, event-driven)

**Analog:** `.github/workflows/ci.yml` (do not edit it; `tests/test_ci_workflow.py` pins its shape).

**Copy: header, permissions, runner, pinned checkout** (ci.yml lines 8-18):
```yaml
permissions:
  contents: read

jobs:
  check:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
```
Differences for the new file: `on: pull_request: types: [opened, edited, synchronize, reopened]` with no `paths`/`branches` keys; `fetch-depth: 0` added under `with:`; one job `media`; `timeout-minutes: 5`; no `setup-uv`; single step `run: python3 .github/scripts/check_pr_media.py`; `concurrency` group uses only `github.event.pull_request.number`. Full file is in 16-RESEARCH.md Pattern 4. Keep block style (no flow-style maps except the `types:` list) so the text tests can parse it. No `${{` inside any `run:` line. No `||`, no `continue-on-error`, no `if:` is needed.

---

### `.github/scripts/check_pr_media.py` (utility, transform + request-response)

**Analog:** `src/mnv/cli.py` for the entry-point convention (`main(...) -> int`, return exit code, caller does `sys.exit`).

**Imports/style** (cli.py lines 7-15): stdlib imports first, one module docstring, type hints with `list[str] | None`, `def main(argv: list[str] | None = None) -> int:`. Use the same style: module docstring citing PRC-001, stdlib only (`json`, `os`, `re`, `subprocess`, `sys`), `main(env=None) -> int`, and `if __name__ == "__main__": sys.exit(main())`.

**Core pattern:** take the skeleton in 16-RESEARCH.md Patterns 1-3 as the main source (no codebase code does globbing or git). Keep: `UI_PATH_GLOBS` tuple at top (single source), custom `_glob_to_regex` (not `fnmatch`), bounded regexes plus `MAX_BODY`, pure `check(paths, body) -> list[str]`, `changed_paths(base, head, cwd=None)` with SHA regex check, `--no-renames -z`, `--` separator, argv list. Exit codes: 0 pass, 1 fail, 2 not a pull_request event.

**Lint constraints** (pyproject.toml line 24-25: `[tool.ruff] line-length = 100`; locked ruff 0.17.6): use `re.MULTILINE`/`re.DOTALL`/`re.IGNORECASE` (not `re.M`/`re.S`/`re.I`), parenthesize implicit string concatenation inside lists. `ruff check .` covers `.github/scripts`.

---

### `.github/pull_request_template.md` (config, no data flow)

**Analog:** none in repo. Use the content in 16-RESEARCH.md "PR template". Placeholder text only inside HTML comments, no `![`, no media-extension URL, no `-->` inside a comment. Heading must be exactly `## Screenshots / video`.

---

### `CLAUDE.md` (agent rule)

**Analog:** the existing bullets (CLAUDE.md lines 10-14):
```markdown
## Rules
- Keep it small and deterministic: no API keys, no network calls, no embeddings.
- Every change comes with tests. Never skip or weaken a test.
- Do only what the ticket asks. Put extra ideas in a new ticket.
- PRs and code comments in English.
```
Add ONE bullet after line 14, same one-line `- ` style, citing `PRC-001` by ID (no path to `openspec/changes/`), mentioning `screenshot` and `video`. Suggested text: 16-RESEARCH.md "CLAUDE.md rule". Do not touch the `## Requirements (OpenSpec + GSD)` section.

---

### `tests/test_pr_media_workflow.py` (test, file-I/O text shape)

**Analog:** `tests/test_ci_workflow.py` (exact role and flow).

**Header/constants/helpers** (lines 1-28):
```python
"""Shape tests for the CI workflow (CI-001), kept in .github/workflows/ci.yml.
...
"""

import re
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "ci.yml"

def _text() -> str:
    return WORKFLOW.read_text(encoding="utf-8")

def _top_block(text: str, key: str) -> list[str]:
    """Return the lines under a top-level key, up to the next column-0 line."""
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line == f"{key}:"), None)
    assert start is not None, f"no top-level {key}: block"
    block = []
    for line in lines[start + 1 :]:
        if line and not line[0].isspace():
            break
        block.append(line)
    return block
```
Copy `_top_block` (and `_sub_block`, lines 31-40, if needed) into the new file; do not import from `test_ci_workflow` (tests/ has no `__init__.py`). Point `WORKFLOW` at `pr-media.yml`; add constants for the template and `CLAUDE.md`.

**Trigger keys check** (lines 44-46, adapt to `["pull_request"]`):
```python
on_block = _top_block(_text(), "on")
keys = [m.group(1) for line in on_block if (m := re.match(r"^  ([A-Za-z_]+):", line))]
assert keys == ["push", "pull_request"], f"on: must have exactly push and pull_request: {keys}"
```

**Token read-only** (lines 105-121): copy nearly verbatim (exactly one `permissions:` at column 0, entries == `["contents: read"]`, no `: write`, checkout step contains `persist-credentials: false`; add `fetch-depth: 0`).

**Pinned actions** (lines 124-134): adapt to exactly one `uses:` = `actions/checkout`, ref `[0-9a-f]{40}`.

**No swallowed failures** (lines 68-79): reuse the `continue-on-error` regex and the `||` loop over `run:` lines; add a loop asserting `"${{" not in line` for every `run:` line, and that no UI glob text (e.g. `*.html`) appears in the workflow.

New shape tests to add (no analog): template exists and has `## Screenshots / video`; load the script (see below) and assert `check(["src/mnv/templates/x.html"], template_text) != []` and `check(["src/mnv/cli.py"], template_text) == []`; a `CLAUDE.md` line contains `PRC-001`, `screenshot` and `video`.

---

### `tests/test_pr_media_check.py` (test, transform + tmp git repo)

**Analog:** `tests/test_cli_index.py` for docstring + tmp-dir/monkeypatch style.

**Docstring and import style** (test_cli_index.py lines 1-20):
```python
"""Tests for IDX-001: the mnv index command on the sample data.

The requirement text lives in openspec/specs/index/spec.md.
"""

import hashlib
import json
...
import pytest
```
Use a docstring "Tests for PRC-001 ..." pointing at the spec (no requirement text). Fixtures use `tmp_path`, `monkeypatch`, `capsys` (test_cli_index.py line 30).

**Path constant pattern** (test_ci_workflow.py line 10): `Path(__file__).resolve().parent.parent / ".github" / ...`.

**Loading the script:** `.github/scripts` is not a package and `pyproject.toml` must not change, so use `importlib.util.spec_from_file_location` as in 16-RESEARCH.md "Tests: pure logic" (that file was run clean against the skeleton: ruff clean, 17 passed). Extend with a parametrized media-forms test (`-k media_forms`), and tests named so the research `-k` filters match: `no_ui`, `ui_without_media`, `empty`/`comment`/`code`/`prose`, `globs`, `rename`/`delete`, `main`, `stress`.

---

## Shared Patterns

### Read-only token and pinned action
**Source:** `.github/workflows/ci.yml` lines 8-9 and 16-18. **Apply to:** `pr-media.yml`. Same SHA `3d3c42e5aac5ba805825da76410c181273ba90b1`, `contents: read`, `persist-credentials: false`.

### Text-based workflow tests, no YAML parser
**Source:** `tests/test_ci_workflow.py` lines 14-40. **Apply to:** `tests/test_pr_media_workflow.py`. Phase 1 decision: no PyYAML; `pyproject.toml` and `uv.lock` unchanged.

### `main(...) -> int` with exit codes
**Source:** `src/mnv/cli.py` line 15 (`def main(argv: list[str] | None = None) -> int:`, returns 0/1). **Apply to:** `check_pr_media.py`.

### Lint
**Source:** `pyproject.toml` `[tool.ruff] line-length = 100`. **Apply to:** all new `.py` files; run `uv run ruff check .`.

### Regression guard
Run `uv run pytest tests/test_ci_workflow.py` after every task; `git diff main -- .github/workflows/ci.yml` must be empty.

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `.github/pull_request_template.md` | doc template | none | No PR template or other `.github` markdown exists; use the RESEARCH.md content |
| glob-to-regex, media regexes, `git diff` wrapper inside `check_pr_media.py` | utility | transform | No globbing, regex-heavy or subprocess code exists in `src/mnv`; use RESEARCH.md Patterns 1-3 |

## Metadata

**Analog search scope:** `.github/`, `src/mnv/`, `tests/`, `pyproject.toml`, `CLAUDE.md`
**Files scanned:** 22 tracked files under `.github`, `src`, `tests`
**Pattern extraction date:** 2026-12-06
