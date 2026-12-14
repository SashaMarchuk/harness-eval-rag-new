# Phase 38: Store format 2, windows and segments - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-14
**Phase:** 38-store-format-2-windows-and-segments
**Areas discussed:** Layer settings, Utterance source line
**Mode:** `--auto` (unattended harness run, ticket #98); each choice is the option the sources support.

---

## Layer settings

| Option | Description | Selected |
|--------|-------------|----------|
| Configuration keys now | Add `layers.*` to the loader, README rows and test_config_docs.py in phase 38 | ✓ |
| Constants until phase 40 | Use fixed defaults; `layers:` stays an unknown key until group 3 | |

**Choice:** [auto] Configuration keys now.
**Notes:** LAY-004 and LAY-006 name the settings; CFG-001 defines how settings are read; the README test forces rows with the loader.

---

## Utterance source line

| Option | Description | Selected |
|--------|-------------|----------|
| Physical line, NULL for JSON | 1-based line in the decoded file; nullable column | ✓ |
| Physical line, segment index for JSON | NOT NULL for every reader | |
| Position or other index | Not a file line | |

**Choice:** [auto] Physical line, NULL for JSON.
**Notes:** Matches SRC-009 and ING-001 line numbers; nothing reads the column in this milestone.

---

## Claude's Discretion
- Column types, the per-type document length table, value validation, module layout.

## Deferred Ideas
None.
