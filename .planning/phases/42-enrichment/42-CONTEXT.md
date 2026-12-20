# Phase 42 — Enrichment

Ready for planning · 2026-12-20

<domain>

Ticket 114 covers task group 1 of `add-enrichment-and-access` (ENR-001 through ENR-005). Its fixture scope is in `tasks.md`, group 1.

</domain>

<decisions>

All three decisions come from SashaMarchuk’s recorded answer in ticket 114, comment 5. The IDs below identify the OpenSpec provisions each answer clarifies.

1. **Publication after a segment fails** (ENR-001, ENR-002, ENR-004, CFG-006, COL-006). Publish a meeting atomically. If a segment still fails after the validation retry, report it and skip that meeting’s summary. Readers retain the previous published meeting, or the unenriched version on a first run. Continue with later meetings and exit 1. Validated results from the unpublished meeting may be cached for reuse. An invalid reply never enters the cache. An ENR-004 item rejection is local to the item: count each rejection and keep its valid siblings.
2. **Admission, retries and exit status** (ENR-001, ENR-005, CFG-004, CFG-006). Admit meetings in order using the estimate for uncached work. A cache hit costs zero calls and tokens of its own. If a summary call is needed, its input estimate still covers every segment. Charge one call and its input tokens for each summarize attempt, including retries. Check both caps before each attempt. If the next meeting or attempt would exceed either cap, name the cap and stop there. Completed meetings remain published, the current meeting stays intact, and later smaller meetings wait for the next run. A configured cap alone exits 0. An earlier meeting failure takes precedence and exits 1. A final HTTP 429, HTTP 402 or command exit 75 stops the run with exit 1.
3. **Command model identity** (ENR-005, CFG-007). Use the configured argv before placeholder expansion. Temporary schema and output paths therefore do not affect identity. Operators signal a model change by changing a model argument or versioning their wrapper path. The operator documentation should show one example, such as changing the wrapper from `summarize-v1` to `summarize-v2` while keeping its arguments. This uses the existing configuration and requires no model probe.

</decisions>

<canonical_refs>
- openspec/changes/add-enrichment-and-access/proposal.md
- openspec/changes/add-enrichment-and-access/design.md
- openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md
- openspec/changes/add-enrichment-and-access/tasks.md
- openspec/specs/providers/spec.md
- openspec/specs/collections/spec.md
</canonical_refs>

<code_context>

`src/mnv/build.py` publishes collection stores via `os.replace`. `src/mnv/config.py` holds the configured command arguments, and `src/mnv/command_provider.py` expands placeholders for individual invocations.

</code_context>
