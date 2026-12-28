---
phase: 88-ticket-177-dependency-audit-in-ci
verified: 2026-12-28T02:58:48Z
status: passed
score: 3/3 must-haves verified
behavior_unverified: 0
overrides_applied: 0
covered_files: [
    ".github/workflows/ci.yml",
    ".planning/phases/88-ticket-177-dependency-audit-in-ci/88-01-PLAN.md",
    ".planning/phases/88-ticket-177-dependency-audit-in-ci/88-01-SUMMARY.md",
    "README.md",
    "openspec/changes/quality-and-security/specs/security/spec.md",
    "pyproject.toml",
    "security/audit-ignore.toml",
    "security/audit.py",
    "tests/test_ci_workflow.py",
    "tests/test_dependency_audit.py",
    "uv.lock"
  ]
covered_digest: "v4:sha256:a7891f45e27239f2a804eb42d6df2ef3eb599ddd39c51494f2f638614f6693bb"
---

# Phase 88 dependency audit verification

Initial verification at 2026-12-28T02:58:48Z. The roadmap and plan 88-01 map only SEC-004 (dependency audit) to this phase. The source is `openspec/changes/quality-and-security/specs/security/spec.md`. Phase 79 records ticket 204 (milestone opening). Milestone v12.0 is active.

## Observable truths

| Plan reference | Status | Evidence |
| --- | --- | --- |
| SEC-004, first check | Verified | `test_ci_audit` passed. The workflow runs the audit on pull requests and pushes to main. `test_scanner` passed all nine cases. `test_audit_policy` observed exit 1 for the fixable fixture with an empty policy and with a different ID. |
| SEC-004, second check | Verified | The same fixture returned 0 with the matching ID and reason on the final UTC date. The fixture with no fix returned 0. All four policy cases and six invalid-policy cases passed. |
| SEC-004, Ignore expires | Verified | `test_expired_ignore_names_entry` passed. With the clock fixed to January 2 and expiry January 1, the command returned 1 and printed exactly `Audit failed: Expired ignore: TEST-1` to stderr. |

## Artifacts and links

GSD `verify.artifacts` passed all five paths. The workflow uses pinned actions, read-only permissions, Python 3.11 and locked sync. It invokes `security/audit.py` without an error override. The manifest pins pip-audit 2.10.1. The script sends the temporary export to pip-audit and checks the returned names and versions against applicable pins before evaluating findings. The offline tests load the actual script and workflow. The empty policy is valid TOML.

GSD `verify.key-links` found the workflow call. Its literal search missed two indirect links. Manual inspection and runtime checks verified both. The `uv` argument list uses `export` and `--locked` to read the project lock. `Path(__file__).with_name("audit-ignore.toml")` selects the sibling policy and `tomllib.loads` parses its text. The live run read the repository policy and the tests exercised temporary policy files.

README.md lines 602–621 give the matching command, export scope, PyPI access, findings, TOML example and UTC dates. The diff from the parent of the audit implementation commit covers only audit and planning files. No ranking or translation changes, unresolved debt markers or declared shell probes appeared.

## Checks

| Command | Result |
| --- | --- |
| `uv run --locked python security/audit.py` | Exit 0. Scanned 97 packages, 0 findings, 0 blocking. |
| `uv run --locked --offline pytest -q tests/test_dependency_audit.py::<name>` | Separate runs passed for `test_audit_policy` (4), `test_expired_ignore_names_entry` (1), `test_ci_audit` (1), `test_bad_policy` (6) and `test_scanner` (9). |
| `uv run --locked --offline pytest -q` | Exit 0. 3770 passed, 5 deselected, 1 expected failure in 420.71 seconds. |
| `uv run --locked ruff check .` | Passed. |
| `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` | 26 passed, 0 failed. |
| `uv lock --check --offline` | Passed. |
| `git diff --check 5054fd6 HEAD` | Passed from the phase registration commit. |

## Review

Ticket 177 comment 7 records the operator decision. “I approve the workflow, development manifest and lock changes in dependency audit commit 68fac37, reviewed through 2393fe8.” The diff from the reviewed endpoint to the verification input contains only planning records. “The final merge still requires hosted checks and both reviews.”

No open acceptance gaps or pending human checks for this phase.
