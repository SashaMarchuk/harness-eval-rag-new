# Phase 82 UI review

Ticket 252 changes terminal output. The branch diff contains no browser screen changes. The review used source inspection and five offline checks with synthetic input.

| Area | Score | Finding |
| --- | --- | --- |
| Copywriting | 3/4 | The lead's wording uses “left” without naming the current group. See src/mnv/translation.py:162. |
| Visuals | 4/4 | The completed count comes first. The summary groups counts by outcome. See src/mnv/translation.py:162,249–253. |
| Color | 4/4 | Plain text keeps the counts readable in redirected output. See src/mnv/translation.py:162–163. |
| Typography | 4/4 | Summary labels use lowercase and counts use decimal digits. See src/mnv/translation.py:249–253. |
| Spacing | 4/4 | Commas and spaces separate fields consistently. See src/mnv/translation.py:162,249–253. |
| Experience | 4/4 | Progress goes to stderr and the summary goes to stdout. See src/mnv/translation.py:163 and src/mnv/cli.py:314. |

The terminal review scored 23/24. No blockers surfaced.

The restart check matched the lead's example under TRN-007 (resumable translation).

```text
Translated 100 utterances, 20 left, 0 files left
```

The summary check matched the expected output under TRN-003 (English ingest).

```text
translations failed: 1, unsupported: 1 (ja: 1), too short: 2
```

The checks also covered progress across groups, repeated cached utterances and warning isolation. See tests/test_translation_groups.py and tests/test_translation_ingest.py.
