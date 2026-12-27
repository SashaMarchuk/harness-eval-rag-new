# Phase 75 — Markdown transcripts

<canonical_refs>
openspec/changes/first-answer-in-minutes/proposal.md
openspec/changes/first-answer-in-minutes/design.md
openspec/changes/first-answer-in-minutes/specs/sources/spec.md
openspec/specs/sources/spec.md
</canonical_refs>

Group 6 maps to SRC-002 and SRC-010. The milestone opening is the only prerequisite.

- `mnv.config.DEFAULT_SUFFIXES` feeds folder and Drive filtering, uploads and store ingestion. Check `mnv.sources.accepted` and the Google export path separately.
- `parse_transcript_bytes` already handles decoding and empty transcripts. The automatic reader selection in `_choose_reader` uses a majority threshold. For Markdown, use `_speaker_line` for detection and retain physical line numbers. `_read_speaker_lines` already delegates to `_read_paragraphs` when no speaker matches.
- PyYAML is installed. Use safe loading for the leading block. Check both YAML date objects and quoted dates. Resolve missing keys through `_title_and_date` independently.
- The legacy sync example, Unicode filename case and direct file tests use Markdown as a negative input. Preserve their checks with an unsupported suffix. Keep explicit reader choices and text-only legacy paths intact.
