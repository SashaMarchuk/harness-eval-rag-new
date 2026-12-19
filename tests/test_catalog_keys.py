import hashlib
import json

import pytest

from mnv import catalog_keys
from mnv.catalog import open_catalog
from mnv.cli import main


@pytest.fixture
def cli(tmp_path):
    config = tmp_path / "config.yaml"
    config.write_text(f"data_dir: {tmp_path}\n", encoding="utf-8")

    def invoke(*args):
        return main(["--config", str(config), *args])

    return invoke


def test_key_issuance_storage_and_listing(cli, tmp_path, monkeypatch, capsys):
    def synthetic_key(size):
        assert size >= 16
        return "example" * 5

    monkeypatch.setattr(catalog_keys.secrets, "token_urlsafe", synthetic_key)
    assert cli("users", "add", "alex", "--admin") == 0
    assert cli("keys", "create", "--user", "alex", "--expires", "2030-05-06") == 0
    key = "mnv_" + "example" * 5
    assert capsys.readouterr().out == key + "\n"
    with open_catalog(tmp_path) as db:
        row = db.execute("SELECT * FROM api_keys").fetchone()
        assert all(key not in str(value) for value in row)
        assert row["digest"] == hashlib.sha256(key.encode()).hexdigest()
        assert row["hint"] == "mnv_…" + key[-4:]
        assert row["user"] == "alex"
        assert row["created_at"] and row["expires"] == "2030-05-06"
        assert row["last_used_at"] is None and row["revoked_at"] is None
    assert cli("keys", "list") == 0
    assert json.loads(capsys.readouterr().out) == [{"id": row["id"], "hint": row["hint"]}]
    assert cli("keys", "create", "--user", "absent") == 1
    assert capsys.readouterr().out == ""
    records = (tmp_path / "audit.jsonl").read_text().splitlines()
    assert len(records) == 2
    assert json.loads(records[-1]) == {
        "actor": "cli", "command": "keys create", "target": str(row["id"]),
    }
