---
phase: 42-enrichment
plan: "05"
status: complete
completed: 2026-12-25
requirements-completed: [ENR-002]
key-files:
  modified: [src/mnv/enrich.py, tests/test_enrich_publication.py, tests/test_enrich_cache.py]
---

# Segment language validation

The small word lists had no entry for either reported title. The shared validator now consults the bundled large lists when the small lists provide no evidence. It caches recent scores to limit retained memory. Words with no lexical evidence still use the existing language detector.

## Execution evidence

Before the fix, the fixture CLI stored both foreign titles and reused each without another call. Three live regression cases and four cache cases failed on the original code. The remaining controls passed. Commit `9eedc89` adds the regression coverage. Commit `518cb12` changes the shared validator.

After the fix, a foreign field followed by a valid correction took three calls through publication. Two invalid replies consumed two calls and preserved the prior notes and cache. Replacing an invalid cached segment took one call when its meeting summary was already cached. A second run took zero calls. The short English title Status took two calls through first publication and zero on replay.

| Offline check | Result |
| --- | --- |
| Focused publication and cache CLI regressions | 14 passed |
| `uv run pytest -q tests/test_enrich*.py` | 102 passed |
| `uv run pytest` | 2239 passed, 5 model tests deselected |
| `uv run ruff check .` | Passed |
