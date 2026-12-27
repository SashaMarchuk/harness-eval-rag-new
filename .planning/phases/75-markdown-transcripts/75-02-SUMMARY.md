---
phase: 75-markdown-transcripts
plan: "02"
status: complete
requirements-completed: [SRC-002, SRC-010, SRC-012]
---

# Phase 75 plan 02 — Markdown transcripts

The branch already contained the handoff (03046d7), the launcher fix (82c256d) and the approved specification from PR 223. The prior phase files remain intact. Execution used the existing branch and the operator's approval at the dependency checkpoint.

## Execution

- The regression commit (130d535) reproduced four failures with 33 passing reader cases. The fenced example from PR 221 returned the closing fence at line 7 and the follow-up at line 9.
- The approved package commit (9f88d6b) pins markdown-it-py 4.4.0 with mdurl 0.1.2. PyPI reported MIT classifiers for both. The operator checked archive hashes.
- The reader commit (75fb1fb) uses CommonMark block maps and source slices. The reader, format and header run passed 132 tests. The opening speaker exception and lowercase YAML precedence remain as documented in the earlier review.
- The source policy commit (e31fba0) covers sync, direct file refusals, demo, the routing example and a standalone offline doctor notice. The doctor command was a help preview on this branch. The phase 71 handler can reuse markdown_notices once when integrated.
- The dependency assertion commit (f04105b) corrected the sole failure in the first offline run. The assertion still compares the full dependency list.

## Evidence

PR 221 list and quote checks returned both decisions at lines 2–3 and the follow-up at line 6. The fenced case returned `Approved launch Set budget ---` at line 4 and `Follow up next week` at line 9. The physical decision lines were 4 and 5. Both fence styles, indented code and an unclosed fence passed.

The mixed folder produced a single cached file by default and two with explicit opt-in. Both runs skipped the hidden file and PDF. The doctor test returned exactly one line for two unread files.

`info: team: add .md to suffixes to read Markdown files`

The focused source and demo run passed 180 tests. The additional speaker sync case passed separately. The combined Markdown, mixed folder and doctor rerun passed 42 tests. The external launcher passed twice on the integrated tree.

The final run at f04105b used `uv run --offline pytest tests bench`. It passed 2853 tests with one expected failure and five model tests deselected. Ruff and all 25 strict OpenSpec checks passed. The shared planning slot covered the state, roadmap and requirements edits.
