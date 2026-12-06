"""Tests for PRC-001: the PR media check in .github/scripts/check_pr_media.py.

The requirement text lives in openspec/changes/add-web-ui/specs/contributing/spec.md.
"""

import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / ".github" / "scripts" / "check_pr_media.py"
_spec = importlib.util.spec_from_file_location("check_pr_media", SCRIPT)
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)

UI = ["src/mnv/templates/search.html"]
IMAGE = (
    "![search page]"
    "(https://github.com/user-attachments/assets/1b2c3d4e-0000-1111-2222-333344445555)"
)


@pytest.fixture(autouse=True)
def isolated_git(monkeypatch):
    """Keep the user's git config out of the tests."""
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_AUTHOR_NAME", "t")
    monkeypatch.setenv("GIT_AUTHOR_EMAIL", "t@example.com")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "t")
    monkeypatch.setenv("GIT_COMMITTER_EMAIL", "t@example.com")


def _git(cwd, *args):
    result = subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def make_pr(root, files):
    """Create a tmp git repo with a base commit and a head commit that adds `files`."""
    repo = Path(root) / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    (repo / "keep.txt").write_text("keep\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    base = _git(repo, "rev-parse", "HEAD")
    for name, text in files.items():
        target = repo / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "head")
    return repo, base, _git(repo, "rev-parse", "HEAD")


def run_script(root, repo, event):
    """Run the script as the workflow does: a subprocess with GITHUB_EVENT_PATH."""
    event_path = Path(root) / "event.json"
    event_path.write_text(json.dumps(event), encoding="utf-8")
    env = {**os.environ, "GITHUB_EVENT_PATH": str(event_path)}
    return subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _pr(base, head, body):
    return {"pull_request": {"body": body, "base": {"sha": base}, "head": {"sha": head}}}


def test_e2e_ui_pr_without_media_fails(tmp_path):
    repo, base, head = make_pr(tmp_path, {"src/mnv/templates/search.html": "<p>hi</p>\n"})
    result = run_script(tmp_path, repo, _pr(base, head, None))
    assert result.returncode == 1
    assert "PRC-001" in result.stdout
    assert "  - src/mnv/templates/search.html" in result.stdout.splitlines()
    assert _git(repo, "status", "--porcelain") == ""


def test_e2e_ui_pr_with_screenshot_passes(tmp_path):
    repo, base, head = make_pr(tmp_path, {"src/mnv/templates/search.html": "<p>hi</p>\n"})
    result = run_script(tmp_path, repo, _pr(base, head, IMAGE))
    assert result.returncode == 0
    assert result.stdout == "pr-media: ok\n"


def test_e2e_no_ui_pr_passes_without_media(tmp_path):
    repo, base, head = make_pr(
        tmp_path, {"src/mnv/cli.py": "print('x')\n", "README.md": "# readme\n"}
    )
    result = run_script(tmp_path, repo, _pr(base, head, None))
    assert result.returncode == 0
    assert result.stdout == "pr-media: ok\n"


@pytest.mark.parametrize(
    "path",
    [
        "src/mnv/templates/search.html",
        "src/mnv/templates/a/b.txt",
        "src/mnv/static/app.js",
        "src/mnv/static/img/logo.png",
        "src/mnv/web.py",
        "src/mnv/web/routes.py",
        "index.html",
        "docs/a/b/page.HTML",
        "a/b/x.css",
        "x.js",
        "src/mnv/static/a\n/image.bin",
        "unusual\nfolder/index.html",
    ],
)
def test_ui_globs_match(path):
    assert m.ui_paths([path]) == [path]


@pytest.mark.parametrize(
    "path",
    [
        "src/mnv/search.py",
        "src/mnv/cli.py",
        "src/mnv/webx.py",
        "src/mnv/web.pyc",
        "index.html.bak",
        "x.json",
        "tests/test_x.py",
        "README.md",
        "openspec/changes/add-web-ui/specs/web/spec.md",
    ],
)
def test_ui_globs_do_not_match(path):
    assert m.ui_paths([path]) == []


@pytest.mark.parametrize(
    "body",
    [
        IMAGE,
        "![s](https://example.com/y)",
        "![s](docs/shots/search.png)",
        "https://github.com/user-attachments/assets/1b2c3d4e-0000-1111-2222-333344445555",
        "https://private-user-images.githubusercontent.com/1/abc.png?jwt=x",
        "https://user-images.githubusercontent.com/1/abc",
        '<img width="600" alt="search" src="https://example.com/a">',
        '<video src="https://example.com/a" controls></video>',
        "[shot](https://github.com/o/r/blob/br/docs/s.png?raw=true)",
        "[demo](docs/demo.MOV)",
        "see https://example.com/clip.webm for the flow",
        "Before\n\n<https://example.com/a.jpeg>\n",
        "https://github.com/user-attachments/files/123/demo.mp4",
        "[shot](<docs/shots/search page.png>)",
        "![shot](\n  docs/shots/search.png\n)",
        "The screenshot is at https://example.com/search.png.",
        '<img alt="a > b" SRC="https://example.com/screenshot">',
    ],
)
def test_media_forms_count(body):
    assert m.has_media(body) is True
    assert m.check(UI, body) == []


@pytest.mark.parametrize(
    "body",
    [
        None,
        "",
        "No screenshot",
        "see screenshot.png",
        "[page](src/mnv/templates/page.html)",
        "![alt]()",
        "https://github.com/user-attachments/files/123/log.zip",
        "https://example.com/a.png.zip",
        "![alt](shot.png",
        "[shot](shot.png",
        '<img src="">',
        '<img data-src="placeholder.png">',
        '<img alt="src=https://example.com/shot.png">',
        '<img src="/shot.png"',
        "![alt](<>)",
    ],
)
def test_empty_and_non_media_bodies_do_not_count(body):
    assert m.has_media(body) is False
    assert m.check(UI, body) != []


def test_no_ui_paths_pass_with_or_without_media():
    paths = ["src/mnv/search.py", "src/mnv/cli.py", "README.md"]
    for body in (None, "", IMAGE):
        assert m.check(paths, body) == []
    assert m.check([], None) == []


def test_ui_without_media_message_lists_files():
    paths = [*UI, "src/mnv/search.py", "src/mnv/static/app.css"]
    problems = m.check(paths, "text")
    assert "PRC-001" in problems[0]
    assert "  - src/mnv/templates/search.html" in problems
    assert "  - src/mnv/static/app.css" in problems
    assert "  - src/mnv/search.py" not in problems


@pytest.mark.parametrize("value", ["--output=x", "HEAD", "a" * 39, "A" * 40, None])
def test_changed_paths_rejects_non_sha(value):
    with pytest.raises(ValueError):
        m.changed_paths(value, "a" * 40)


@pytest.mark.parametrize(
    "body",
    [
        "![" * 30000 + "`" * 20000,
        "<img " * 14000,
        "](" * 35000,
        "](<" * 23000,
        "https://" * 9000,
        "https://a/b.png?" * 4300,
        "<!--" * 17000,
        "````\n" + "```\n" * 17000,
        "`" * 70000,
    ],
    ids=["image", "img", "link", "link-angle", "url", "url-query", "comment", "fence", "backtick"],
)
def test_stress_hostile_body_is_fast(body):
    start = time.perf_counter()
    m.has_media(body)
    assert time.perf_counter() - start < 2.0


# Expansion: tricky and hostile PRs.


@pytest.mark.parametrize(
    "body",
    [
        "<!-- ![alt](x.png) -->",
        "<!--\nDrop an image\n![alt](x.png)\n-->",
        "text <!-- ![alt](x.png) never closed",
        "```\n![alt](x.png)\n```",
        "~~~md\n<img src=x.png>\n~~~",
        "``` \n![alt](x.png)",
        "use `![alt](x.png)` in markdown",
        "use `` code ` ![alt](x.png) `` in markdown",
        "!`code`[alt](extensionless)",
        "````\n![alt](x.png)\n````~\n![alt](y.png)",
    ],
)
def test_media_in_comment_or_code_does_not_count(body):
    assert m.has_media(body) is False


@pytest.mark.parametrize(
    "body",
    [
        "<!-- note -->\n" + IMAGE,
        "```\ncode\n```\n" + IMAGE,
        "```\r\ncode\r\n```\r\n" + IMAGE + "\r\n",
        "`code` and " + IMAGE,
        "<!-- note\n```\n-->\n" + IMAGE,
        "```\n<!--\n```\n" + IMAGE,
        "~~~\ncode\n~~~~\n" + IMAGE,
    ],
)
def test_media_after_comment_or_code_counts(body):
    assert m.has_media(body) is True


def test_rename_out_of_ui_reports_old_and_new_path(tmp_path):
    page = "src/mnv/templates/a.html"
    repo, _, base = make_pr(tmp_path, {page: "<html>" + "x" * 200 + "</html>\n"})
    _git(repo, "mv", page, "src/mnv/old.txt")
    _git(repo, "commit", "-q", "-m", "move")
    head = _git(repo, "rev-parse", "HEAD")
    assert sorted(m.changed_paths(base, head, cwd=repo)) == ["src/mnv/old.txt", page]


def test_delete_of_ui_file_counts(tmp_path):
    repo, _, base = make_pr(tmp_path, {"src/mnv/static/app.css": "body {}\n"})
    _git(repo, "rm", "-q", "src/mnv/static/app.css")
    _git(repo, "commit", "-q", "-m", "delete")
    head = _git(repo, "rev-parse", "HEAD")
    paths = m.changed_paths(base, head, cwd=repo)
    assert paths == ["src/mnv/static/app.css"]
    assert m.check(paths, None) != []


def test_main_rejects_non_pull_request_event(tmp_path, capsys):
    path = tmp_path / "event.json"
    path.write_text(json.dumps({"push": {}}), encoding="utf-8")
    assert m.main({"GITHUB_EVENT_PATH": str(path)}) == 2
    assert "not a pull_request event" in capsys.readouterr().err


def test_file_names_cannot_inject_workflow_commands():
    problems = m.check(["a\n::error::spoofed.html", "b\x1b[31m.css"], None)
    lines = "\n".join(problems).splitlines()
    assert not any(line.startswith("::") for line in lines)
    assert "  - a?::error::spoofed.html" in lines
    assert "  - b?[31m.css" in lines
