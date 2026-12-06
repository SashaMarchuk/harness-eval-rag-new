"""PR media check (PRC-001). Stdlib only; runs in CI on pull_request events.

The requirement text lives in openspec/changes/add-web-ui/specs/contributing/spec.md.
"""

import json
import os
import re
import subprocess
import sys

# The ONE place that says which changed paths make a PR a UI PR. Edit only here.
# `**/` = any depth including none; `**` = anything; `*` = anything except `/`.
UI_PATH_GLOBS = (
    "src/mnv/templates/**",
    "src/mnv/static/**",
    "src/mnv/web.py",
    "src/mnv/web/**",
    "**/*.html",
    "**/*.css",
    "**/*.js",
)
MEDIA_EXT = r"(?:png|jpe?g|gif|webp|svg|mp4|mov|webm)"
MAX_BODY = 70_000  # bound the work: a PR body is limited to about 65k characters


def _glob_to_regex(glob: str) -> re.Pattern[str]:
    i, out = 0, []
    while i < len(glob):
        if glob.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif glob.startswith("**", i):
            out.append(".*")
            i += 2
        elif glob[i] == "*":
            out.append("[^/]*")
            i += 1
        elif glob[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(glob[i]))
            i += 1
    return re.compile("".join(out) + r"\Z", re.IGNORECASE)


_UI_RES = tuple(_glob_to_regex(g) for g in UI_PATH_GLOBS)

_MEDIA = (
    # ![alt](target)
    re.compile(r"!\[[^\]\n]{0,300}\]\(\s{0,5}<?[^)\s>]{1,2000}"),
    # <img src=...> and <video src=...>
    re.compile(r"<(?:img|video)\b[^<>]{0,2000}?\bsrc\s*=", re.IGNORECASE),
    # GitHub drag-and-drop image or video
    re.compile(r"https://github\.com/user-attachments/assets/[0-9A-Fa-f-]{8,}"),
    # legacy GitHub uploads
    re.compile(r"https://(?:private-)?user-images\.githubusercontent\.com/\S+"),
)
# Greedy scanners: capture a bare URL or a markdown link target, then check the extension
# in Python. A lazy scan followed by a required suffix is slow on hostile input.
_TARGETS = (
    re.compile(r"(https?://[^\s<>()\"']{1,2000})"),
    re.compile(r"\]\(\s{0,5}<?([^)\s>]{1,2000})"),
)
_MEDIA_PATH = re.compile(rf"\.{MEDIA_EXT}\Z", re.IGNORECASE)
_SHA = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
# Placeholders and code do not count. An unterminated fence or comment swallows the rest.
_FENCE = re.compile(
    r"^[ ]{0,3}(`{3,}|~{3,}).*?(?:^[ ]{0,3}\1[`~]*[ \t]*$|\Z)",
    re.MULTILINE | re.DOTALL,
)
_COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)
_INLINE = re.compile(r"`[^`\n]{1,500}`")
# C0, DEL and C1 control characters: never print them (workflow-command injection).
_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")


def ui_paths(paths: list[str]) -> list[str]:
    """Return the paths that match any UI glob."""
    return [p for p in paths if any(r.match(p) for r in _UI_RES)]


def has_media(body: str | None) -> bool:
    """True when the PR description holds a screenshot or a video."""
    if not body:
        return False
    text = body[:MAX_BODY].replace("\r\n", "\n")
    text = _INLINE.sub("", _COMMENT.sub("", _FENCE.sub("", text)))
    if any(p.search(text) for p in _MEDIA):
        return True
    for scanner in _TARGETS:
        for found in scanner.finditer(text):
            target = re.split(r"[?#]", found.group(1), maxsplit=1)[0]
            if _MEDIA_PATH.search(target):
                return True
    return False


def check(paths: list[str], body: str | None) -> list[str]:
    """Return problem lines. An empty list means the PR passes."""
    ui = ui_paths(paths)
    if not ui or has_media(body):
        return []
    return [
        (
            "PR media check failed (PRC-001): this PR changes UI files but its description "
            "has no screenshot or video."
        ),
        "UI files changed:",
        *[f"  - {_CONTROL.sub('?', p)}" for p in ui[:20]],
        (
            "Add a screenshot of the changed page (a short video if the change is an "
            "interaction) to the PR description. An image committed on this branch and "
            "linked from the description counts. Save the description; this check runs again."
        ),
    ]


def changed_paths(base: str, head: str, cwd: str | None = None) -> list[str]:
    """List the paths changed between base and head, using git."""
    for sha in (base, head):
        if not isinstance(sha, str) or not _SHA.fullmatch(sha):
            raise ValueError(f"not a commit SHA: {sha!r}")
    out = subprocess.run(
        ["git", "diff", "--name-only", "--no-renames", "-z", f"{base}...{head}", "--"],
        capture_output=True,
        check=True,
        cwd=cwd,
    ).stdout
    return [p.decode("utf-8", "surrogateescape") for p in out.split(b"\0") if p]


def main(env: dict[str, str] | None = None) -> int:
    env = os.environ if env is None else env
    with open(env["GITHUB_EVENT_PATH"], encoding="utf-8") as fh:
        event = json.load(fh)
    pr = event.get("pull_request")
    if pr is None:  # wrong trigger: fail loudly, never pass silently
        print("pr-media: not a pull_request event", file=sys.stderr)
        return 2
    paths = changed_paths(pr["base"]["sha"], pr["head"]["sha"])
    problems = check(paths, pr.get("body"))
    print("\n".join(problems) if problems else "pr-media: ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
