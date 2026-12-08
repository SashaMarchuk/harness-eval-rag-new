"""Shape tests for the PRC-001 enforcement files.

The files are read as plain text with the standard library, so the tests need no YAML
parser. The requirement text lives in
openspec/specs/contributing/spec.md.
"""

import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "pr-media.yml"
SCRIPT = ROOT / ".github" / "scripts" / "check_pr_media.py"
TEMPLATE = ROOT / ".github" / "pull_request_template.md"
CLAUDE_MD = ROOT / "AGENTS.md"  # the rules file; CLAUDE.md imports it
RUN_LINE = "run: python3 .github/scripts/check_pr_media.py"

_spec = importlib.util.spec_from_file_location("check_pr_media", SCRIPT)
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)


def _text() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def _top_block(text: str, key: str) -> list[str]:
    """Return the lines under a top-level key, up to the next column-0 line."""
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line == f"{key}:"), None)
    assert start is not None, f"no top-level {key}: block"
    block = []
    for line in lines[start + 1 :]:
        if line and not line[0].isspace():
            break
        block.append(line)
    return block


def _run_lines(text: str) -> list[str]:
    return [line for line in text.splitlines() if re.match(r"^\s*(-\s+)?run:", line)]


def test_workflow_triggers_only_on_pull_request_edits_and_pushes():
    on_block = _top_block(_text(), "on")
    keys = [x.group(1) for line in on_block if (x := re.match(r"^  ([A-Za-z_]+):", line))]
    assert keys == ["pull_request"], f"on: must have exactly pull_request: {keys}"
    lines = [line.strip() for line in on_block if line.strip()]
    assert lines == [
        "pull_request:",
        "types: [opened, edited, synchronize, reopened]",
    ]


def test_workflow_token_is_read_only():
    text = _text()
    lines = text.splitlines()
    assert [line for line in lines if line.lstrip().startswith("permissions:")] == [
        "permissions:"
    ], "exactly one permissions: key, at column 0, is allowed"
    entries = [line.strip() for line in _top_block(text, "permissions") if line.strip()]
    assert entries == ["contents: read"], f"permissions must be only contents: read: {entries}"
    assert not re.search(r":[ \t]*write[ \t]*$", text, re.MULTILINE), "no write value is allowed"

    checkout = next(i for i, line in enumerate(lines) if "uses: actions/checkout@" in line)
    step = []
    for line in lines[checkout + 1 :]:
        if re.match(r"^\s*-\s", line):
            break
        step.append(line.strip())
    assert "persist-credentials: false" in step, "checkout must set persist-credentials: false"
    assert "fetch-depth: 0" in step, "checkout must fetch the full history"


def test_workflow_uses_one_pinned_checkout():
    uses = [
        x.group(1).split("#", 1)[0].strip()
        for x in re.finditer(r"^\s*(?:-\s+)?uses:\s*(.+)$", _text(), re.MULTILINE)
    ]
    assert len(uses) == 1, f"exactly one action is allowed: {uses}"
    name, _, ref = uses[0].partition("@")
    assert name == "actions/checkout"
    assert re.fullmatch(r"[0-9a-f]{40}", ref), f"{uses[0]!r} must be pinned by a commit SHA"


def test_workflow_runs_the_check_script_safely():
    text = _text()
    assert [line.strip() for line in _run_lines(text)] == [RUN_LINE]
    assert SCRIPT.is_file()
    for line in _run_lines(text):
        assert "${{" not in line, f"expression in a run line: {line!r}"
        assert "||" not in line, f"shell OR fallback hides a failure: {line!r}"
    assert not re.search(r"^\s*(-\s+)?continue-on-error:", text, re.MULTILINE)
    assert not re.search(r"^\s*(-\s+)?if:", text, re.MULTILINE)
    assert "pull_request_target" not in text
    for key in ("paths", "paths-ignore", "branches", "branches-ignore"):
        assert not re.search(rf"^\s+{key}:", text, re.MULTILINE), f"{key} filter is not allowed"


def test_workflow_cancels_stale_runs_of_the_same_pr():
    block = [line.strip() for line in _top_block(_text(), "concurrency") if line.strip()]
    assert block == [
        "group: pr-media-${{ github.event.pull_request.number }}",
        "cancel-in-progress: true",
    ]


def test_workflow_does_not_repeat_the_ui_path_list():
    text = _text()
    for glob in m.UI_PATH_GLOBS:
        assert glob not in text, f"UI glob {glob!r} must live only in the script"
    assert "*.html" not in text


def test_template_has_screenshots_section():
    lines = TEMPLATE.read_text(encoding="utf-8").splitlines()
    assert "## Screenshots / video" in lines


def test_unedited_template_fails_ui_pr_and_passes_no_ui_pr():
    template = TEMPLATE.read_text(encoding="utf-8")
    assert m.check(["src/mnv/templates/search.html"], template) != []
    assert m.check(["src/mnv/cli.py"], template) == []


def test_claude_md_has_the_pr_media_rule():
    text = CLAUDE_MD.read_text(encoding="utf-8")
    rules = text.split("## Rules\n", 1)[1].split("\n## ", 1)[0]
    lines = [line for line in rules.splitlines() if "PRC-001" in line]
    assert len(lines) == 1, f"exactly one rule line must cite PRC-001: {lines}"
    line = lines[0]
    assert line.startswith("- ")
    assert "screenshot" in line
    assert "video" in line
    assert "openspec/changes/" not in line
