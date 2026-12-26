# Phase 62 vector store audit

- bench/run.py loads PACKAGES before Adapter.build and times Adapter.query before scoring. The default set points elsewhere. Use the explicit benchmark directory. The runner counts files beneath index, so keep persistent files there and flush before measurement.
- bench/candidates/embeddings/current.py already maps hits to utterance spans. In src/mnv/find.py the vector branch supplies a score map to hits_for_store. Even a lexical-only hit needs a vector score. Request all keys and preserve the existing tie order. Check the actual stored precision before converting inputs.
- Keep the common DuckDB metadata and lexical work visible in the cost interpretation. Avoid persisting a second copy of the baseline vectors in alternatives. If unavoidable, disclose the overhead and its impact on comparability.
- Suggested local backends for execution are sqlite-vec, LanceDB and USearch. Verify releases and exact dot-product support before selection. Preserve the shared item identity across integer keys. Test duplicate scores and zero vectors. A cosine shortcut can change ranking.
- bench/compare.py prints rounded changes and undefined for zero denominators. Use the underlying ratios at decision boundaries. The runner omits ordered hits. Compare them in an untimed replay using the same adapters.

Sources are the local files above and the canonical references in 62-CONTEXT.md. Package availability and platform claims await execution.
