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


def test_all_files_covered():
    data = readers.fixtures()
    assert len({entry["tool"] for entry in data.values()}) >= 5
    assert set(data) == {p.name for p in readers.EXPORTS.iterdir() if p.name != "expected.json"}
    for filename in data:
        kind = filename.rsplit(".", 1)[-1]
        assert any(kind in formats for name, formats in readers.SUPPORT.items()
                   if name != "current")


def test_adapter_build(monkeypatch, tmp_path):
    from candidates.readers import webvtt

    from mnv import store

    original = store.parse_transcript_bytes
    parsed = []

    def parse(raw, **kwargs):
        parsed.append(kwargs["filename"])
        return original(raw, **kwargs)

    def build(self, meetings, index):
        for name in ("zoom.vtt", "otter.srt"):
            store.parse_transcript_bytes(
                (readers.EXPORTS / name).read_bytes(), filename=name, meeting_id="test"
            )
        raise RuntimeError("failed mid-build")

    monkeypatch.setattr(webvtt, "parse", parse)
    monkeypatch.setattr(current.Adapter, "build", build)
    adapter = webvtt.Adapter()
    with pytest.raises(RuntimeError, match="mid-build"):
        adapter.build(readers.EXPORTS, tmp_path)
    assert parsed == ["zoom.vtt"]
    assert store.parse_transcript_bytes is original
    assert adapter.fallbacks == ["otter.srt"]


def test_unknown_candidate():
    result = subprocess.run(
        [sys.executable, str(readers.SCRIPT), "--candidate", "../current"],
        capture_output=True,
        check=False,
    )
    assert result.returncode == 2
