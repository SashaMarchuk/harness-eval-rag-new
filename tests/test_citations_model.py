"""Cached default model checks for SEM-006."""

import json
import runpy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_cli_search import DATA_DIR
from test_mcp_search_payload import _search
from test_web import parse_page

from mnv import embeddings, semantic, store
from mnv.api import create_app
from mnv.cli import main
from mnv.config import load_config
from mnv.find import store_directory, store_ref

pytestmark = pytest.mark.model


@pytest.fixture(autouse=True)
def cached_model(monkeypatch, offline_network):
    monkeypatch.delenv("MNV_EMBEDDER", raising=False)

    def cached(alias, **kwargs):
        return embeddings.get_embedder(alias, local_files_only=True, quiet=True)

    monkeypatch.setattr(semantic, "get_embedder", cached)
    monkeypatch.setattr(store, "get_embedder", cached)


def test_charged_twice(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["ingest", str(DATA_DIR)]) == 0
    capsys.readouterr()
    query = "charged twice"
    meeting = "2026-11-03-weekly-sync"
    time = "00:02:10"
    snippet = "Billing bug: customers on annual plans were charged twice in October."
    assert main(["find", query]) == 0
    first = capsys.readouterr().out.splitlines()[0]
    fields = first.split("\t")
    assert fields[2].startswith(f"{meeting}#w")
    assert fields[6:8] == [time, "Priya"]
    assert fields[8].startswith(snippet) and fields[-1] == "7"
    assert main(["search", query]) == 0
    header, body, *_ = capsys.readouterr().out.splitlines()
    assert header == f"1. {meeting}, Priya, {time}, position 7"
    assert body.strip().startswith(snippet)
    assert main(["find", query, "--json"]) == 0
    hit = json.loads(capsys.readouterr().out)["results"][0]
    assert hit["meeting_id"] == meeting
    assert hit["start_seconds"] == 5 and hit["speakers"][0] == "Anna"
    citation = hit["citation"]
    assert citation["position"] == 7 and citation["speaker"] == "Priya"
    assert citation["start_seconds"] == 130 and citation["start_time"] == time
    assert citation["snippet"].startswith(snippet)

    index = store_directory(load_config())
    result = _search([store_ref(index)], query=query)["results"][0]
    assert result["meeting_id"] == meeting
    assert result["citation"] == citation
    with TestClient(create_app(index)) as client:
        api = client.get("/api/search", params={"q": query}).json()[0]
        assert api["meeting_id"] == meeting and api["time"] == time
        for key in ("position", "speaker", "start_seconds", "snippet"):
            assert api[key] == citation[key]
        page = parse_page(client.get("/", params={"q": query}).text)
        assert page.results[0]["snippet"].startswith(snippet)
        assert page.results[0]["speaker"] == "Priya" and page.results[0]["time"] == time
        link = page.links[0][1]["href"]
        assert meeting in link and link.endswith("#u-7")
        target = client.get(link)
        assert target.status_code == 200 and 'id="u-7"' in target.text
        assert snippet in target.text
    print(first)


def test_citation_accuracy():
    script = Path(__file__).resolve().parents[1] / "bench/citations.py"
    counts = runpy.run_path(str(script))["benchmark"]()
    print(counts)
    eligible = counts["questions"] - counts["excluded"]
    assert counts["questions"] == 240
    assert counts["nearest"] * 100 >= 60 * eligible > 0
