# Phase 16: PR screenshots: template, CI media check, agent rule (ticket 25, PRC-001) - Research

**Researched:** 2026-12-06
**Domain:** GitHub Actions PR check (stdlib Python), PR template, agent rule in CLAUDE.md
**Confidence:** HIGH for repo facts, workflow design and regexes (prototyped and run this session); MEDIUM for GitHub URL formats

<user_constraints>
## User Constraints (from CONTEXT.md)

No CONTEXT.md exists for this phase. The decisions below are the owner decisions the orchestrator passed in the research prompt (ticket 25, repo owner SashaMarchuk); they are copied from that prompt, not from a CONTEXT.md. "Claude's Discretion" and "Deferred Ideas" are derived from the prompt and CLAUDE.md, because no CONTEXT.md exists. Treat the decisions as locked.

### Locked Decisions
1. Scope: this repo only (GitHub). Every PR here, including the ones harness agents open.
2. Enforcement, three pieces, kept small: (a) a PR template with a "Screenshots / video" section; (b) a CI check that fails when a UI PR has no image or video in its description; (c) one rule in CLAUDE.md telling agents to put a screenshot (or a short video for an interaction) in the description of any PR that changes a page. An image committed on the PR branch and linked from the description counts.
3. UI detection by changed file paths: the HTML pages, templates and static files of the web UI (e.g. `src/mnv/templates/**`, `src/mnv/static/**`, `**/*.html`, `**/*.css`, `**/*.js`) and the module that serves the pages. API-only or CLI-only PRs are not UI PRs. Keep the path list in ONE place so it is easy to change.
4. Follow PRC-001 wording.
5. `.github` changes are on the always-human list; the owner reviews them on the PR.

### Claude's Discretion
Name of the web-serving module in the path list; script location; glob mechanism; media-detection rules; deleted/renamed file handling; workflow structure.

### Deferred Ideas (OUT OF SCOPE)
Anything beyond the three pieces (for example checking that the committed image exists, checking video length, posting PR comments, auto-labelling). Put extra ideas in a new ticket (CLAUDE.md rule).
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| PRC-001 | UI pull requests show the change. Full text: `openspec/changes/add-web-ui/specs/contributing/spec.md` (read it before planning, executing or verifying; not restated here) | `check(paths, body)`: no UI path -> pass with or without media; UI path -> pass only when the body shows media. Template, CI check and CLAUDE.md rule are the three enforcement pieces |
</phase_requirements>

## Summary

Build three small things and one test layer. (1) `.github/pull_request_template.md` with a `## Screenshots / video` section. (2) A new, separate workflow `.github/workflows/pr-media.yml` that runs only on `pull_request` (types `opened`, `edited`, `synchronize`, `reopened`) and runs one stdlib Python script, `.github/scripts/check_pr_media.py`. (3) One bullet in the `## Rules` section of `CLAUDE.md`. The script holds the single UI path list (`UI_PATH_GLOBS`) and one pure function `check(paths, body) -> list[str]` (empty list = pass).

Use a **separate workflow file**, not a new job in `ci.yml`. The existing `tests/test_ci_workflow.py` pins `ci.yml` hard: `on:` must have exactly `push` and `pull_request` with no filter keys, exactly two `uses:` lines, exactly one `if:` line, exactly one `permissions:` key. Adding `types:` to `pull_request` or a second job would break those tests, and `edited` events would also re-run ruff and pytest for nothing. `ci.yml` stays byte-for-byte unchanged (so CI-001 is untouched).

Read the PR body and the base/head SHAs from the event file (`GITHUB_EVENT_PATH`) inside Python. The workflow then needs no `${{ }}` expression in any `run:` line, no env var carrying the body, no token beyond `contents: read`, and no network call from the script. Changed files come from `git diff --name-only --no-renames -z BASE...HEAD` after a `fetch-depth: 0` checkout. This needs no API call and no extra permission. It relies on the event's `base.sha` and `head.sha` being present in the checkout [ASSUMED: A13; fallback in Open Questions].

**Primary recommendation:** Separate workflow `pr-media.yml` (one pinned action, `contents: read`), logic in `.github/scripts/check_pr_media.py` (stdlib, pure `check()`), path list as one tuple constant in that file, custom 10-line glob-to-regex (not `fnmatch`), bounded regexes plus a body-length cap, template placeholder inside HTML comments only, and tests in two new files that read the workflow and template as text.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Decide "is this a UI PR" (path list) | CI script (`.github/scripts/check_pr_media.py`) | — | One constant, one place; workflow YAML must not repeat it |
| Decide "does the body show media" | CI script (pure function) | — | Pure function of body text, unit-testable with pytest |
| Get PR body, base/head SHA | GitHub event payload file | — | No API call, no token scope beyond `contents: read` |
| Get changed file list | `git diff` on the runner checkout | — | Deterministic, no pagination limit, no extra permission |
| Prompt the author | PR template | CLAUDE.md rule (agents) | Template reaches humans and `gh pr create` without `--body`; CLAUDE.md reaches agents |
| Block merge | Branch protection required check (owner action in GitHub settings) | — | Not a repo file; see Open Questions |

## Project Constraints (from CLAUDE.md)

- Commands: `uv sync`, `uv run pytest`, `uv run ruff check .` (ruff line-length 100, from `pyproject.toml`).
- Keep it small and deterministic: no API keys, no network calls, no embeddings.
- Every change comes with tests. Never skip or weaken a test. (Do not edit `tests/test_ci_workflow.py` assertions.)
- Do only what the ticket asks. Extra ideas go in a new ticket.
- PRs and code comments in English.
- Requirement text lives only in `openspec/`. Never restate, reword or invent requirements elsewhere. GSD never edits `openspec/`. (Reconciliation: owner decisions 2c and 4 ask for a CLAUDE.md rule, a template section and a CI message in PRC-001 wording. These are operational prompts that cite the ID "PRC-001"; they are not a second source of the requirement. Keep them short, always cite the ID, never copy the spec's SHALL sentences, and never link a change path that moves on archive.)
- Planning: `/gsd-plan-phase` must list `openspec/changes/add-web-ui/proposal.md`, `design.md` (does not exist here, only proposal.md, specs/ and tasks.md) and the delta specs in `<canonical_refs>`.
- Harness: `.harness/config.claude.json` `autonomy.always_human_paths` contains `.github/**` and `**/pyproject.toml` [VERIFIED: .harness/config.claude.json:14-31, quote: `"always_human_paths": [` ... `".github/**",` ... `"**/pyproject.toml",`]. So putting the script under `.github/scripts/` keeps every change to the path list human-reviewed, and the plan should not touch `pyproject.toml`.

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python stdlib (`re`, `json`, `os`, `subprocess`, `sys`) | 3.11 floor (`requires-python = ">=3.11"`) | Check logic and CLI | No dependency, no lock change, matches "no deps" project (`dependencies = []`) |
| `actions/checkout` | pinned SHA `3d3c42e5aac5ba805825da76410c181273ba90b1` (`# v7.0.1`) | Get repo + history for `git diff` | Same pin as `ci.yml` line 16 [VERIFIED: .github/workflows/ci.yml:16, quote: `uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1`] |
| `git` on `ubuntu-latest` runner | preinstalled | `git diff --name-only` | Preinstalled on GitHub-hosted runners [ASSUMED] |
| pytest >= 8, ruff >= 0.6 | existing dev group | Tests and lint | Already the project toolchain; `ruff check .` lints `.github/scripts/*.py` (verified: ruff 0.17.6 reported F401 on a scratch `.github/scripts/x.py`) |

### Supporting
None. No new packages, no `pyproject.toml` or `uv.lock` change.

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `git diff` for changed files | REST `GET /repos/{o}/{r}/pulls/{n}/files` with `GITHUB_TOKEN` | Needs `pull-requests: read`, network from the script, pagination (capped), and a second test seam. Rejected |
| Body from `GITHUB_EVENT_PATH` file | `env: PR_BODY: ${{ github.event.pull_request.body }}` | The env-var form is the documented safe pattern, but a body of up to about 65,536 characters (limit [ASSUMED: A10]) of multi-byte text can exceed the per-string `execve` limit (about 128 KiB on Linux) [ASSUMED]. Event file has no limit and needs zero `${{ }}` |
| New job in `ci.yml` | Separate `pr-media.yml` | Job in `ci.yml` breaks the existing shape tests and re-runs ruff/pytest on `edited`. Rejected |
| Custom glob regex | `fnmatch` | `fnmatch` treats `**` like `*` and `*` crosses `/`, so `**/*.html` does NOT match root-level `index.html` (verified below). Rejected |
| Custom glob regex | `PurePath.full_match` | Python 3.13 only; project floor is 3.11. Rejected |
| `actions/setup-python` / `setup-uv` in the media job | `python3` already on the runner | Fewer pinned actions to maintain. Script is stdlib-only and 3.11-safe, so any runner `python3` >= 3.11 works [ASSUMED: ubuntu-latest python3 >= 3.11] |

**Installation:** none.

**Version verification:** no packages are installed. The only external reference is the `actions/checkout` SHA, copied from the existing `ci.yml`.

## Package Legitimacy Audit

No external packages are added (stdlib only, no `uv add`). The `package-legitimacy` check does not apply. The only third-party code is `actions/checkout`, already pinned by SHA in `ci.yml`; reuse the identical SHA.

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
PR opened / edited (body) / synchronize (push) / reopened
        |
        v
GitHub starts workflow "PR media"  (event: pull_request only; push to main never triggers it)
        |
        v
actions/checkout (fetch-depth: 0, persist-credentials: false)
        |
        v
python3 .github/scripts/check_pr_media.py            (no ${{ }} in run:)
        |
        +--> read $GITHUB_EVENT_PATH (JSON)  --> body (may be null), base.sha, head.sha
        |         (no pull_request key -> exit 2, loud error)
        +--> git diff --name-only --no-renames -z BASE...HEAD --> changed paths (renames = old + new path)
        |
        v
check(paths, body)
   |-- ui_paths(paths) == []  --> PASS (media not required)
   |-- ui paths, has_media(body) --> PASS
   |-- ui paths, no media     --> print problem + UI file list, exit 1 (job fails)
```

### Recommended Project Structure
```
.github/
├── pull_request_template.md        # NEW: "Screenshots / video" section
├── scripts/
│   └── check_pr_media.py           # NEW: UI_PATH_GLOBS + check() + main(); stdlib only
└── workflows/
    ├── ci.yml                      # UNCHANGED
    └── pr-media.yml                # NEW
tests/
├── test_pr_media_check.py          # NEW: pure logic (globs, media, check, changed_paths in tmp git repo)
└── test_pr_media_workflow.py       # NEW: workflow + template + CLAUDE.md shape, text/stdlib
CLAUDE.md                           # one new bullet under ## Rules
```

### Pattern 1: Single path list, pure functions, thin I/O shell
**What:** `UI_PATH_GLOBS` is a tuple constant at the top of the script. `ui_paths`, `has_media` and `check` take plain values and return plain values. `changed_paths` (runs git) and `main` (reads event, prints, returns exit code) are the only impure parts.
**When to use:** always here. Tests call `check()` directly with lists and strings.
**Example (recommended skeleton; adjust names freely, keep behaviours):**
```python
"""PR media check (PRC-001). Stdlib only; runs in CI on pull_request events."""
import json
import os
import re
import subprocess
import sys

# The ONE place that says what counts as a page the user sees. Edit only here.
# `**/` = any depth including none; `**` = anything; `*` = anything except `/`.
UI_PATH_GLOBS = (
    "src/mnv/templates/**",
    "src/mnv/static/**",
    "src/mnv/web.py",     # FastAPI module that serves the pages (rename here if the name differs)
    "src/mnv/web/**",     # same module as a package
    "**/*.html",
    "**/*.css",
    "**/*.js",
)
MEDIA_EXT = r"(?:png|jpe?g|gif|webp|svg|mp4|mov|webm)"
MAX_BODY = 70_000  # bound the work (a PR body is limited to about 65k characters)


def _glob_to_regex(glob: str) -> re.Pattern[str]:
    i, out = 0, []
    while i < len(glob):
        if glob.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif glob.startswith("**", i):
            out.append(".*")
            i += 2
        elif glob[i] == "*":
            out.append("[^/]*")
            i += 1
        elif glob[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(glob[i]))
            i += 1
    return re.compile("".join(out) + r"\Z", re.IGNORECASE)


_UI_RES = tuple(_glob_to_regex(g) for g in UI_PATH_GLOBS)


def ui_paths(paths):
    return [p for p in paths if any(r.match(p) for r in _UI_RES)]
```
The glob translator was run this session on Python 3.15.2 (the only interpreter available here; it uses only `re` features present in 3.11): `**/*.html` matched `index.html` and `a/b/index.html`; `src/mnv/templates/**` matched `src/mnv/templates/a/b.txt`; `src/mnv/web.py` did not match `src/mnv/webx.py`; `**/*.html` did not match `index.html.bak`. `fnmatch.fnmatchcase("index.html", "**/*.html")` returned `False` on the same interpreter.

### Pattern 2: Media detection on a cleaned body
Strip, in this order: fenced code blocks, HTML comments (unterminated `<!--` swallows the rest), inline code spans. Then accept if ANY of these matches the cleaned text. All patterns are bounded (no unbounded nested quantifiers).
```python
_FENCE = re.compile(r"^[ ]{0,3}(`{3,}|~{3,}).*?(?:^[ ]{0,3}\1[`~]*[ \t]*$|\Z)", re.MULTILINE | re.DOTALL)
_COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)
_INLINE = re.compile(r"`[^`\n]{1,500}`")
_URL_CHARS = r"[^\s<>()\"']"
_MEDIA = (
    re.compile(r"!\[[^\]\n]{0,300}\]\(\s{0,5}<?[^)\s>]{1,2000}"),              # ![alt](target)
    re.compile(r"<(?:img|video)\b[^>]{0,2000}?\bsrc\s*=", re.IGNORECASE),               # <img src=, <video src=
    re.compile(r"https://github\.com/user-attachments/assets/[0-9A-Fa-f-]{8,}"),  # drag-and-drop image or video
    re.compile(r"https://(?:private-)?user-images\.githubusercontent\.com/\S+"),  # legacy uploads
    re.compile(rf"https?://{_URL_CHARS}+?\.{MEDIA_EXT}(?:[?#]{_URL_CHARS}*)?(?=[\s)<>\"']|$)", re.IGNORECASE),
    re.compile(rf"\]\(\s*<?[^)\s>]+?\.{MEDIA_EXT}(?:[?#][^)\s>]*)?>?\s*\)", re.IGNORECASE),  # [text](rel/or/abs.png)
)


def has_media(body):
    if not body:                      # None (empty description is null in the event) or ""
        return False
    text = _INLINE.sub("", _COMMENT.sub("", _FENCE.sub("", body[:MAX_BODY])))
    return any(p.search(text) for p in _MEDIA)
```
Prototype results (run this session, 23 cases, all as expected): `None` and `""` -> no media; `![s](https://x/y)` yes; `![s](docs/a.png)` yes; user-attachments assets URL yes; `user-attachments/files/123/log.zip` no; `user-attachments/files/123/demo.mp4` yes; `<img ... src=...>` and `<video src=...>` yes; `[shot](https://github.com/o/r/blob/br/docs/s.png?raw=true)` yes; `[demo](docs/demo.MOV)` yes; media only inside an HTML comment (single or multi-line, or unterminated) no; media only inside a fenced block or inline code no; prose `see screenshot.png` no; plain link to `page.html` no; `![alt]()` no; real image after a comment or after a fence yes; CRLF body yes.

**Do not** build these regexes in the unbounded form `[^\]\n]*` / `[^>]*` / `(`+)(?:(?!\1).)+?\1`. Measured: `"![" * 20000` took 1.8 s, `"<img " * 12000` took 2.7 s, and `"![" * 30000 + "`" * 20000` ran past a 120 s timeout. With the bounded patterns and the `MAX_BODY` cut, the same inputs ran in 0.05 s, 0.5 s and 0.11 s.

### Pattern 3: `check` and `main`
```python
def check(paths, body):
    """Return problem lines. Empty list = the PR passes."""
    ui = ui_paths(paths)
    if not ui or has_media(body):
        return []
    return [
        (
            "PR media check failed (PRC-001): this PR changes UI files but its description "
            "has no screenshot or video."
        ),
        "UI files changed:",
        *[f"  - {p}" for p in ui[:20]],
        (
            "Add a screenshot of the changed page (a short video if the change is an "
            "interaction) to the PR description. An image committed on this branch and "
            "linked from the description counts. Save the description; this check runs again."
        ),
    ]


def changed_paths(base, head, cwd=None):
    for sha in (base, head):
        if not re.fullmatch(r"[0-9a-f]{40,64}", sha):
            raise ValueError(f"not a commit SHA: {sha!r}")
    out = subprocess.run(
        ["git", "diff", "--name-only", "--no-renames", "-z", f"{base}...{head}", "--"],
        capture_output=True, check=True, cwd=cwd,
    ).stdout
    return [p.decode("utf-8", "surrogateescape") for p in out.split(b"\0") if p]


def main(env=None):
    env = os.environ if env is None else env
    with open(env["GITHUB_EVENT_PATH"], encoding="utf-8") as fh:
        event = json.load(fh)
    pr = event.get("pull_request")
    if pr is None:                      # wrong trigger: fail loudly, never pass silently
        print("pr-media: not a pull_request event", file=sys.stderr)
        return 2
    paths = changed_paths(pr["base"]["sha"], pr["head"]["sha"])
    problems = check(paths, pr.get("body"))
    print("\n".join(problems) if problems else "pr-media: ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
```
`git diff --name-only --no-renames -z BASE...HEAD --` was run this session on a scratch repo and returned `src/mnv/templates/a.html` NUL-terminated for a deletion.

### Pattern 4: The workflow (separate file)
```yaml
name: PR media

on:
  pull_request:
    types: [opened, edited, synchronize, reopened]

permissions:
  contents: read

concurrency:
  group: pr-media-${{ github.event.pull_request.number }}
  cancel-in-progress: true

jobs:
  media:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          fetch-depth: 0
          persist-credentials: false
      - name: Check PR media
        run: python3 .github/scripts/check_pr_media.py
```
Rules for this file:
- No `paths:` / `paths-ignore:` filter on the trigger. A filtered workflow does not run for non-matching PRs, so the check would stay "pending" if the owner marks it required [ASSUMED: A11]. The script itself decides pass for non-UI PRs.
- Never `pull_request_target` (runs in the base-repo context with a privileged token while handling attacker-controlled input) [ASSUMED: A12].
- No `${{ }}` inside any `run:` line. The only expression is `github.event.pull_request.number` in `concurrency.group`, a GitHub-generated integer.
- `push` is not a trigger, so a push to `main` (no PR body) never runs it.
- Keep it in block style so the stdlib text tests can parse it, the same way `tests/test_ci_workflow.py` does.

### Anti-Patterns to Avoid
- **Repeating the path list in YAML** (for example `on.pull_request.paths`): two places to edit, and it breaks required-check behaviour. Keep it only in `UI_PATH_GLOBS`.
- **Putting `![...](...)` or a sample URL in the template outside an HTML comment**: it would count as media and every UI PR using the unedited template would pass.
- **`${{ github.event.pull_request.body }}` in a `run:` line**: script injection. GitHub's guidance: "the preferred approach to handling untrusted input is to set the value of the expression to an intermediate environment" variable [CITED: docs.github.com/en/actions/reference/security/secure-use]. This design avoids even that by reading the event file.
- **Linking the add-web-ui change path from CLAUDE.md**: the change folder moves on archive (see the commit "point requirement links at openspec/specs after the archive"). Cite "PRC-001" by ID only.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Changed file list | Parse `git log`, call the pulls/files API | `git diff --name-only --no-renames -z BASE...HEAD` | One command, handles any file count, NUL-safe for odd file names |
| Markdown parsing | A markdown parser or dependency | The 6 bounded regexes above on a comment/code-stripped body | Only "is there media" is needed; no dependency allowed |
| YAML parsing in tests | PyYAML | Text-based helpers like `_top_block` in `tests/test_ci_workflow.py` | Phase 1 decision: no PyYAML, `pyproject.toml` and `uv.lock` unchanged |
| Re-checking the committed image exists | File existence check against the branch | Nothing (out of scope) | Owner said a linked committed image counts; verifying is a new ticket |

**Key insight:** the hard parts are not the regexes but (a) the template placeholder not counting as media, (b) glob semantics for `**`, (c) bounded regexes on untrusted input, and (d) not breaking the pinned `ci.yml` shape tests.

## Decisions for the planner (answers to the research questions)

1. **Getting body and changed files.** Body and SHAs from the event JSON at `GITHUB_EVENT_PATH`; changed files from `git diff` after `fetch-depth: 0`. Both need only `contents: read`. The `pull_request` event payload carries `pull_request.body`, which is `null` for an empty description, so `has_media(None)` must return False [CITED: docs.github.com events payload; behaviour of null body ASSUMED from API knowledge]. Default `pull_request` types are `opened`, `synchronize`, `reopened` [CITED: docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows, quote: "By default, a workflow only runs when a `pull_request` event's activity type is `opened`, `synchronize`, or `reopened`."]. `edited` is in the list of available types on that page, so add it explicitly: `types: [opened, edited, synchronize, reopened]`.
2. **Where the path list lives.** `UI_PATH_GLOBS` in `.github/scripts/check_pr_media.py`. Not in YAML, not in `src/mnv` (would ship in the wheel), not in a second config file (a JSON/TOML file adds parsing and one more file for no gain).
3. **Web module name.** `src/mnv/web.py` plus `src/mnv/web/**`. The add-web-ui proposal says only "A small FastAPI app serves a JSON API for search and for one meeting. One HTML page searches; a second page shows a meeting transcript." [VERIFIED: openspec/changes/add-web-ui/proposal.md:7-8] and no module name is fixed anywhere (`src/mnv` today has `chunking.py`, `cli.py`, `index.py`, `ingest.py`, `search.py`, `__init__.py`). Tell the planner to record in the SUMMARY that the later web phase must keep this entry in sync with its real module name. Known false positive: if the same module also holds API routes, an API-only PR to it counts as UI. Accepted per decision 3 ("the module that serves the pages"); splitting API routes into their own module later removes it.
4. **Image/video rules.** See Pattern 2. Extensions: `.png .jpg .jpeg .gif .webp .svg .mp4 .mov .webm`. GitHub's own list of attachable types is PNG, GIF, JPEG (`.jpg`, `.jpeg`), SVG and video `.mp4`, `.mov`, `.webm` [CITED: docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/attaching-files]; `.webp` is added as harmless.
5. **Glob semantics.** `fnmatch` has `*` crossing `/` and no `**` meaning; `**/*.html` fails on a root file (run this session). `PurePath.full_match` is 3.13+. Use the 25-line `_glob_to_regex` above, case-insensitive. Test it with root-level and nested paths.
6. **Deleted and renamed UI files DO count as a UI change.** Use `--no-renames` so a rename shows as delete(old) + add(new): both paths are tested. Default `git diff --name-only` shows only the new name of a rename; verified this session: renaming `src/mnv/templates/a.html` to `src/mnv/old.txt` printed only `src/mnv/old.txt` by default, and both paths with `--no-renames`. Justification: removing or moving a page changes what the user sees, and a rename out of a UI path would otherwise slip through. The author shows the affected page (or the page that replaces it) in a screenshot. If this proves annoying, the owner can narrow it later in one place; add as an Open Question.
7. **Trigger and re-run.** Editing the description fires `edited`, which starts a new run with the new body. A manual "Re-run jobs" button reuses the old event payload (stale body) [ASSUMED], so the planner should write the failure message to say "save the description" (an edit re-triggers the check), not "re-run".
8. **Where it runs.** New workflow file, one job `media`, `permissions: contents: read`, one SHA-pinned action. Stale-result race on rapid edits: the `concurrency` block cancels the older run [ASSUMED behaviour of check-run ordering].
9. **Merge conflicts.** "Workflows will not run on `pull_request` activity if the pull request has a merge conflict." [CITED: docs.github.com events page]. The check is absent until the conflict is fixed; nothing to build.
10. **Forks.** "The `GITHUB_TOKEN` has read-only permissions in pull requests from forked repositories." and secrets are not passed [CITED: same page]. The design needs neither.

## PR template (`.github/pull_request_template.md`)

GitHub picks up a single template at `.github/pull_request_template.md` [ASSUMED from GitHub docs knowledge; verify at first PR]. Recommended content (placeholder text only inside HTML comments, no image syntax, no media-extension URL, no `-->` inside a comment):

```markdown
## What changed and why
<!-- One or two sentences. -->

## Screenshots / video
<!-- If this PR changes a page the user sees, add at least one screenshot of the changed page. Use a short video if the change is an interaction. Drag the file into this box, or link an image committed on this branch. -->
<!-- If this PR has no UI change, write "No UI change." and leave the media out. -->
```
Wording follows PRC-001 (spec file above) in plain words: screenshot of the changed page, short video for an interaction, nothing required without a UI change. The heading text `Screenshots / video` is the one the owner named.

## CLAUDE.md rule (one bullet under `## Rules`)

Recommended (short, cites the ID not a path, operational prompt not a restated requirement):
`- A PR that changes a page the user sees (HTML, CSS, JS, templates, static files or the module that serves them) must have a screenshot of the changed page in its description, or a short video for an interaction (PRC-001). An image committed on the PR branch and linked from the description counts. CI fails the PR otherwise (.github/workflows/pr-media.yml).`

## Common Pitfalls

### Pitfall 1: Placeholder text counts as media
**What goes wrong:** the unedited template passes the check for a UI PR.
**Why it happens:** an example image in the template, not in a comment, or a comment parser that misses multi-line or unterminated comments.
**How to avoid:** comments stripped first (including unterminated `<!--`); test that feeds the real template file text to `check(["src/mnv/templates/x.html"], template_text)` and expects a failure.
**Warning signs:** template test passes for UI paths.

### Pitfall 2: `**/*.html` misses root files with fnmatch
**What goes wrong:** `index.html` at repo root not detected. **How to avoid:** the custom translator and a test for root-level `index.html`.

### Pitfall 3: ReDoS-style slowness on a hostile body
**What goes wrong:** an attacker-controlled PR body stalls the job (measured 1.8 s to over 120 s with unbounded forms). **How to avoid:** bounded quantifiers, `MAX_BODY` cut, a test with `"![" * 30000 + "`" * 20000` and `"<img " * 14000` that just completes.

### Pitfall 4: Breaking the existing CI shape tests
**What goes wrong:** editing `ci.yml` fails `test_triggers_push_main_and_pull_request` (`pull_request` must have no filter keys), `test_only_pinned_first_party_actions` (exactly two `uses:`) or `test_failures_are_not_swallowed` (only one `if:`). **How to avoid:** do not touch `ci.yml`; run `uv run pytest tests/test_ci_workflow.py` in the plan's verify step.

### Pitfall 5: Filenames with unusual characters
**What goes wrong:** quoted or newline-containing paths break parsing. **How to avoid:** `-z` and split on NUL (shown above).

### Pitfall 6: Required-check pending forever
**What goes wrong:** a `paths:` filter on the trigger leaves a required check unreported. **How to avoid:** no filter; the script passes non-UI PRs.

### Pitfall 7: Relative links in the description
**What goes wrong:** the author links `docs/shot.png` relative; how GitHub resolves it in a PR description is uncertain [ASSUMED]. The check accepts it (extension rule), but it may render broken. **How to avoid:** the CLAUDE.md rule and template say "link an image committed on this branch"; recommend a full `https://github.com/<owner>/<repo>/blob/<branch>/<path>.png?raw=true` URL in the author guidance. The check accepts both.

### Pitfall 8: Importing a script under `.github/` from tests
`.github/scripts` is not a package or on `sys.path`, and `pyproject.toml` must not change (always-human path). Load it in tests with `importlib.util.spec_from_file_location`. Put the module in `sys.modules` before `exec_module` if anything in it uses `dataclasses`; the skeleton above does not, so this is only a note.

### Pitfall 9: Lint rules of the locked ruff
The locked ruff is 0.17.6 [VERIFIED: uv.lock:86-87, quote: `name = "ruff"` / `version = "0.17.6"`]. With no `select` in `pyproject.toml` it flagged `re.M`/`re.S`/`re.I` aliases (FURB167) and unparenthesized implicit string concatenation inside a list (ISC004) in an earlier draft of the skeleton. The skeleton below uses `re.MULTILINE`, `re.DOTALL`, `re.IGNORECASE` and parenthesized strings. Run `uv run ruff check .` on every task.

## Code Examples

### Tests: pure logic (new `tests/test_pr_media_check.py`)
This file was run against the skeleton above in a scratch mini-repo with the locked ruff 0.17.6 and pytest: `ruff check .` clean, 17 passed. Extend it with the media-form parametrization (every form in Pattern 2) before using it.
```python
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / ".github" / "scripts" / "check_pr_media.py"
_spec = importlib.util.spec_from_file_location("check_pr_media", SCRIPT)
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)

UI = ["src/mnv/templates/search.html"]
IMAGE = "![search page](https://github.com/user-attachments/assets/1b2c3d4e-0000-1111-2222-333344445555)"


def test_no_ui_no_media_passes():
    assert m.check(["src/mnv/search.py", "src/mnv/cli.py", "README.md"], None) == []


def test_ui_without_media_fails_and_lists_file():
    problems = m.check(UI, "No screenshot")
    assert problems and any("src/mnv/templates/search.html" in p for p in problems)


def test_ui_with_markdown_image_passes():
    assert m.check(UI, IMAGE) == []


def test_placeholder_comment_does_not_count():
    assert m.check(UI, "<!--\nDrop an image\n![alt](x.png)\n-->") != []


@pytest.mark.parametrize(
    "path",
    ["index.html", "a/b/x.css", "src/mnv/static/app.js", "src/mnv/web.py", "src/mnv/web/routes.py"],
)
def test_ui_globs_match(path):
    assert m.ui_paths([path]) == [path]


@pytest.mark.parametrize(
    "path", ["src/mnv/search.py", "src/mnv/webx.py", "index.html.bak", "tests/test_x.py"]
)
def test_non_ui_paths_do_not_match(path):
    assert m.ui_paths([path]) == []


def _git(cwd, *args):
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=cwd, check=True, capture_output=True,
    )


def _sha(cwd):
    out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=cwd, check=True, capture_output=True)
    return out.stdout.decode().strip()


def test_rename_and_delete_report_old_and_new_path(tmp_path):
    _git(tmp_path, "init", "-q", "-b", "main")
    page = tmp_path / "src" / "mnv" / "templates" / "a.html"
    page.parent.mkdir(parents=True)
    page.write_text("<html>" + "x" * 200 + "</html>\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "one")
    base = _sha(tmp_path)
    _git(tmp_path, "mv", "src/mnv/templates/a.html", "src/mnv/old.txt")
    _git(tmp_path, "commit", "-q", "-m", "two")
    paths = m.changed_paths(base, _sha(tmp_path), cwd=tmp_path)
    assert sorted(paths) == ["src/mnv/old.txt", "src/mnv/templates/a.html"]


def _write_event(tmp_path, pull_request):
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"pull_request": pull_request} if pull_request else {}))
    return {"GITHUB_EVENT_PATH": str(event)}


def test_main_fails_ui_pr_with_null_body(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    (repo / "keep.txt").write_text("k\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "one")
    base = _sha(repo)
    (repo / "index.html").write_text("<html></html>\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "two")
    head = _sha(repo)
    monkeypatch.chdir(repo)
    env = _write_event(tmp_path, {"body": None, "base": {"sha": base}, "head": {"sha": head}})
    assert m.main(env) == 1
    env = _write_event(tmp_path, {"body": IMAGE, "base": {"sha": base}, "head": {"sha": head}})
    assert m.main(env) == 0


def test_main_rejects_non_pull_request_event(tmp_path):
    assert m.main(_write_event(tmp_path, None)) == 2


def test_hostile_body_completes():
    assert m.has_media("![" * 30000 + "`" * 20000) is False
    assert m.has_media("<img " * 14000) is False
```
`main()` calls `changed_paths` without `cwd`, so the `main` test must `monkeypatch.chdir(repo)` into a throwaway git repo (done above); it never touches the network.

### Tests: shape (new `tests/test_pr_media_workflow.py`, stdlib text reading like `tests/test_ci_workflow.py`)
Assert on `.github/workflows/pr-media.yml`: `on:` has exactly `pull_request` (no `push`, no `pull_request_target`); `types: [opened, edited, synchronize, reopened]`; no `paths:`/`paths-ignore:`/`branches:` keys; `permissions:` is exactly `contents: read`; exactly one `uses:` and it is `actions/checkout@<40-hex>`; `persist-credentials: false` and `fetch-depth: 0`; no `continue-on-error`; no `||` in `run:` lines; **no `${{` inside any `run:` line**; the run line is `python3 .github/scripts/check_pr_media.py`; no UI glob text (for example `*.html`) appears in the workflow (single source of truth). Assert on the template: file exists, has a `## Screenshots / video` heading, and `check(UI, template_text) != []` while `check(["src/mnv/cli.py"], template_text) == []`. Assert on `CLAUDE.md`: a line mentioning `PRC-001`, `screenshot` and `video`.
Reuse of helpers: `tests/` has no `__init__.py` (listing this session), so `from test_ci_workflow import _top_block` works under pytest's default prepend import mode, but couples two test files. Default: copy the 8-line `_top_block` into the new test file.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Inline `${{ github.event... }}` in `run:` | Read event file or pass via intermediate env var | GitHub security guidance | No script injection from PR body |
| Tag-pinned actions | Full-length commit SHA pin | GitHub guidance: "Pin references to actions to a commit SHA in your workflow files." [CITED: docs.github.com/en/actions/reference/security/secure-use] | Already the repo convention |
| Image URLs `user-images.githubusercontent.com` | `https://github.com/user-attachments/assets/<id>` for drag-and-drop images and videos | recent GitHub behaviour [ASSUMED; GitHub docs only say "the anonymized URL"] | Accept both |

**Deprecated/outdated:** none relevant.

## Runtime State Inventory

Not a rename/refactor/migration phase. Omitted.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `ubuntu-latest` has `git` and a `python3` >= 3.11 | Standard Stack | Job fails on startup; fallback is adding SHA-pinned `astral-sh/setup-uv` (same SHA as `ci.yml` line 19) and `uv run --no-project python` |
| A2 | `pull_request.body` is `null` in the payload for an empty description | Decisions 1 | None: code handles `None` and `""` either way |
| A3 | "Re-run jobs" reuses the old payload (stale body) | Decisions 7 | Only affects message wording |
| A4 | `concurrency` with `cancel-in-progress` handles stale-result ordering on rapid edits | Decisions 8 | Rare stale red/green status; remove the block if the owner prefers fewer lines |
| A5 | Relative image links in a PR description may not render | Pitfall 7 | Author guidance wording only; check accepts both |
| A6 | `.github/pull_request_template.md` is the picked-up single template | PR template | Template not offered; move path |
| A7 | Drag-and-drop uploads give `github.com/user-attachments/assets/<id>` for both images and videos; non-media files give `user-attachments/files/<id>/<name>` | Pattern 2 | A video upload with another URL shape fails the check; owner can paste a `.mp4` link or add a pattern |
| A8 | Env var per-string size limit (about 128 KiB) vs body size | Alternatives | None for this design (event file is used) |
| A10 | A PR body is limited to about 65,536 characters | Pattern 2 (`MAX_BODY`) | Cap is only a safety bound; harmless if the real limit differs |
| A11 | A workflow skipped by a `paths:` filter leaves a required check pending | Pattern 4 | Only affects whether a path filter is safe; design avoids it anyway |
| A12 | `pull_request_target` runs with a privileged token on untrusted input | Pattern 4 | Design avoids it anyway |
| A13 | After `actions/checkout` with `fetch-depth: 0` on a `pull_request` event, both `pull_request.base.sha` and `pull_request.head.sha` from the payload exist as commits in the checkout (head is the merge commit's second parent; base is on the base branch history) | Pattern 3/4, Decisions 1 | If wrong, `git diff` exits 128 (unknown revision) and EVERY PR goes red. Fallback: diff the checked-out merge commit against its first parent, `git diff --name-only --no-renames -z HEAD^1 HEAD` (use `fetch-depth: 2`). Mitigation: first live PR proves it; the owner reviews `.github` changes anyway |
| A9 | Web module will be named `src/mnv/web.py` or a `web/` package | Decisions 3 | A UI PR touching a differently named module escapes the check (unless it also changes html/css/js); the web phase must update the list |

## Open Questions

1. **Branch protection.** To block merging, the owner must mark `PR media / media` as a required check in GitHub settings. Not a repo file; mention in the plan's SUMMARY as an owner action. Fine to leave unrequired (check still shows red).
2. **Deleted UI files.** Recommended to count; confirm with the owner when reviewing the PR.
3. **Web module name** (A9). Owner or the later web phase confirms; one-line edit.
4. **Diff method risk (A13).** If the first live PR shows `fatal: bad revision` in the job log, switch `changed_paths` to the `HEAD^1 HEAD` merge-commit diff with `fetch-depth: 2`. Say so in the plan's SUMMARY so the owner knows the fallback.
5. **Live proof.** The workflow can only truly run on GitHub. The first PR (this one, which has no UI path, so it should pass) proves the non-UI path; the UI-fail path is proven by unit tests plus, optionally, a throwaway PR the owner opens. The plan should not push or open PRs.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| git | `changed_paths` test with a tmp repo, scratch checks | yes | present (used this session) | skip nothing; tests need it, CI runner has it |
| uv | `uv run pytest`, `uv run ruff check .` | yes | 0.13.8 | — |
| Python 3.11 | project floor | not checked locally (local `python3` is 3.15.2); `ci.yml` runs pytest on 3.11 via setup-uv | — | Write 3.11-safe code only: no `PurePath.full_match` (3.13+), no PEP 695 syntax |
| Network | not needed by script or tests | n/a | — | — |

**Missing dependencies with no fallback:** none.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest >= 8 (dev group); ruff >= 0.6 |
| Config file | `pyproject.toml` `[tool.pytest.ini_options] testpaths = ["tests"]` (do not change) |
| Quick run command | `uv run pytest tests/test_pr_media_check.py tests/test_pr_media_workflow.py tests/test_ci_workflow.py -q` |
| Full suite command | `uv run pytest && uv run ruff check .` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| PRC-001 | UI path + no media -> fail; message lists UI files | unit | `uv run pytest tests/test_pr_media_check.py -k "ui_without_media" -x` | Wave 0 |
| PRC-001 | UI path + each media form -> pass (md image, `<img>`, `<video>`, user-attachments URL, link to image/video extension incl. `?raw=true`, relative link) | unit (parametrized) | `uv run pytest tests/test_pr_media_check.py -k media_forms -x` | Wave 0 |
| PRC-001 | No UI path -> pass with or without media (API-only, CLI-only, README) | unit | `uv run pytest tests/test_pr_media_check.py -k no_ui -x` | Wave 0 |
| PRC-001 | None / empty body, template comments, fenced code, inline code, prose filename do not count | unit | `uv run pytest tests/test_pr_media_check.py -k "empty or comment or code or prose" -x` | Wave 0 |
| PRC-001 | Path list: every glob matches root and nested; near-misses do not | unit (parametrized) | `uv run pytest tests/test_pr_media_check.py -k globs -x` | Wave 0 |
| PRC-001 | Delete and rename of a UI file count (both old and new path) | integration (tmp git repo, no network) | `uv run pytest tests/test_pr_media_check.py -k "rename or delete" -x` | Wave 0 |
| PRC-001 | `main()` exit codes 0/1/2 from an event JSON file | unit | `uv run pytest tests/test_pr_media_check.py -k main -x` | Wave 0 |
| PRC-001 | Hostile body completes (bounded regexes) | unit | `uv run pytest tests/test_pr_media_check.py -k stress -x` | Wave 0 |
| PRC-001 | Workflow: only `pull_request`, 4 types, no path filter, `contents: read`, one pinned action, no `${{` in `run:`, no UI globs repeated | shape (text, stdlib) | `uv run pytest tests/test_pr_media_workflow.py -x` | Wave 0 |
| PRC-001 | Template has `## Screenshots / video`, unedited template fails for a UI PR and passes for a non-UI PR | shape + unit | `uv run pytest tests/test_pr_media_workflow.py -k template -x` | Wave 0 |
| PRC-001 | CLAUDE.md rule present | shape | `uv run pytest tests/test_pr_media_workflow.py -k claude_md -x` | Wave 0 |
| CI-001 (regression) | `ci.yml` unchanged and its tests still pass | existing | `uv run pytest tests/test_ci_workflow.py -x` | exists |
| Lint | New `.py` files clean | lint | `uv run ruff check .` | exists |
| Live behaviour on GitHub (run starts on `edited`, red/green status) | manual-only | Cannot run offline; verified when the owner reviews the PR (non-UI PR shows green) | n/a |
| Branch protection required check | manual-only | Owner action in GitHub settings | n/a |

### Sampling Rate
- **Per task commit:** the quick run command (all three workflow/check test files).
- **Per wave merge:** `uv run pytest && uv run ruff check .`
- **Phase gate:** full suite green and `git diff main -- .github/workflows/ci.yml` empty before `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] `tests/test_pr_media_check.py` - covers the logic rows above
- [ ] `tests/test_pr_media_workflow.py` - covers workflow, template, CLAUDE.md rows
- [ ] `.github/scripts/check_pr_media.py`, `.github/workflows/pr-media.yml`, `.github/pull_request_template.md`, the CLAUDE.md bullet: the artefacts under test (write tests first or in the same task)
- Framework install: none.

## Security Domain

`security_enforcement` is enabled (config.json, `security_asvs_level: 1`).

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | no auth in this phase |
| V3 Session Management | no | — |
| V4 Access Control | yes (CI token) | `permissions: contents: read` only; `persist-credentials: false`; never `pull_request_target`; fork PRs get a read-only token |
| V5 Input Validation | yes | PR body, file names and SHAs are untrusted: no `${{ }}` in `run:`, body read from the event file, argv-list `subprocess` (no shell), SHA format check, bounded regexes, body length cap, `-z` file list |
| V6 Cryptography | no | — |
| V14 Config / supply chain | yes | one action, pinned to a full commit SHA, same SHA as `ci.yml`; no new dependencies |

### Known Threat Patterns for GitHub Actions + stdlib Python

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Script injection via PR body, title or branch name in `run:` | Tampering / Elevation | Event-file read; test asserts no `${{` in any `run:` line |
| ReDoS on hostile PR body | Denial of service | Bounded regexes + `MAX_BODY`; stress test |
| PR changes the check script to pass itself | Tampering | Accepted: `pull_request` runs the PR's own code, and `.github/**` is always-human reviewed (owner decision 5) |
| Option injection into `git diff` | Tampering | SHA regex validation and `--` separator, argv list |
| Over-privileged token | Elevation | `contents: read` only, test asserts no `write` |

## Sources

### Primary (HIGH confidence)
- Repository files read this session: `.github/workflows/ci.yml`, `tests/test_ci_workflow.py`, `pyproject.toml`, `CLAUDE.md`, `.planning/STATE.md`, `.planning/REQUIREMENTS.md`, `.planning/ROADMAP.md`, `.planning/config.json`, `.planning/PROJECT.md`, `.harness/config.claude.json`, `openspec/changes/add-web-ui/proposal.md`, `specs/contributing/spec.md`, `specs/web/spec.md`, `specs/api/spec.md`, `openspec/specs/ci/spec.md`, `src/mnv` listing, `tests/` listing
- Local experiments this session (scratch directory, not in the repo): fnmatch vs custom glob results, bounded vs unbounded regex timings, 23-case media prototype, `git diff --no-renames -z`, ruff linting of `.github/scripts`

### Secondary (MEDIUM confidence)
- docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows (default types, available types, merge-conflict rule, `GITHUB_SHA` merge commit, fork token)
- docs.github.com/en/actions/reference/security/secure-use (intermediate env var, SHA pinning)
- docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/attaching-files (image and video types)

### Tertiary (LOW confidence)
- Web search results on `user-attachments/assets` URL shape (secondary sources; see A7)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - stdlib only; pinned SHA copied from `ci.yml`
- Architecture: HIGH - design checked against the existing shape tests; regexes and git behaviour run locally
- Pitfalls: HIGH for repo-specific ones; MEDIUM for GitHub rendering and URL-shape details (A5, A7)

**Research date:** 2026-12-06
**Valid until:** 2027-01-05 (GitHub URL formats and runner images change; the rest is stable)
