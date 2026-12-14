"""Acceptance for COL-002 "An unsure score" and COL-003 "Held files never reach a model".

Ticket checks 2 and 3: `mnv review` shows both unsure scores, and the text of a held or
excluded file never reaches a fake `embed` server or a fake `summarize` command.

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md

Stores are read inside `closing(...)` and closed before the next `main` call: DuckDB keeps
one instance per path in a process (39-RESEARCH Pitfall 1).
"""

import json
import sys
from contextlib import closing
from pathlib import Path

import duckdb
import httpx
import yaml

from mnv.cli import main

ENG = "Engineering design reviews, incidents and releases."
FINANCE = "Budgets, invoices and vendor payments."
STORE_TABLES = ("meetings", "segments", "windows", "utterances", "term_docs")
SUMMARIZE = """
import sys

with open(sys.argv[1], "a", encoding="utf-8") as stream:
    stream.write(sys.stdin.read() + "\\n")
print("{}")
"""


def _project(tmp_path: Path, monkeypatch, config: dict, files: dict[str, str]) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
    for name, text in files.items():
        path = tmp_path / "meetings" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def _ok(capsys, *args: str) -> list[str]:
    code = main(list(args))
    captured = capsys.readouterr()
    assert (code, captured.err) == (0, "")
    return captured.out.splitlines()


def _route(capsys) -> dict[str, list[str]]:
    """Meeting id to the other route fields: collection or state, reason, scores."""
    return {fields[0]: fields[1:] for fields in (line.split("\t") for line in _ok(capsys, "route"))}


def _stored_ids(tmp_path: Path) -> dict[str, set[str]]:
    ids = {}
    for path in sorted((tmp_path / "index").glob("*/layers.duckdb")):
        with closing(duckdb.connect(str(path), read_only=True)) as conn:
            ids[path.parent.name] = {
                row[0]
                for table in STORE_TABLES
                for row in conn.execute(f"SELECT meeting_id FROM {table}").fetchall()
            }
    return ids


def test_review_shows_both_unsure_scores(tmp_path, monkeypatch, capsys, fake_classify):
    """COL-002 "An unsure score": 0.85 and 0.75 hold the meeting and review shows both."""
    config = {
        "sources": {"team": {"type": "folder", "path": "meetings"}},
        "collections": {"eng": {"description": ENG}, "finance": {"description": FINANCE}},
        "models": {
            "embed": {"type": "hash"},
            "classify": fake_classify.declaration({ENG: 0.85, FINANCE: 0.75}),
        },
    }
    _project(tmp_path, monkeypatch, config, {
        "other/2026-11-06-planning.txt": "Gil: The plan for next quarter needs a review.\n",
    })
    _ok(capsys, "sync")
    _ok(capsys, "build")

    review = [line.split("\t") for line in _ok(capsys, "review")]
    assert len(review) == 1
    meeting, source, _name, _date, reason, scores = review[0]
    assert (meeting, source) == ("2026-11-06-planning", "team")
    assert (reason, scores) == ("classify not confident", "eng=0.85 finance=0.75")
    assert _ok(capsys, "route", "--dry-run") == [
        "2026-11-06-planning\theld\tclassify not confident\teng=0.85 finance=0.75"
    ]
    assert fake_classify.calls()


def test_held_and_excluded_text_never_reaches_embed_or_summarize(
    tmp_path, monkeypatch, capsys, openai_transport
):
    """COL-003 "Held files never reach a model", with a positive control for the fake."""
    monkeypatch.delenv("MNV_EMBEDDER")
    seen: list[str] = []

    def reply(request: httpx.Request) -> httpx.Response:
        inputs = json.loads(request.content)["input"]
        seen.extend(inputs)
        return httpx.Response(200, json={"data": [
            {"index": index, "embedding": [1.0, 0.5, 0.25]} for index, _ in enumerate(inputs)
        ]})

    fake = openai_transport(*([reply] * 50))
    client = httpx.Client

    def create_client(**kwargs):
        kwargs["transport"] = fake.transport
        return client(**kwargs)

    monkeypatch.setattr(httpx, "Client", create_client)
    script = tmp_path / "fake_summarize.py"
    script.write_text(SUMMARIZE, encoding="utf-8")
    summarize_log = tmp_path / "summarize-inputs.log"
    config = {
        "sources": {"team": {"type": "folder", "path": "meetings"}},
        "collections": {"eng": {}},
        "routing": {"rules": [
            {"folder": "eng/", "collection": "eng"},
            {"folder": "secret/", "exclude": True},
        ]},
        "models": {
            "embed": {
                "type": "openai",
                "base_url": "https://embed.example.test/v1",
                "model": "synthetic:small",
            },
            "summarize": {
                "type": "command",
                "argv": [sys.executable, str(script), str(summarize_log)],
            },
        },
    }
    _project(tmp_path, monkeypatch, config, {
        "eng/2026-11-03-a.txt": "Anna: ROUTEDMARKER the deploy pipeline is green.\n",
        "other/2026-11-04-b.txt": "Ben: HELDMARKER the offsite venue is booked.\n",
        "secret/2026-11-05-c.txt": "Cy: EXCLUDEDMARKER the salary review is done.\n",
    })

    def summarized() -> str:
        return summarize_log.read_text(encoding="utf-8") if summarize_log.exists() else ""

    _ok(capsys, "sync")
    decisions = _route(capsys)
    by_state = {fields[0]: meeting for meeting, fields in decisions.items()}
    routed, held, excluded = by_state["eng"], by_state["held"], by_state["excluded"]
    assert decisions[held][1] == "no rule matched"
    _ok(capsys, "build")

    assert any("ROUTEDMARKER" in text for text in seen), "the fake embed server is not wired in"
    for marker in ("HELDMARKER", "EXCLUDEDMARKER"):
        assert not any(marker in text for text in seen), marker
        assert marker not in summarized(), marker
    assert _stored_ids(tmp_path) == {"eng": {routed}}

    # A person excludes the routed meeting: the next build drops it and embeds nothing of it.
    before = len(seen)
    assert _ok(capsys, "review", routed, "--exclude") == [f"{routed}\texcluded\tperson"]
    _ok(capsys, "build")

    assert not any("ROUTEDMARKER" in text for text in seen[before:])
    assert all(routed not in ids for ids in _stored_ids(tmp_path).values())
    for marker in ("HELDMARKER", "EXCLUDEDMARKER"):
        assert not any(marker in text for text in seen), marker
        assert marker not in summarized(), marker
    assert excluded not in set().union(*_stored_ids(tmp_path).values())
