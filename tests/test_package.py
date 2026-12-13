import ast
import importlib.metadata
import re
import sys
import tomllib
from pathlib import Path

import mnv

ROOT = Path(__file__).resolve().parent.parent


def test_package_imports():
    assert mnv.__doc__


def test_docx_text_imports_only_declared_dependencies():
    """IN-05: every third-party module that docx_text.py imports is a declared dependency."""
    tree = ast.parse((ROOT / "src" / "mnv" / "docx_text.py").read_text(encoding="utf-8"))
    modules = {
        alias.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import)
        for alias in node.names
    } | {
        node.module.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.level == 0
    }
    third_party = sorted(modules - set(sys.stdlib_module_names) - {"mnv"})
    providers = importlib.metadata.packages_distributions()
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    declared = {
        re.split(r"[\s\[<>=!~;]", requirement, maxsplit=1)[0].lower().replace("_", "-")
        for requirement in project["dependencies"]
    }

    assert "lxml" in third_party
    for module in third_party:
        names = {name.lower().replace("_", "-") for name in providers[module]}
        assert names & declared, f"{module} is imported but not declared"
