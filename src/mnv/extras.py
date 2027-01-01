"""Name the command that adds an optional extra to the running installation."""

from importlib.util import find_spec
from pathlib import Path

from mnv.diagnostics import Diagnostic

REPOSITORY = "https://github.com/SashaMarchuk/harness-eval-rag-new"
# One module of each extra shows that it is installed.
MODULES = {"gdrive": "googleapiclient", "rerank": "onnxruntime", "translate": "transformers"}


def install_command(extra: str) -> Diagnostic:
    if Path(__file__).resolve().parents[2].joinpath("pyproject.toml").is_file():
        return Diagnostic(f"uv sync --extra {extra}")
    # A new tool install replaces the earlier choice, so it names the installed extras too.
    names = sorted({extra, *(name for name, module in MODULES.items() if find_spec(module))})
    return Diagnostic(f'uv tool install --force "mini-mnv[{",".join(names)}] @ git+{REPOSITORY}"')
