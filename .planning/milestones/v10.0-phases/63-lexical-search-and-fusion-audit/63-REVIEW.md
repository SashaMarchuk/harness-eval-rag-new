---
phase: 63-lexical-search-and-fusion-audit
reviewed: 2026-12-26T13:27:03Z
depth: standard
files_reviewed: 10
files_reviewed_list:
  - bench/candidates/lexical-fusion/bm25s.py
  - bench/candidates/lexical-fusion/convex.py
  - bench/candidates/lexical-fusion/current.py
  - bench/candidates/lexical-fusion/fts5.py
  - bench/candidates/lexical-fusion/tantivy.py
  - bench/lexical_search.py
  - bench/run.py
  - bench/test_lexical_fusion.py
  - bench/test_run.py
  - docs/audit/lexical-fusion.md
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

## Narrative Findings (AI reviewer)

The follow-up review found no open issues. The report now explains three findings from the first pass. Commit 4b41bb2 corrects the audit text.

- The decision paragraph attributed all three losses to cost. The Tantivy comparison shows a 30.16% reduction in p95 latency. All three failed the quality condition in D4. The corrected paragraph agrees with the saved comparisons.
- The report omitted a scoring difference. The pinned bm25s release doubled the score for a repeated token in a two-document probe. The reference SQL, FTS5 and Tantivy use distinct terms. The report now identifies the 36 affected inputs. The audit retains each scorer's measured behavior.
- The timing comparison omitted the effect of caching. The reference calls `find` for each query. The shared adapter loads candidates and vectors during build. The report now explains this difference in the full pipeline measurements.

The audit regression test checked the five result files, four paired comparisons and recommendation. The frozen lexical weight is zero. The report explicitly identifies the resulting dense weighting. The review found no changes to production code or project dependencies.
