---
phase: 75
slug: markdown-transcripts
status: draft
nyquist_compliant: false
wave_0_complete: false
---

# Phase 75 — Validation

Use synthetic files and the hash embedder. Run focused tests after each task. Record execution results against the linked scenarios in openspec/changes/first-answer-in-minutes/specs/sources/spec.md.

| Coverage | Evidence |
| --- | --- |
| SRC-010, Front matter and speakers | Read fixture and compare title, date, ordered utterances and speaker names |
| SRC-010, No front matter | Compare fallback metadata and paragraph boundaries |
| SRC-002, Other files | Capture two fresh sync reports and check both direct rejection cases |
| D4 | Review README and shared rows against the merged baseline |

Run `uv run --offline pytest`, `uv run --offline ruff check .` and `openspec validate --all --strict` before sign-off. Retain the existing cross-language ranking expected failure.
