---
phase: 41-close-milestone-v7-0-ticket-111
reviewed: 2026-12-14T21:43:24Z
depth: standard
files_reviewed: 5
files_reviewed_list:
  - openspec/changes/archive/2026-12-15-add-collections-and-hybrid-search/tasks.md
  - openspec/specs/collections/spec.md
  - openspec/specs/layers/spec.md
  - openspec/specs/semantic-search/spec.md
  - openspec/specs/store/spec.md
findings:
  critical: 0
  warning: 1
  info: 2
  total: 3
  necessity: 0
status: issues_found
---

# Phase 41: Code Review Report

**Reviewed:** 2026-12-14T21:43:24Z
**Depth:** standard
**Files Reviewed:** 5
**Status:** issues_found

## Summary

Phase 41 archives the OpenSpec change `add-collections-and-hybrid-search` and promotes its delta specs into `openspec/specs/`. No product code is in scope. There is no BLOCKER.

The promotion is faithful. One WARNING remains: the STO-002 box in `tasks.md` is ticked, but one part of STO-002 is not met and no issue tracks it (WR-01). Two Info notes follow.

What I checked, with the evidence:

1. **The promoted specs match the delta exactly.** A script parsed every `### Requirement:` block in the archived delta specs and in the canonical specs, then compared them byte for byte.
   - ADDED COL-001 to COL-006, LAY-004 to LAY-006 and SEM-002 to SEM-005 are each present once and identical.
   - MODIFIED LAY-001, LAY-003, SEM-001, STO-001 and STO-002 are fully replaced and identical, scenarios included.
   - REMOVED LAY-002 is gone from `openspec/specs/layers/spec.md`.
   - No requirement outside the delta changed, none was lost, and no requirement ID appears twice across `openspec/specs/*/spec.md`.
   - The Purpose lines of the layers, semantic-search and store specs are unchanged.
2. **A fresh archive gives the same result.** I extracted `openspec/` from `ho/20261214-201649-551e45` into a scratch folder and ran `openspec archive add-collections-and-hybrid-search --yes` there. Its `openspec/specs/` equals this branch's copy except for one line: line 4 of `openspec/specs/collections/spec.md`. There, the tool's default "TBD - created by archiving change ..." text is replaced by a hand-written Purpose sentence (see IN-01).
3. **The archive move is clean.** `git diff -M` shows `design.md`, `proposal.md` and the four delta specs as renames with 100% similarity. `tasks.md` differs from the base only in `[ ]` → `[x]`. I checked this by diffing the base file, with every box ticked, against the archived file.
4. **Strict validation.** `openspec validate --all --strict` reports "Totals: 16 passed, 2 failed (18 items)".
   - The only failures are the accepted length warnings: `requirements[0]` of `spec/embeddings` (EMB-001, line 8) and `requirements[0]` and `[1]` of `spec/store` (STO-001 and STO-002).
   - The base had only the EMB-001 warning. The store warnings come from the promoted MODIFIED text, which this ticket may not change.
   - Validation also prints two INFO lines for the active change `add-answers-and-evals`: "access target spec does not exist" and "MCP-010 not found". Both lines already appear on the base, and they concern a later change, so they are not findings here.
5. **Each ticked box in `tasks.md` has evidence in the repo, except the STO-002 query part (WR-01).**
   - The fixtures `tests/fixtures/topics.txt` and `tests/fixtures/ukrainian-meeting.txt` exist.
   - The commands `mnv build`, `route`, `review`, `find` and `show` are registered in `src/mnv/cli.py` (lines 214-312).
   - Every test file that the v7.0 audit table cites exists: `tests/test_layers.py`, `test_cli_ingest.py`, `test_eval.py`, `test_routing.py`, `test_build.py`, `test_duplicates.py`, `test_cli_route_review.py`, `test_find.py`, `test_cli_find.py` and `test_cli_show.py`.
   - README.md has "Collections and routing", "Routing example" and "What to back up" sections (lines 77-119). Lines 55-73 of its configuration table list every key of this milestone: `layers.*`, `index_dir`, `collections`, `collections.<name>.description`, every `routing.rules[]` condition and action, `routing.classify_threshold`, `duplicates.threshold`, `duplicates.review_threshold` and `duplicates.source_priority`.
   - The format-2 eval numbers are recorded in `.planning/milestones/v7.0-phases/38-store-format-2-windows-and-segments/38-08-SUMMARY.md` (lines 128-130): hash 0.80 / 1.00 / 0.75 and model2vec 0.95 / 1.00 / 0.80.
6. **Open verification items.**
   - Phase 39.1 (COL-005, COL-006) scored 29/30. The one miss is probe P9, filed as #105: a Google Doc renamed to a `.txt` title. That ticket's acceptance criteria put P9 out of scope, and no COL-005 or COL-006 scenario covers Drive Doc titles, so the COL tick stands.
   - The `human_needed` items of phases 38, 39.1 and 40 are judgment-tier prohibitions and one PLAN wording deviation. The verifier found that each one holds, except P2 of phase 40, which is WR-01.
7. **No local user folders.** `git grep -E '/(Users|home)/[A-Za-z0-9._-]+/'` finds no such path in a tracked file, and `tests/test_no_local_paths.py` passes (2 passed).
8. **Cross-references.** Every requirement ID cited in the four promoted specs is defined in `openspec/specs/`, except EVAL-003 (see IN-02).

The necessity rubric (`~/.claude/gsd-core/references/necessity-review.md`) was read. It does not apply here: the scope holds only specification text and no executable guards.

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: STO-002 is ticked, but MCP queries on an openai store skip the prefix check, and no issue tracks this

**File:** `openspec/changes/archive/2026-12-15-add-collections-and-hybrid-search/tasks.md:6`. The requirement is at `openspec/specs/store/spec.md:41`.
**Issue:** The box ticks STO-002. The now-canonical STO-002 says: "a query on an `openai` store SHALL refuse when the configured `embed` role's model or prefixes differ from the store's."
- The MCP query path does not meet the prefix part. `make_query_embedder` in `src/mnv/mcp_query.py:176-177` calls `load_openai_store_embedder(name, str(dimension), role)` with no `prefixes` argument.
- Because of that, the check at `src/mnv/semantic.py:84-87` (`check_openai_prefixes`) is skipped. `src/mnv/mcp_embed_worker.py:23` makes the same call.
- An MCP `embed(text)` query on an openai store whose configured `query_prefix` differs from the stored one is therefore sent to the provider instead of being refused.
- The milestone audit (`.planning/milestones/v7.0-MILESTONE-AUDIT.md:15`) records this gap and says "No issue tracks it yet."
- Phase 40 verification P2 (`.planning/milestones/v7.0-phases/40-keyword-and-hybrid-search/40-VERIFICATION.md:44`) asked to "Confirm that the follow-up ticket exists before the milestone closes".
- The STO-002 tick came from an orchestrator decision (`.planning/STATE.md:176`), not from a met requirement. The closeout therefore ticks a box, and archives a canonical SHALL, that the code does not meet, and leaves nothing to track the gap.

This is not a requirement-text problem. Do not change STO-002.
**Fix:** Before this closeout merges, file a follow-up ticket: "MCP query paths refuse an openai store whose prefixes differ from the embed role (STO-002)". Cite it in the audit's tech-debt item and in the STATE.md Deferred Items entry, in place of "No issue tracks it yet". The code change itself belongs to that ticket, not to this one:
```python
# src/mnv/mcp_query.py, make_query_embedder: pass the stored prefixes, as mnv find does
info = dict(conn.execute("SELECT key, value FROM store_info").fetchall())
load_openai_store_embedder(name, str(dimension), role, prefixes=info)
```
Another acceptable route: a person explicitly records that STO-002 is only partly met for MCP, for example a note under the tick that names the follow-up ticket.

## Info

### IN-01: The hand-written Purpose of the collections spec overstates routing

**File:** `openspec/specs/collections/spec.md:4`
**Issue:** The Purpose line says "Route each meeting to one collection, ...". COL-001 and COL-003 say that a file can also be held or excluded, so it goes to no collection. A reader of the Purpose alone could think every meeting ends up in a collection. This line is the only part of `openspec/specs/` not written by `openspec archive`. It is overview text, not requirement text, so the AGENTS.md rule is not broken. The wording is still slightly inaccurate.
**Fix:** Optional wording, if a person wants it exact: `Route each meeting to at most one collection, link duplicate recordings, and keep one store per collection.` This is a judgment call, and it does not block the closeout.

### IN-02: SEM-005 cites EVAL-003, which no canonical spec defines yet

**File:** `openspec/specs/semantic-search/spec.md:104`
**Issue:** SEM-005 says "so a person can cite utterance positions in gold files (EVAL-003)". EVAL-003 is defined only in the active change `openspec/changes/add-answers-and-evals/specs/eval/spec.md:19`. It is not in `openspec/specs/`. The promoted text matches the archived delta word for word, so the promotion is faithful. Until milestone 9 is archived, the canonical specs hold a forward reference with nothing behind it.
**Fix:** Do not change it in this ticket, because requirement text is frozen. The reference resolves when `add-answers-and-evals` is archived. If a person wants the canonical specs to be self-contained before then, that is a separate requirements ticket.

---

_Reviewed: 2026-12-14T21:43:24Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
