"""No tracked file names a local user folder.

Planning tools can write absolute include paths such as /Users/<name>/.codex/... into plans.
In a public repository that leaks the author's user name, so such paths must be written
relative to the home folder (~/.codex/...) instead.
"""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCAL_PATH = re.compile(r"/(?:Users|home)/(?!<)[A-Za-z0-9._-]+/")


def find_local_paths(text: str) -> list[str]:
    return LOCAL_PATH.findall(text)


def test_pattern_finds_user_folders():
    # Built from pieces, so this file itself holds no such path for the scan below.
    users, home = "/" + "Users" + "/alice/", "/" + "home" + "/bob/"
    assert find_local_paths("@" + users + ".codex/gsd-core/workflows/x.md")
    assert find_local_paths("see " + home + "project/file.py")
    assert not find_local_paths("@~/.codex/gsd-core/workflows/x.md")
    assert not find_local_paths("/Users/<user>/ is a placeholder")


def test_no_tracked_file_names_a_local_user_folder():
    files = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, check=True, capture_output=True
    ).stdout.split(b"\0")
    hits = []
    for name in filter(None, files):
        path = ROOT / name.decode()
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if find_local_paths(line):
                hits.append(f"{name.decode()}:{number}")
    assert not hits, "local user folders in tracked files (use ~/ paths): " + ", ".join(hits[:20])
