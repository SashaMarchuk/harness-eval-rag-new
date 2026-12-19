import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from mnv.catalog import open_catalog
from mnv.cli import main


@pytest.fixture
def cli(tmp_path):
    conf = tmp_path / "config.yaml"
    conf.write_text(f"data_dir: {tmp_path}/data\n", encoding="utf-8")

    def invoke(*args):
        return main(["--config", str(conf), *args])

    return invoke


def audit(tmp_path):
    return [json.loads(s) for s in (tmp_path / "data/audit.jsonl").read_text().splitlines()]


def test_users_commands_and_guard(cli, tmp_path, capsys):
    assert cli("users", "add", "alex", "--admin") == 0
    assert cli("users", "add", "bea") == 0
    assert cli("users", "set", "bea", "--admin") == 0
    assert cli("users", "set", "bea", "--disable") == 0
    before = audit(tmp_path)
    assert len(before) == 4
    for operation in [("remove", "alex"), ("set", "alex", "--no-admin"), ("set", "alex", "--disable")]:
        assert cli("users", *operation) == 1
    assert cli("users", "list") == 0
    assert json.loads(capsys.readouterr().out) == [
        {"name": "alex", "is_admin": 1, "disabled": 0},
        {"name": "bea", "is_admin": 1, "disabled": 1},
    ]
    assert audit(tmp_path) == before
    assert cli("users", "set", "bea", "--enable") == 0
    assert cli("users", "set", "alex", "--no-admin") == 0
    assert cli("users", "remove", "alex") == 0
    with open_catalog(tmp_path / "data") as db:
        assert db.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_users_concurrent_admin_guard(cli, tmp_path):
    names = ["alex", "bea"]
    for name in names:
        assert cli("users", "add", name, "--admin") == 0
    ready = Barrier(2)

    def demote(name):
        ready.wait(timeout=10)
        return cli("users", "set", name, "--no-admin")

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(demote, names)) == [0, 1]
    with open_catalog(tmp_path / "data") as db:
        assert db.execute("SELECT count(*) FROM users WHERE is_admin=1").fetchone()[0] == 1


def test_teams_grants_and_audit(cli, tmp_path, capsys):
    def listing(family):
        assert cli(family, "list") == 0
        return json.loads(capsys.readouterr().out)

    def change(family, operation, *args, target):
        prior = audit(tmp_path)
        assert cli(family, operation, *args) == 0
        assert audit(tmp_path) == prior + [
            {"actor": "cli", "command": f"{family} {operation}", "target": target}
        ]

    assert cli("users", "add", "dana") == 0
    change("teams", "add", "ops", target="ops")
    assert cli("teams", "add", "ops", "--user", "missing") == 1
    assert cli("teams", "add", "missing", "--user", "dana") == 1
    change("teams", "add", "ops", "--user", "dana", target="ops")
    assert listing("teams") == {"ops": ["dana"]}
    for principal in [("--team", "ops"), ("--user", "dana"), ("--anyone",)]:
        change("grants", "add", "--collection", "eng", *principal, target="eng")
        assert cli("grants", "add", "--collection", "eng", *principal) == 1
    assert listing("grants") == [
        {"collection": "eng", "anyone": True},
        {"collection": "eng", "team": "ops"},
        {"collection": "eng", "user": "dana"},
    ]
    change("teams", "remove", "ops", "--user", "dana", target="ops")
    assert listing("teams") == {"ops": []}
    change("teams", "add", "ops", "--user", "dana", target="ops")
    change("teams", "remove", "ops", target="ops")
    change("teams", "add", "ops", target="ops")
    assert listing("teams") == {"ops": []}
    change("users", "remove", "dana", target="dana")
    change("users", "add", "dana", target="dana")
    assert listing("grants") == [{"collection": "eng", "anyone": True}]
    change("grants", "remove", "--collection", "eng", "--anyone", target="eng")
    assert listing("grants") == []
