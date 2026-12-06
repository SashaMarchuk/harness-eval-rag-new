"""Layout proof for ticket 28: the code of the HTML pages lives where the PRC-001 media check
looks for UI changes, and the JSON routes do not.

The requirement text lives in openspec/changes/add-web-ui/specs/contributing/spec.md.
"""

import importlib.util
import inspect
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.routing import APIRoute

from mnv.api import create_app

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "check_pr_media", ROOT / ".github" / "scripts" / "check_pr_media.py"
)
media = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(media)

PAGES = ["/", "/meetings/{meeting_id}"]
JSON = ["/api/search", "/api/meetings/{meeting_id}"]


def route_file(tmp_path, path: str) -> str:
    """The repo-relative file that defines the route's function."""
    app = create_app(tmp_path / "index")  # never reads the disk here
    route = next(r for r in app.routes if isinstance(r, APIRoute) and r.path == path)
    return Path(inspect.getsourcefile(route.endpoint)).relative_to(ROOT).as_posix()


@pytest.mark.parametrize("path", PAGES)
def test_page_route_is_defined_in_a_ui_path(tmp_path, path):
    file = route_file(tmp_path, path)
    assert media.ui_paths([file]) == [file]


@pytest.mark.parametrize("path", JSON)
def test_json_route_is_not_defined_in_a_ui_path(tmp_path, path):
    assert media.ui_paths([route_file(tmp_path, path)]) == []


@pytest.mark.parametrize("module", ["mnv.api", "mnv.web"])
def test_module_imports_first_in_a_fresh_interpreter(module):
    done = subprocess.run(
        [sys.executable, "-I", "-c", f"import {module}"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr
