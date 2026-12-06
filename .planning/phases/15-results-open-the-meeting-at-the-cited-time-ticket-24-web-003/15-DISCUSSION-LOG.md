# Phase 15 Discussion Log (auto mode)

Human reference only; downstream agents read 15-CONTEXT.md.

**Mode:** `/gsd-discuss-phase 15 --auto`, unattended harness grill step. No AskUserQuestion. Answers come from the repository and ticket threads; questions they do not settle go to a person.

| Area | Question | Options | Outcome | Source |
|---|---|---|---|---|
| Dependencies | Pages (WEB-001, WEB-002) and APIs do not exist on this branch | wait / build minimal pages / widen ticket to WEB-002 | Answered by owner: (a) build on merged WEB-001/WEB-002/APIs, add only WEB-003 (D-08) | ticket 24 comment 6, `git merge-base --is-ancestor main HEAD` |
| Link target | Time anchor or utterance index | time / index | Time (D-03) | WEB-003, API-001 and API-002 fields on t20/t21, brief scope |
| Collision | Two utterances with the same start second | first / all / index | First in order (D-05) | WEB-003 scenario wording, phase 07 |
| Mechanism | Fragment+CSS, server marking, or script | — | Claude's discretion within D-07 | "Claude handles technical details" |
| Tests | Browser test needed? | yes / no | No new framework (D-07) | brief, CLAUDE.md, ticket 21 comment 11 |

| Anchor form | Index or time anchor per utterance | — | Anchor per utterance keyed by start seconds (D-09) | ticket 24 comment 6, D-03, `render_meeting` `data-seconds` |
| PR media | Screenshot or video? | — | Short video or screenshots of highlighted line in view (D-10) | PRC-001, ticket 24 comment 6 |

## Deferred
- Cross-chunk same-second collision (needs an index in results; out of scope).
