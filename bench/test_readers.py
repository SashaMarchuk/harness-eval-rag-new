import json
import subprocess
import sys

import pytest

import readers
from candidates.readers import current


def test_zoom_cli():
    output = subprocess.check_output([
        sys.executable, str(readers.SCRIPT), "--candidate", "current"
    ])
    report = json.loads(output)["current"]
    assert report["files"]["zoom.vtt"]["passed"]
    assert report["formats"]["vtt"]["passed"] >= 1


@pytest.mark.parametrize("change", [
    lambda rows: rows[0].__setitem__(0, "Cora"),
    lambda rows: rows[0].__setitem__(1, 0),
    lambda rows: rows[0].__setitem__(2, 4),
    lambda rows: rows[0].__setitem__(3, "Changed"),
    lambda rows: rows.reverse(),
    lambda rows: rows.pop(),
    lambda rows: rows.append(rows[0]),
])
def test_mismatch(change):
    fixture = readers.fixtures()["zoom.vtt"]
    change(fixture["expected"])
    result = readers.compare(current, {"zoom.vtt": fixture})
    assert result["formats"]["vtt"] == {"passed": 0, "attempted": 1, "share": 0}
    assert result["files"]["zoom.vtt"]["mismatches"]


def test_parser_error(monkeypatch):
    def broken(*args, **kwargs):
        raise ValueError("failed")

    monkeypatch.setattr(current, "parse", broken)
    result = readers.compare(current, readers.fixtures())
    assert result["formats"]["vtt"]["share"] == 0
    assert result["files"]["zoom.vtt"]["error"] == "ValueError"
