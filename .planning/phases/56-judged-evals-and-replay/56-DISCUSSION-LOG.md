# Phase 56: Judged evals and replay - Discussion Log

**Date:** 2026-12-26
**Mode:** --auto, single pass

The classification commit identifies the phase in ROADMAP.md. The ticket thread supplies the assumptions and working brief. No separate question list appeared in the checkout.

## Automatic selections

- [auto] D-01. Which baseline? Use the merged retrieval work in phase 55.
- [auto] D-02. Which fixtures? Use tests/eval/retrieval-gold.jsonl and add answer-gold.jsonl, summary-gold.jsonl and extraction-gold.jsonl alongside it.
- [auto] D-03. Which inputs? Use the existing answer pipeline and its sent context for EVAL-004 and ANS-001 (answer command). Use stored meeting notes, segments and items for EVAL-005 and EVAL-006 under ENR-002 (summaries) and ENR-003 (items). Use the judge role for evaluation, independent of ANS-004 (optional support check).
- [auto] D-04. How to handle recording? Use the existing CLI flags in src/mnv/cli.py.
- [auto] D-05. What belongs in the table? Check the existing README table against src/mnv/config.py and ANS-001, ANS-003 (reranking), ANS-004 and ANS-005 (abstention).

See 56-CONTEXT.md for the source of each selection. No unresolved product choices.
