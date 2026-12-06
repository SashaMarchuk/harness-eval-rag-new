"""Tests for API-001: the search endpoint.

The requirement text lives in openspec/changes/add-web-ui/specs/api/spec.md.
"""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mnv.api import create_app
from mnv.index import index_folder

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@pytest.fixture
def client(tmp_path):
    index_folder(DATA_DIR, tmp_path / "index")
    return TestClient(create_app(tmp_path / "index"))


def test_scenario_charged_twice_finds_weekly_sync_first(client):
    response = client.get("/api/search", params={"q": "charged twice"})

    assert response.status_code == 200
    results = response.json()
    assert isinstance(results, list)
    assert results[0]["meeting_id"] == "2026-11-03-weekly-sync"
