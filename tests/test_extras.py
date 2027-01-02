"""The hint for a missing extra fits a checkout and an installed tool."""

import re
import tomllib
from pathlib import Path

import pytest

from mnv import extras

ROOT = Path(__file__).resolve().parents[1]


def test_checkout():
    assert extras.install_command("translate") == "uv sync --extra translate"


@pytest.mark.parametrize(("installed", "expected"), [
    ((), "translate"),
    (("googleapiclient",), "gdrive,translate"),
    (("transformers", "onnxruntime"), "rerank,translate"),
])
def test_installed_tool_keeps_its_extras(tmp_path, monkeypatch, installed, expected):
    monkeypatch.setattr(extras, "__file__", str(tmp_path / "lib" / "site-packages" / "mnv" / "extras.py"))
    monkeypatch.setattr(extras, "find_spec", lambda name: name in installed or None)
    command = extras.install_command("translate")
    assert command == f'uv tool install --force "mini-mnv[{expected}] @ git+{extras.REPOSITORY}"'


def test_names_match_the_package_and_the_readme():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["name"] == "mini-mnv"
    assert set(extras.MODULES) == set(project["optional-dependencies"])
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = re.search(r"^## Install$(.*?)^## ", readme, re.MULTILINE | re.DOTALL)[1]
    assert f"uv tool install git+{extras.REPOSITORY}\n" in section
    assert f'@ git+{extras.REPOSITORY}"' in section
    assert all(f"`{name}`" in section for name in extras.MODULES)
