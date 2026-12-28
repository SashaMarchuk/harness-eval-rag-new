# Phase 90 — Public QMSum benchmark

Both decisions affect the baseline and weekly comparison.

- **Query selection.** Which splits count? QLT-003 (public benchmark) identifies the query type. The ticket delegates revision and checksum selection in comment 2. Neither that comment nor the working brief in comment 3 chooses between all splits and the held-out test split.
- **Search scope.** Should each query search all selected meetings or only its source meeting? EVAL-003 (retrieval metrics) defines how to score hits. In `src/mnv/retrieval_eval.py`, the search uses the configured stores. A single meeting per store gives the search the meeting identity in advance.

Design D4 and BEN-001 (synthetic benchmark) describe separate datasets. The README retrieval example uses one store for its own data. These sources leave both choices open.
