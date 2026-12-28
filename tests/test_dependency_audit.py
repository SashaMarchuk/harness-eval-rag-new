import importlib.util
import json
import subprocess
from datetime import date
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("audit", ROOT / "security/audit.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)

ENTRY = '[[ignore]]\nid="TEST-1"\nreason="Pending upgrade"\nexpires=2026-01-02\n'


def report(fixes):
    return {
        "dependencies": [
            {"name": "example", "version": "1", "vulns": [{"id": "TEST-1", "fix_versions": fixes}]}
        ]
    }


@pytest.fixture
def policy(tmp_path, monkeypatch):
    path = tmp_path / "ignore.toml"
    monkeypatch.setattr(audit, "POLICY", path)
    monkeypatch.setattr(audit, "today", lambda: date(2026, 1, 2))
    return path


@pytest.mark.parametrize(
    ("config", "fixes", "status"),
    [
        ("ignore=[]", ["2"], 1),
        (ENTRY, ["2"], 0),
        (ENTRY.replace("TEST-1", "TEST-10"), ["2"], 1),
        ("ignore=[]", [], 0),
    ],
)
def test_audit_policy(policy, monkeypatch, capsys, config, fixes, status):
    policy.write_text(config)
    monkeypatch.setattr(audit, "scan", lambda: report(fixes))
    assert audit.main() == status
    output = capsys.readouterr().out
    assert "TEST-1 " in output
    if status:
        assert "example" in output and "2" in output


def test_expired_ignore_names_entry(policy, monkeypatch, capsys):
    policy.write_text(ENTRY.replace("2026-01-02", "2026-01-01"))
    monkeypatch.setattr(audit, "scan", lambda: {"dependencies": []})
    assert audit.main() == 1
    assert capsys.readouterr().err == "Audit failed: Expired ignore: TEST-1\n"


@pytest.mark.parametrize(
    "invalid",
    [
        ENTRY.replace("Pending upgrade", " "),
        ENTRY.split("expires")[0],
        ENTRY.replace("2026-01-02", '"2026-01-02"'),
        ENTRY.replace("2026-01-02", "2026-02-30"),
        ENTRY * 2,
        "[[ignore]",
    ],
)
def test_bad_policy(policy, monkeypatch, invalid):
    policy.write_text(invalid)
    monkeypatch.setattr(audit, "scan", lambda: report([]))
    assert audit.main() == 1


@pytest.mark.parametrize(
    ("status", "output", "expected"),
    [
        (0, '{"dependencies":[{"name":"example","version":"1","vulns":[]}]}', 0),
        (1, json.dumps(report([])), 0),
        (0, json.dumps(report(["2"])), 1),
        (2, json.dumps(report([])), 1),
        (1, "invalid", 1),
        (0, '{"dependencies":[]}', 1),
        (1, json.dumps(report([])).replace('"1"', '"2"'), 1),
        (0, '{"dependencies":[{"name":"example","skip_reason":"unknown"}]}', 1),
        (1, '{"dependencies":[{"name":"example","version":"1","vulns":[{"id":"TEST-1"}]}]}', 1),
    ],
)
def test_scanner(policy, monkeypatch, status, output, expected):
    policy.write_text("ignore=[]")

    def run(args, **kwargs):
        if args[0] == "uv":
            assert args[:-1] == [
                "uv",
                "export",
                "--locked",
                "--all-extras",
                "--all-groups",
                "--no-emit-project",
                "--no-hashes",
                "--format",
                "requirements.txt",
                "--output-file",
            ]
            Path(args[-1]).write_text("example==1\nother==2 ; python_version < \"3.11\"\n")
            return subprocess.CompletedProcess(args, 0)
        assert args[:-1] == ["pip-audit", "--no-deps", "--disable-pip", "--format", "json", "-r"]
        assert Path(args[-1]).read_text().startswith("example==1\n")
        return subprocess.CompletedProcess(args, status, output)

    monkeypatch.setattr(subprocess, "run", run)
    assert audit.main() == expected


def test_export_failure(policy, monkeypatch):
    policy.write_text("ignore=[]")

    def fail(args, *, check, **kwargs):
        assert check and args[0] == "uv"
        raise subprocess.CalledProcessError(1, args)

    monkeypatch.setattr(subprocess, "run", fail)
    assert audit.main() == 1


def test_ci_audit():
    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text())
    job = workflow["jobs"]["audit"]
    assert workflow["permissions"] == {"contents": "read"}
    checkout, setup, sync, scan = job["steps"]
    assert checkout["with"]["persist-credentials"] is False
    assert setup["with"]["python-version"] == "3.11"
    assert sync["run"] == "uv sync --locked"
    assert scan["run"] == "uv run --locked python security/audit.py"
    assert not job.get("continue-on-error") and not scan.get("continue-on-error")


@pytest.mark.parametrize(("fixes", "status"), [([], 0), (["2.9.2"], 1)])
def test_cpu_pin(policy, monkeypatch, capsys, fixes, status):
    policy.write_text("ignore=[]")
    marker = ' ; python_version >= "3.11"'

    def run(args, **kwargs):
        path = Path(args[-1])
        if args[0] == "uv":
            path.write_text(f"torch==2.9.1+cpu{marker}\nother==1\n")
            return subprocess.CompletedProcess(args, 0)
        assert path.read_text() == f"torch==2.9.1{marker}\nother==1\n"
        dependencies = [
            {"name": "torch", "version": "2.9.1", "vulns": [{"id": "TEST-1", "fix_versions": fixes}]},
            {"name": "other", "version": "1", "vulns": []},
        ]
        return subprocess.CompletedProcess(args, 1, json.dumps({"dependencies": dependencies}))

    monkeypatch.setattr(subprocess, "run", run)
    assert audit.main() == status
    output = capsys.readouterr().out
    assert "torch 2.9.1+cpu" in output
    assert "2.9.1" in output.replace("2.9.1+cpu", "")
    assert ("fix available: 2.9.2" if fixes else "no fix available") in output


@pytest.mark.parametrize("dependencies", [
    [{"name": "torch", "skip_reason": "unknown"}],
    [{"name": "torch", "version": "2.9.0", "vulns": []}],
    [{"name": "other", "version": "1", "vulns": []}],
])
def test_cpu_scan_errors(policy, monkeypatch, dependencies):
    policy.write_text("ignore=[]")

    def run(args, **kwargs):
        if args[0] == "uv":
            Path(args[-1]).write_text("torch==2.9.1+cpu\nother==1\n")
            return subprocess.CompletedProcess(args, 0)
        return subprocess.CompletedProcess(args, 0, json.dumps({"dependencies": dependencies}))

    monkeypatch.setattr(subprocess, "run", run)
    assert audit.main() == 1
