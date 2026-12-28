# Phase 83 — UI review

**Audited** 2026-12-29
**Baseline** Six general usability criteria. No phase UI specification.
**Screenshots** Four synthetic captures in `docs/`.
**Interaction captures** Off

## Scores

| Pillar | Score | Finding |
|---|---:|---|
| Copywriting | 3/4 | Translation status is clear. Language codes require prior knowledge. |
| Visuals | 3/4 | The cited row stands out. Both languages use the same emphasis. |
| Color | 3/4 | The target has a visible outline. Timestamp colors differ between pages. |
| Typography | 3/4 | The original lacks a language attribute. |
| Spacing | 3/4 | Long unbroken text can extend past the search column. |
| Experience design | 3/4 | Links distinguish collections internally. Their labels omit the collection. |

**Overall 18/24.** Six warnings and no blockers in source review.

## Priority fixes

1. Show the collection next to duplicate meeting titles so users can choose the right source.
2. Mark the source language on original text so screen readers can switch pronunciation.
3. Allow long strings to wrap on the search page as they do on the meeting page.

## Findings

### Copywriting

The form has a Search label and button. The empty state says “No matches found.” The question and search lines identify translation status. A reader unfamiliar with language codes may miss the meaning of “ja” or “es”. Consider readable language names alongside the codes. See `web.py:27`, `web.py:175–191` and `translation.py:111–114`.

### Visuals

The page heading and linked titles guide scanning. The meeting view highlights the target row. The source and English text share the same class and differ mainly by line break. A short English label could make the boundary clearer in a long result. See `web.py:44` and `web.py:85–96`.

### Color

Four fixed colors appear in the two style blocks. The meeting target uses a pale yellow background and dark outline. The single timestamp rule on each page uses a different gray. One shared gray would make the two views more consistent. See `web.py:44–45` and `web.py:148`.

### Typography

The pages rely on browser sizes for headings, body text and controls. The meeting page uses bold speakers and tabular times. The English span declares its language while the original inherits English from the document. Use a validated language tag for the source when available. See `web.py:45–47`, `web.py:55` and `web.py:93–95`.

### Spacing

Both pages use a 1rem horizontal inset. The search input has a maximum width of 100%. The meeting page wraps long strings anywhere. The search page lacks that rule for questions and snippets. See `web.py:35–43` and `web.py:143–150`.

### Experience design

The form handles blank input, empty results and unavailable indexes. Native navigation handles submission. The meeting link includes the collection when available, but only the title appears as link text. Two identical titles can be difficult to distinguish by keyboard navigation. See `web.py:72–82`, `web.py:156–165` and `web.py:201–228`.

## Files audited

- `src/mnv/web.py` and `src/mnv/translation.py`
- Phase 83 plans and summaries, 01 through 04
- `openspec/specs/web/spec.md` and `openspec/changes/translate-to-english/specs/translation/spec.md`

## Browser check

Playwright used headless Chromium with a loopback server, hash embeddings and recorded translations. Both screens passed.

- `docs/ui-208-search.png` shows the Spanish question, English search and both results.
- `docs/ui-208-alpha.png` and `docs/ui-208-beta.png` show the highlighted rows after clicking each team link. Both start at 00:00:01. The first opens Ada’s bilingual row and the second opens Brian’s English row.
- `docs/ui-208-fallback.png` shows the Japanese question at 375 pixels wide. The page displays ja and “not translated”. A simulated translation failure also kept the original question. English search returned both rows without horizontal overflow.
