import os
import re
import subprocess
import sys
from pathlib import Path


def collect(options):
    env = dict(os.environ, PYTEST_ADDOPTS=options)
    output = subprocess.check_output(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"], env=env, text=True
    )
    return {line for line in output.splitlines() if "::" in line}


def test_shard_coverage():
    workflow = Path(".github/workflows/ci.yml").read_text()
    selectors = re.findall(r'^          - "([^"]+)"$', workflow, re.MULTILINE)
    options = re.search(r"PYTEST_ADDOPTS: (.*)", workflow)[1]
    seen = set()
    for selector in selectors:
        nodes = collect(options.replace("${{ matrix.shard }}", selector))
        assert nodes and seen.isdisjoint(nodes)
        seen.update(nodes)
    assert seen == collect("tests bench")
    assert "tests/test_benchmark.py::test_ci_floors" in seen
    for metric in ("recall@5", "mrr@10"):
        assert f"tests/test_benchmark.py::test_independent_regressions[{metric}]" in seen
