# Phase 72 — Command error UI review

The branch changes terminal output and listener startup. The search page is a regression check. No phase UI specification exists.

Chrome via Playwright returned HTTP 200 at both widths. Initial views are saved for [mobile](72-search-390.png) and [desktop](72-search-1280.png). I submitted `meeting` with Enter at both widths. The page reported a missing or unreadable index and suggested `mnv index <folder>`. Interaction checked live.

| Area | Score | Evidence |
| --- | --- | --- |
| Copy | 4/4 | The invalid port message gives the range and points to command help. It matches README.md. |
| Visuals | 3/4 | The heading leads directly to the labeled search field. Native controls have minimal emphasis. |
| Color | 4/4 | Both captures show black text on white. The command error prefix works in plain text. |
| Typography | 3/4 | The page heading stands out. The smaller native button label is readable. |
| Spacing | 3/4 | The button wraps below the field on mobile with little vertical space. Desktop controls fit on one row. |
| Interaction | 4/4 | Both searches returned recovery guidance. The terminal showed one error line with the traceback only in debug mode. |

The command and listener tests passed (113 tests). No blocking findings.
