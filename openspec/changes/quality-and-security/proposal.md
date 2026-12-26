# Quality at scale and security (milestone 13)

## Why
The tool reads files from many sources and serves them over HTTP and MCP, yet readers have no input limits, no reader is fuzzed, dependencies are not audited, and nothing measures behaviour beyond a few dozen meetings. Users of comparable tools report slow indexing and hangs on bulk imports.

## What changes
- Input limits for every reader, and fuzz tests that prove readers fail cleanly (SEC-001, SEC-002).
- One path check for every place that takes a path (SEC-003).
- A dependency audit in CI (SEC-004).
- A deterministic generator of synthetic meetings, measured load and size at 1,000 and 10,000 meetings, and CI floors from those measurements (QLT-001, QLT-002).
- A public benchmark from QMSum, fetched at a pinned commit and checked weekly (QLT-003).

## Impact
- Readers, the configuration table (`limits.*`), `bench/`, CI workflows, and dev dependencies (`hypothesis`, `pip-audit`).
- No change to ranking.

## Non-goals
- No new reader formats (milestone 14 or later adds only formats that fail the milestone 10 readers audit, after this fuzzing exists).
- No committed third-party data.
