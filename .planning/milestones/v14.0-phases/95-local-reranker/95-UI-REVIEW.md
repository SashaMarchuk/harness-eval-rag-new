# Phase 95 — Local reranker UI review

Reviewed on 2026-12-29 against the six GSD review criteria. The change affects terminal output and configuration documentation. No browser screen changed. The terminal transcript provides the interaction evidence.

| Criterion | Score | Finding |
| --- | --- | --- |
| Copywriting | 4/4 | README.md lists the modes and default. The error in src/mnv/rerank.py gives the install command. |
| Visuals | 4/4 | The terminal shows the answer first and indents its source. The error appears alone. |
| Color | 4/4 | The plain text from src/mnv/cli.py identifies errors without relying on color. |
| Typography | 4/4 | The terminal controls the font. The error prefix and command remain readable in plain text. |
| Spacing | 4/4 | The error ends with one newline. The answer, source and excerpt occupy separate lines. |
| Experience design | 4/4 | The missing dependency stops the command before the answer provider runs. The user gets one recovery action. |

Overall 24/24 for the changed terminal interaction. No fixes identified.

## Terminal evidence

With the repository sample data, hash embedder and a fixed answer provider, `mnv ask "How long was the API down?" --store index` returned the following results.

- Off mode exited 0 with empty stderr. Standard output began with `47 minutes` and cited the incident review at `00:00:04`.
- Local mode without the extra exited 1 with empty stdout. Standard error contained one line.

```text
mnv: error: local reranking requires the rerank extra. Run uv sync --extra rerank
```

The nine offline reranking checks in tests/test_cli_answer.py passed.
