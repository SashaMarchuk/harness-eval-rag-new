---
phase: 34-command-provider-classify-and-judge
verified: 2026-12-10T22:30:53Z
status: passed
score: 5/5 phase verification checks passed, all ten OpenSpec scenarios verified
re_verification:
  previous_status: passed
  previous_score: 5/5 latest ticket acceptance criteria verified
  gaps_closed: ["Marked successor discovered when its parent exits during inspection"]
  gaps_remaining: []
  regressions: []
covered_files: [
    ".planning/phases/34-command-provider-classify-and-judge/34-01-PLAN.md",
    ".planning/phases/34-command-provider-classify-and-judge/34-01-SUMMARY.md",
    ".planning/phases/34-command-provider-classify-and-judge/34-02-PLAN.md",
    ".planning/phases/34-command-provider-classify-and-judge/34-02-SUMMARY.md",
    ".planning/phases/34-command-provider-classify-and-judge/34-03-PLAN.md",
    ".planning/phases/34-command-provider-classify-and-judge/34-03-SUMMARY.md",
    ".planning/phases/34-command-provider-classify-and-judge/34-04-PLAN.md",
    ".planning/phases/34-command-provider-classify-and-judge/34-04-SUMMARY.md",
    "README.md",
    "pyproject.toml",
    "src/mnv/command_cleanup.py",
    "src/mnv/command_provider.py",
    "src/mnv/config.py",
    "src/mnv/provider_json.py",
    "src/mnv/role_chat.py",
    "src/mnv/role_contracts.py",
    "tests/test_cli_config.py",
    "tests/test_command_provider.py",
    "tests/test_config_docs.py",
    "tests/test_console_script.py",
    "tests/test_role_contracts.py",
    "uv.lock"
  ]
covered_digest: "v4:sha256:c5155f0882bcee467737f2fbcee1156d53556c1d010077b7fdf7f1af63c117b0"
behavior_unverified: 0
overrides_applied: 0
human_verification: []
---

# Phase 34 verification

The GSD verifier exercised the reviewed worktree at `f0644279068f85953cabcc44218e8f00e5650183`. Its implementation and tests match the published PR head `31320028e1b43ddd227be5874d18fa1a55ece359`. [Group 3 checklist](../../../openspec/changes/add-providers-and-readers/tasks.md) · [Provider scenarios](../../../openspec/changes/add-providers-and-readers/specs/providers/spec.md)

## Ticket 75 acceptance checks

| Check from the latest brief | Finding | Evidence |
| --- | --- | --- |
| UTF-8 correction on both reply sources | Verified | All four fake-command cases captured the original prompt and a single correction naming UTF-8. |
| Retry result and next item | Verified | Both sources recovered on valid second replies. Two invalid replies failed that item and the next request succeeded with a fresh prompt. |
| Timeout ordering, unrelated processes and 1 ms recovery | Verified | In four subprocess layouts the queued command acquired the exclusive database lock with zero wait. An unrelated orphan remained alive. A 1 ms timeout was followed by two successful calls. The deterministic successor test also confirmed selective cleanup during a worker handoff. |
| Documented ownership limit | Verified | README’s “Timeout cleanup for command launchers” explains how to propagate `MNV_COMMAND_INVOCATION_ID` and when work can survive slot reuse. `test_command_launcher_readme_documents_timeout_ownership` passed. |
| Green UTF-8 tests and candidate available on PR #84 | Verified | All four local UTF-8 cases passed. Linux CI passed on the open PR at `3132002`, including the marked-successor repair. |

## UTF-8 repair

The offline fake command ran through the configured `answer` role and recorded its actual stdin. On a successful exit, both sources return bytes to the same strict UTF-8 decoder in `provider_json._validate`. The per-call validation loop appends `Correct the previous JSON reply (reply could not be decoded as UTF-8).` to the original messages on the second attempt.

| Source | Second reply | Observed result |
| --- | --- | --- |
| stdout | Valid JSON | Two invocations. One correction preserved the original item and the caller received `{"summary":"Recovered"}`. |
| Designated file | Valid JSON | Two invocations. The same correction and result came from a file containing invalid bytes on the first attempt. |
| stdout | Invalid UTF-8 | Two invocations raised an item-level provider error. The third invocation contained only the next item's prompt and returned valid JSON. |
| Designated file | Invalid UTF-8 | The second invalid file exhausted the single correction. A third invocation with the next item's fresh prompt succeeded. |

The focused command and documentation selection passed all 27 selected cases, including all four UTF-8 cases.

## Timeout cleanup

`test_cleanup_follows_marked_successor_before_confirming_exit` used a controlled process table. The parent disappeared during inspection and two new PIDs appeared. The cleanup function killed the successor carrying the current marker, left the other PID alive and confirmed completion. In production, an empty scan now triggers another PID snapshot. The provider releases the slot only after `stop_command` confirms cleanup. The four SQLite-lock subprocess cases below exercise that slot ordering using the configured chat role.

`test_short_timeout_releases_slot_for_later_calls` observed a 1 ms execution timeout on a childless command, followed by two successful calls with the same role, argv and one-slot limit. The later calls used a one-second execution timeout. `test_cleanup_confirms_reaped_launcher_at_deadline` moved a controlled clock to the two-second cleanup deadline and verified that a zero-budget wait followed by confirmed termination returned success.

The POSIX test ran a launcher whose worker held an exclusive SQLite lock. The first request raised `answer command: timed out`, and the queued request on the same single slot acquired the lock with zero database wait. This passed for an inherited group, a separate session and a reparented worker still in the launcher's group. A fourth layout put the reparented worker in its own session with the invocation marker intact. The queued command also acquired the lock immediately there. A separate test confirmed that an unrelated orphan session survived cleanup and the next request acquired the slot.

Nine simulated Windows cases checked direct launcher termination, bounded waits and preservation of the original timeout. Confirmed cleanup and recovery from a transient inspection error allowed the next request to run. Unconfirmed cleanup kept the slot unavailable.

## Acceptance evidence

| Requirement and scenario | Result | Executed evidence |
| --- | --- | --- |
| CFG-007 · A fake command | Verified | `test_configured_summarize_writes_prompt_and_reads_output_file` captured ordered messages on stdin, read the schema file, and returned the summary from the output file despite unrelated stdout. |
| CFG-007 · A wrapped reply | Verified | The command case of `test_classify_keeps_delimiter_like_text_inside_block` returned 0.4 from the stdout member `structured_output`. `test_wrapped_reply_preserves_exact_numbers` also exercised nested extraction. |
| CFG-007 · A failing command | Verified | `test_command_failure_reports_safe_stderr_tail` checked code 3, the final diagnostic `boom`, and a maximum of 20 stderr lines. The subsequent invocation succeeded. |
| CFG-007 · No shell | Verified | `test_command_argv_reaches_child_without_shell` checked literal argument equality in the child and the absence of the marker file in its working directory. |
| CFG-007 · Not for embeddings | Verified | `test_config_check_rejects_command_embedder` checked exit code 1 and exactly one error line, `mnv: error: models.embed does not accept command`, with and without command options. |
| CFG-007 · Documented CLI agents | Verified | `test_codex_command_readme_example` and `test_claude_command_readme_example` loaded both README YAML blocks and compared the complete argv arrays, installation instructions and Claude output field. The Codex example uses `exec --output-schema {schema_file} -o {out_file} -`. Claude uses `-p --output-format json --json-schema {schema}`. |
| CFG-008 · Classify through a command | Verified | `test_classify_billing_loads_config` received 0.8, found the billing question before the delimiter, and recovered the exact refund passage from the data block. It checked the data instruction and numeric schema. |
| CFG-008 · Out of range | Verified | `test_classify_corrects_once_then_fails_only_one_item` exercised 1.7 on both adapters. Two invalid responses raised a provider error for that item. Valid endpoint values 0 and 1 succeeded. |
| CFG-009 · A verdict | Verified | `test_judge_uses_versioned_rubric_and_keeps_texts_ordered` returned verdict 1 and reason `stated at 00:01:02`. It checked the exact version-1 wording for each rubric, the statement, and the ordering and boundaries of the texts. |
| CFG-009 · A bad verdict | Verified | `test_judge_corrects_once_then_fails_only_one_item` counted two calls for 0.7 followed by 0.5. Repeated 0.7 raised an item-level error after one correction. The next item succeeded with verdict 0. |

## Execution and wiring

| Current checkout command | Result |
| --- | --- |
| `uv run --offline pytest -q` | 1,099 passed, 4 model cases deselected (106.81 s). |
| `HF_HUB_OFFLINE=1 uv run --offline pytest -q -m model` | 4 cached-model cases passed, 1,099 deselected (2.25 s). |
| `HF_HUB_OFFLINE=1 uv run --offline pytest -q tests/test_command_provider.py tests/test_config_docs.py -k 'utf8 or timeout or cleanup or unrelated or ownership or command_failure_reports_safe_stderr_tail'` | 27 passed, 39 deselected (15.99 s). |
| `uv run --offline ruff check .` | All checks passed. |

The focused run used offline fake commands and subprocess doubles. The full suite also exercised the configured HTTP adapter through an in-memory transport.

| Plans | Additional evidence |
| --- | --- |
| 34-01 | `config.py` requires an argv array. `role_chat.chat_role_json` dispatches all four chat roles to `CommandProvider.request` or `chat_json`. Both use `validated_json_reply`, which extracts the configured dotted field before validating and permits one correction. The dispatch, wrapper, placeholder and correction tests observed both adapters and per-item recovery. |
| 34-02 | The README configuration tests observed defaults of 600 seconds and one slot. `test_command_concurrency_across_callers` exercised one and two concurrent slots. Timeout and error tests exercised slot release and temporary file cleanup. The CLI config tests reached embed rejection through the CLI entry point. |
| 34-03 | Public `classify` and `judge` in `role_contracts.py` pass the delimited input and the role-specific schema into `chat_role_json`. The role tests observed the data reaching each adapter. Invalid rubric names, empty text sequences and non-string reasons were rejected. |
| 34-04 | The documentation tests parsed README examples with the real loader. `test_readme_meeting_text_privacy_covers_every_role` verified that the privacy section names all five roles and explains local-server configuration. The section also explains that a CLI may send text to its model service. |

GSD's artifact query passed all seven plan entries. Its key-link query detected the README link and missed six Python links. Inspection of imports and calls, plus the runtime checks above, confirmed all six paths. The acceptance tests compared independently supplied replies and child-observed inputs. All selected tests ran, and the changed sources contained no unresolved debt markers.

## Decision coverage

No CONTEXT.md - nothing to check.

## PR head and remaining checks

`gh pr view 84` and `gh run view 48662494874` showed an open PR and successful Linux Ruff and pytest checks for `31320028e1b43ddd227be5874d18fa1a55ece359`. The media check also passed. `git diff --name-only 3132002..f064427` listed only `34-REVIEW.md`. [PR #84](https://github.com/SashaMarchuk/harness-eval-rag-new/pull/84) · [Linux CI run](https://github.com/SashaMarchuk/harness-eval-rag-new/actions/runs/48662494874)

The engine's post-step independent behavioral validator and owner review remain pending. If the engine advances the PR head, it must also confirm Linux CI for that new SHA before owner handoff. [Owner decision](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/75#issuecomment-7601676167)

## Advisory

The local subprocess tests ran on macOS. Windows-specific checks used subprocess doubles. The owner accepted the documented case of a detached, reparented worker whose environment replacement removes evidence of ownership. Ticket #88 tracks broader containment.
