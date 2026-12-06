# Phase 15 Discussion Log (auto mode)

Human reference only; downstream agents read 15-CONTEXT.md.

**Mode:** `/gsd-discuss-phase 15 --auto`, unattended harness grill step. No AskUserQuestion. Answers come from the repository and ticket threads; questions they do not settle go to a person.

| Area | Question | Options | Outcome | Source |
|---|---|---|---|---|
| Dependencies | Pages (WEB-001, WEB-002) and APIs do not exist on this branch | wait / build minimal pages / widen ticket to WEB-002 | OPEN-1, needs a person (`[auto]` pick "wait" not adopted) | branch state, orch/ ticket list, CLAUDE.md |
| Link target | Time anchor or utterance index | time / index | Time (D-03) | WEB-003, API-001 and API-002 fields on t20/t21, brief scope |
| Collision | Two utterances with the same start second | first / all / index | First in order (D-05) | WEB-003 scenario wording, phase 07 |
| Mechanism | Fragment+CSS, server marking, or script | — | Claude's discretion within D-07 | "Claude handles technical details" |
| Tests | Browser test needed? | yes / no | No new framework (D-07) | brief, CLAUDE.md, ticket 21 comment 11 |

## Deferred
- Cross-chunk same-second collision (needs an index in results; out of scope).
