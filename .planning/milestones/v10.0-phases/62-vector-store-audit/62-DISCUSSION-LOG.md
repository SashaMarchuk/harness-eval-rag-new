# Phase 62: Vector store audit - Discussion Log

**Date:** 2026-12-26
**Mode:** Automatic, one pass
**Areas discussed:** Exact search, multiple winners

## Exact search

| Option | Selected |
| --- | --- |
| Identical ordered hits or spans | |
| Aggregate scores alone | |
| Per-question and summary parity with exclusion checks | Yes |

The operator's store guidance resolves the classification question. BEN-003 (benchmark runner) and EVAL-003 (retrieval metrics) identify the comparison data. Averages can hide offsetting changes.

## Multiple winners

| Option | Selected |
| --- | --- |
| List winners without choosing | |
| Name one using the operator's ranking and list all winners | Yes |

The operator supplied the tie-break for design D4. BEN-005 (decision report) gives the named recommendation its downstream purpose.

## Agent discretion

Candidate selection follows ticket comment 2 and BEN-004 (area audits).

## Deferred Ideas

Replacement work stays separate.
