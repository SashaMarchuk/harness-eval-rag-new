import json
import shutil
import subprocess
from pathlib import Path
from runpy import run_path

import pytest

audit = run_path(str(Path(__file__).with_name("packaging.py")))
ROOT = audit["ROOT"]
RESULTS = ROOT / "bench/results/packaging"
run_to_hit = audit["run_to_hit"]


def test_source_revision(tmp_path):
    revision = audit["source_revision"]
    assert revision(tmp_path) == "unavailable"
    if not shutil.which("git"):
        return
    git = ["git", "-C", str(tmp_path)]
    subprocess.run([*git, "init", "-q"], check=True)
    source = tmp_path / "pyproject.toml"
    source.write_text("[project]\n")
    subprocess.run([*git, "add", source.name], check=True)
    subprocess.run([*git, "-c", "user.name=Test", "-c", "user.email=test@example.org",
                    "commit", "-qm", "fixture"], check=True)
    head = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
    assert revision(tmp_path) == head
    source.write_text("[project]\nname = 'changed'\n")
    assert revision(tmp_path) == f"{head} (modified)"


@pytest.mark.parametrize("output", ["", "No matches", "1. other, Ada, 00:00\nquartz"])
def test_first_hit_must_match(output):
    with pytest.raises(ValueError, match="ranked hit"):
        run_to_hit(lambda cmd: output, [["install"]], ["mnv"])


def test_failed_stage_stops_trace():
    attempted = []

    def fail(cmd):
        attempted.append(cmd)
        raise subprocess.CalledProcessError(1, cmd)

    with pytest.raises(subprocess.CalledProcessError):
        run_to_hit(fail, [["install"]], ["mnv"])
    assert attempted == [["install"]]


def test_ranked_hit_ends_trace():
    attempted = []

    def run(cmd):
        attempted.append(cmd)
        return "1. probe, Ada, 00:00\nquartz"

    hit, elapsed = run_to_hit(run, [["install"]], ["mnv"])
    assert hit == "1. probe, Ada, 00:00"
    assert elapsed >= 0
    assert attempted == [
        ["install"], ["mnv", "index", "input"], ["mnv", "search", "quartz", "--limit", "1"]
    ]


def test_runtime_must_come_from_install(tmp_path):
    runtime = tmp_path / "installed"
    audit["verify_runtime"](runtime, str(runtime / "site-packages/mnv/__init__.py"))
    with pytest.raises(ValueError, match="unexpected runtime"):
        audit["verify_runtime"](runtime, str(tmp_path / "outside/mnv/__init__.py"))


def test_localize_lock_preserves_hash_and_unavailable_wheels(tmp_path):
    lock = tmp_path / "uv.lock"
    wheel = tmp_path / "pkg-1-py3-none-any.whl"
    wheel.touch()
    other = "https://files.pythonhosted.org/packages/pkg-1-cp312-win_amd64.whl"
    original = f'url = "https://files.pythonhosted.org/packages/{wheel.name}", hash = "sha256:abc"'
    lock.write_text(original + f'\nurl = "{other}"')
    audit["localize_lock"](lock, tmp_path)
    assert lock.read_text() == f'url = "{wheel.as_uri()}", hash = "sha256:abc"\nurl = "{other}"'


def test_packaging_evidence():
    from packaging_report import METRICS, TOOLS, render

    assert (ROOT / "docs/audit/packaging.md").read_text() == render()
    gold = [json.loads(row) for row in (ROOT / "tests/eval/bench/retrieval-gold.jsonl")
            .read_text().splitlines()]
    commands = json.loads((RESULTS / "manifest.json").read_text())
    assert set(commands) == set(TOOLS)
    for name in TOOLS:
        assert f"--candidate {name} " in commands[name] or f"{name} --benchmark" in commands[name]
        report = json.loads((RESULTS / f"{name}.json").read_text())
        assert report["n"] == len(gold)
        assert set(report["metrics"]) == set(METRICS)
        assert all(set(scores) == set(METRICS) for scores in report["tags"].values())
        assert [r["qid"] for r in report["rows"]] == [r["qid"] for r in gold]
        assert set(report["tags"]) == {tag for row in gold for tag in row["tags"]}
        for platform in ("Darwin", "Linux"):
            path = RESULTS / f"install-{platform}-{name}.json"
            record = json.loads(path.read_text())
            assert (record["platform"], record["candidate"]) == (platform, name)
            assert record["installer_version"] == TOOLS[name][2]
            assert record["commands"] and all(record["commands"])
            assert any(cmd.startswith(TOOLS[name][0].lower()) for cmd in record["commands"])
            assert record["commands"][-2].endswith(" index input")
            assert record["commands"][-1].endswith(" search quartz --limit 1")
            assert record["hit"].startswith("1. probe, ")
            assert record["transfer_bytes"] == sum(record["artifacts"].values()) > 0
            assert record["elapsed_seconds"] > 0
            assert record["installed_bytes"] > 0
