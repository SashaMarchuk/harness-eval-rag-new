"""PR media check (PRC-001). Stdlib only; runs in CI on pull_request events.

The requirement text lives in openspec/changes/add-web-ui/specs/contributing/spec.md.
"""

import json
import os
import re
import subprocess
import sys
from html.parser import HTMLParser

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
    return re.compile("".join(out) + r"\Z", re.IGNORECASE | re.DOTALL)


_UI_RES = tuple(_glob_to_regex(g) for g in UI_PATH_GLOBS)

_MARKDOWN_LINK = re.compile(
    r"(?<!\\)(?P<image>!)?\[[^\]\n]{0,300}\]\(\s{0,5}"
    r'(?:<(?P<angled>[^<>\n]{1,2000})>|(?P<bare>[^()<>\s]{1,2000}))'
    r"""(?:\s{1,5}(?:"[^"\n]{0,300}"|'[^'\n]{0,300}'))?\s{0,5}\)"""
)
_HTML_MEDIA = re.compile(
    r"""<(?:img|video)(?=[\s/>])(?:[^"'<>]|"[^"]{0,2000}"|'[^']{0,2000}'){0,2000}>""",
    re.IGNORECASE,
)
_BARE_URL = re.compile(
    r"""(?<![\w(='"<])https?://[^\s<>()"']{1,2000}|<https?://[^\s<>]{1,2000}>"""
)
_ATTACHMENT_URL = re.compile(
    r"https://(?:github\.com/user-attachments/assets/[0-9a-f-]{8,}"
    r"|(?:private-)?user-images\.githubusercontent\.com/[^\s]+)",
    re.IGNORECASE,
)
_MEDIA_PATH = re.compile(rf"\.{MEDIA_EXT}\Z", re.IGNORECASE)
_SHA = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
# Match ignored regions in source order so a marker inside one cannot start another.
_IGNORED = re.compile(
    r"^[ ]{0,3}(?P<fence>(?P<marker>[`~])(?P=marker){2,}+)[^\n]*\n"
    r"(?s:.*?)(?:^[ ]{0,3}(?P=fence)(?P=marker)*[ \t]*$|\Z)"
    r"|<!--(?s:.*?)(?:-->|\Z)"
    r"|(?<!`)(?P<ticks>`++)[^\n]{1,500}?(?<!`)(?P=ticks)(?!`)",
    re.MULTILINE,
)
# C0, DEL and C1 control characters: never print them (workflow-command injection).
_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")


def ui_paths(paths: list[str]) -> list[str]:
    """Return the paths that match any UI glob."""
    return [p for p in paths if any(r.match(p) for r in _UI_RES)]


class _MediaTag(HTMLParser):
    has_source = False

    def handle_starttag(self, tag, attrs):
        self.has_source = any(name == "src" and value and value.strip() for name, value in attrs)


def _is_media_target(target: str) -> bool:
    path = re.split(r"[?#]", target, maxsplit=1)[0]
    return bool(_ATTACHMENT_URL.fullmatch(path) or _MEDIA_PATH.search(path))


def has_media(body: str | None) -> bool:
    """True when the PR description holds a screenshot or a video."""
    if not body:
        return False
    text = body[:MAX_BODY].replace("\r\n", "\n")
    text = _IGNORED.sub(" ", text)
    for match in _HTML_MEDIA.finditer(text):
        tag = _MediaTag()
        tag.feed(match[0])
        if tag.has_source:
            return True
    text = _HTML_MEDIA.sub(" ", text)
    for match in _MARKDOWN_LINK.finditer(text):
        target = match["angled"] or match["bare"]
        if target.strip() and (match["image"] or _is_media_target(target)):
            return True
    return any(
        _is_media_target(match[0].rstrip(".,;:!?").strip("<>"))
        for match in _BARE_URL.finditer(text)
    )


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
