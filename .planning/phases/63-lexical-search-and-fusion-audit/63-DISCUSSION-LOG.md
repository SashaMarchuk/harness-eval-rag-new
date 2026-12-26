# Phase 63: Lexical search and fusion audit - Discussion Log

**Date:** 2026-12-26
**Mode:** gsd-discuss-phase 63 --auto

## Tuning

The operator preferred the older retrieval set over a holdout or grouped cross-validation. The runner already supports that corpus. The operator excluded tuning on the evaluation labels.

The discussion selected mean recall@5 over reciprocal rank because D4 uses recall@5 for the decision. See BEN-001, BEN-003, BEN-004 and EVAL-003. The grid is an implementation detail for planning.

## Multiple qualifiers

The operator settled quality versus cost priority and ties after classification. Apply the stated ordering after D4 eligibility. See BEN-003, BEN-004 and the accepted update to ticket 157.
