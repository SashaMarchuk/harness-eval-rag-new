# Phase 73 — Short help

## Sources

- openspec/changes/first-answer-in-minutes/proposal.md
- openspec/changes/first-answer-in-minutes/design.md
- openspec/changes/first-answer-in-minutes/specs/onboarding/spec.md (ONB-004 and ONB-003)
- openspec/changes/first-answer-in-minutes/tasks.md (group 4)

## Local findings

The root parser in src/mnv/cli.py builds one registry with register_admin_commands from src/mnv/admin_cli.py. Its choices include admin commands. Use this registry for full output. Limit filtering to root presentation, including the usage metavar. Preserve nested parsers and dispatch.

The current checkout lacks demo and doctor registrations. Use display metadata for those two names until the other lanes register them. Check the merged registry independently.

The parser handles usage failures through _UsageError and a diagnostic path that prints usage. Handle help errors separately with a fixed message. Resolve successful help before loading configuration. See tests/test_cli_answer.py for the existing SystemExit pattern.
