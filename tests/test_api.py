"""Tests for API-001: the search endpoint.

The requirement text lives in openspec/changes/add-web-ui/specs/api/spec.md.
"""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mnv.api import INDEX_UNAVAILABLE, create_app
from mnv.index import index_folder, save_index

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


def test_fields_of_each_result(client):
    response = client.get("/api/search", params={"q": "charged twice"})

    assert response.status_code == 200
    assert response.json() == [
        {
            "meeting_id": "2026-11-03-weekly-sync",
            "title": "Weekly sync \u2014 2026-11-03",
            "speaker": "Anna",
            "start_seconds": 5,
            "time": "00:00:05",
            "snippet": (
                "Morning everyone. Three items today: the onboarding flow, the billing bug "
                "and the Q4 hiring plan. On onboarding, the new welcome email went out on "
                "Friday...."
            ),
        },
        {
            "meeting_id": "2026-11-10-product-review",
            "title": "Product review \u2014 2026-11-10",
            "speaker": "Lena",
            "start_seconds": 3,
            "time": "00:00:03",
            "snippet": (
                "Let's review the search feature demo. Tom, go ahead. Search now covers "
                "tickets and docs. Median latency is 180 milliseconds. What about meeting "
                "notes? Sales..."
            ),
        },
    ]


def test_title_uses_meeting_id_for_vtt(client):
    response = client.get("/api/search", params={"q": "database connections outage"})

    results = response.json()
    assert len(results) == 1
    assert (results[0]["meeting_id"], results[0]["title"]) == (
        "2026-11-17-incident-retro",
        "2026-11-17-incident-retro",
    )


@pytest.mark.parametrize(
    "lines",
    [["#", "[00:00:01] Ann: zebra crossing"], ["[00:00:01] Ann: zebra crossing"]],
    ids=["empty_heading", "no_heading"],
)
def test_title_uses_meeting_id_without_heading(tmp_path, lines):
    folder = tmp_path / "in"
    folder.mkdir()
    (folder / "x.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    index_folder(folder, tmp_path / "index")
    client = TestClient(create_app(tmp_path / "index"))

    results = client.get("/api/search", params={"q": "zebra"}).json()

    assert len(results) == 1
    assert (results[0]["meeting_id"], results[0]["title"]) == ("x", "x")


def test_unavailable_old_format_index_returns_503(tmp_path):
    index = index_folder(DATA_DIR, tmp_path / "index")
    index["version"] = 1
    for row in index["meetings"]:
        del row["title"]
    save_index(index, tmp_path / "index")
    client = TestClient(create_app(tmp_path / "index"))

    response = client.get("/api/search", params={"q": "charged twice"})

    assert response.status_code == 503
    assert response.json() == {"detail": INDEX_UNAVAILABLE}
    assert "mnv index" in INDEX_UNAVAILABLE
