# Phase 84 UI review

WebKit displayed the search form and both meeting pages at 900 × 670. The local app used synthetic notes, a fake translator and hash embeddings. The phase has no UI design contract.

I submitted a Spanish question with the Search button. The results showed the original question, its English translation and links to both collections. The first link highlighted the cited utterance and showed both versions. Back restored the results. The second link opened the budget note. The browser displayed the test markup as text.

| Area | Score | Evidence from src/mnv/web.py and the browser |
|---|---|---|
| Copywriting | 3/4 | The Search label and button are clear. The missing time appears as `--:--:--` without explanation. |
| Visuals | 4/4 | The heading leads into the form. The numbered results and highlighted target make navigation clear. |
| Color | 3/4 | Blue links and the yellow target stand out. The timestamp uses a fixed `#555` color. |
| Typography | 4/4 | Sans-serif text, bold headings and normal body text distinguish titles from transcripts. |
| Spacing | 3/4 | The page uses 1rem padding and result margins. The two languages sit on adjacent lines with little separation. |
| Experience | 3/4 | Both links and Back worked. The form uses native navigation with no custom loading indicator. The web tests passed for empty results and unavailable translation. |

**20/24.** No blockers. Optional refinements include a clearer missing-time label, more space between languages and a theme-aware timestamp color.

Local captures under `.planning/ui-reviews/209/` include `form.png`, `search.png`, `translated.png`, `back.png` and `raw.png`. The tracked search screenshot is `docs/ui-209-search.png`.
