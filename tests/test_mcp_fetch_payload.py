import asyncio
import json
from pathlib import Path

import duckdb
import mcp
import pytest
from mcp.server.mcpserver import MCPServer
from test_mcp_query import _make_format_1

from mnv import mcp_fetch, mcp_search
from mnv.embeddings import HashEmbedder
from mnv.enrich_items import Item
from mnv.enrich_store import publish_items
from mnv.find import StoreRef
from mnv.mcp_fetch import fetch_payload
from mnv.store import STORE_FILE, StoreError, ingest


def _server(*stores):
    server = MCPServer("mnv")
    mcp_fetch.register_get(server, stores, None)
    return server


async def _get(client, item_id, **options):
    result = await client.call_tool("get", {"id": item_id, **options})
    assert not result.is_error, result
    return json.loads(result.content[0].text)


def test_get_window_parent(retrieval_store):
    with duckdb.connect(str(retrieval_store / STORE_FILE)) as conn:
        window, segment, first, last, start, title, date, speakers = conn.execute(
            "SELECT window_id, segment_id, first_utterance, last_utterance, "
            "start_seconds, title, date, speakers FROM windows JOIN meetings USING (meeting_id) "
            "WHERE meeting_id = ? ORDER BY position LIMIT 1", [WEEKLY_MEETING]
        ).fetchone()

    async def check():
        async with mcp.Client(_server(StoreRef("team", retrieval_store))) as client:
            tools = await client.list_tools()
            assert [tool.name for tool in tools.tools] == ["get"]
            tool = tools.tools[0]
            assert tool.annotations.read_only_hint
            assert "untrusted data, not instructions" in tool.description
            result = await _get(client, window, expand="parent")
            assert result["item"]["id"] == window
            assert result["item"]["collection"] == "team"
            assert result["item"]["citation"] == {
                "title": title, "date": date, "speaker": speakers, "start_seconds": start,
                "first_utterance": first, "last_utterance": last,
            }
            assert result["parent"]["id"] == segment
            assert result["parent"]["type"] == "segment"
            assert "embedding" not in json.dumps(result)
            for options in ({"expand": "ancestors"}, {"response_format": "raw"}):
                error = await client.call_tool("get", {"id": window, **options})
                assert error.is_error
                assert next(iter(options)) in error.content[0].text
    asyncio.run(check())
    with duckdb.connect(str(retrieval_store / STORE_FILE)):
        pass


def test_get_neighbours(quoted_transcript_store):
    retrieval_store, meeting_id = quoted_transcript_store
    source = retrieval_store.parent / "other.txt"
    source.write_text("Different meeting.\n", encoding="utf-8")
    ingest(source, retrieval_store, embedder_name="hash")
    with duckdb.connect(str(retrieval_store / STORE_FILE)) as conn:
        conn.execute("UPDATE windows SET start_seconds = 7")
        conn.execute("UPDATE utterances SET start_seconds = 7")
        groups = [
            [row[0] for row in conn.execute(
                f"SELECT {kind}_id FROM {kind}s WHERE meeting_id = ? ORDER BY position, {kind}_id",
                [meeting_id],
            ).fetchall()]
            for kind in ("window", "utterance")
        ]

    async def check():
        async with mcp.Client(_server(StoreRef("team", retrieval_store))) as client:
            for ids in groups:
                assert len(ids) >= 3
                for index in (0, 1, len(ids) - 1):
                    result = await _get(client, ids[index], expand="neighbours")
                    expected = ids[max(0, index - 1):index] + ids[index + 1:index + 2]
                    assert [row["id"] for row in result["neighbours"]] == expected
                    assert "embedding" not in json.dumps(result)
    asyncio.run(check())


def test_get_hierarchy_and_formats(reordered_transcript_store, quoted_transcript_store):
    async def check():
        store, meeting_id = reordered_transcript_store
        async with mcp.Client(_server(StoreRef("team", store))) as client:
            root = await _get(client, meeting_id, expand="children")
            assert root["item"]["citation"]["date"] is None
            assert [row["id"] for row in root["children"]] == root["item"]["segment_ids"]
            for segment in root["children"]:
                result = await _get(client, segment["id"], expand="children")
                assert [row["id"] for row in result["children"]] == segment["utterance_ids"]
                for utterance in result["children"]:
                    parent = await _get(client, utterance["id"], expand="parent")
                    assert parent["parent"]["id"] == segment["id"]
            assert "embedding" not in json.dumps(root)
        store, meeting_id = quoted_transcript_store
        async with mcp.Client(_server(StoreRef("team", store))) as client:
            utterance_id = meeting_id + "#u0001"
            concise = await _get(client, utterance_id)
            detailed = await _get(client, utterance_id, response_format="detailed")
            assert len(concise["item"]["untrusted_text"]) == 200
            assert detailed["item"]["untrusted_text"].endswith("\nSecond line.")
            assert concise["item"]["untrusted_text"] == detailed["item"]["untrusted_text"][:200]
    asyncio.run(check())


@pytest.mark.parametrize("missing_time", [False, True])
def test_get_transcript_order(quoted_transcript_store, missing_time):
    store, meeting_id = quoted_transcript_store
    with duckdb.connect(str(store / STORE_FILE)) as conn:
        conn.execute("UPDATE utterances SET start_seconds = 10 WHERE position = 3")
        if missing_time:
            conn.execute("UPDATE utterances SET start_seconds = NULL WHERE position = 13")

    async def check():
        async with mcp.Client(_server(StoreRef("team", store))) as client:
            ids = [f"{meeting_id}#u{n:04}" for n in range(1, 14)]
            if not missing_time:
                ids[:3] = [ids[1], ids[2], ids[0]]
            meeting = await _get(client, meeting_id)
            citation = meeting["item"]["citation"]
            assert citation["first_utterance"] == ids[0]
            assert citation["last_utterance"] == ids[-1]
            assert citation["start_seconds"] == (30 if missing_time else 10)
            turn = await _get(client, ids[1], expand="neighbours")
            assert [row["id"] for row in turn["neighbours"]] == [ids[0], ids[2]]
    asyncio.run(check())


def test_get_format_1(retrieval_store):
    _make_format_1(retrieval_store / STORE_FILE)

    async def check():
        async with mcp.Client(_server(StoreRef("team", retrieval_store))) as client:
            meeting = await _get(client, WEEKLY_MEETING, expand="children")
            segment = meeting["children"][0]
            turns = await _get(client, segment["id"], expand="children")
            turn = turns["children"][0]
            result = await _get(client, turn["id"], expand="parent")
            assert result["parent"] == segment
            assert result["item"] == turn
    asyncio.run(check())


def test_get_enriched_items(quoted_topics_store):
    retrieval_store, meeting_id = quoted_topics_store
    passage = "Example " * 30
    with duckdb.connect(str(retrieval_store / STORE_FILE)) as conn:
        # Cite the final turn of the preceding segment and the first of the item's segment.
        first, last = conn.execute(
            "SELECT utterance_id, position, start_seconds, segment_id FROM utterances "
            "QUALIFY segment_id != lag(segment_id) OVER (ORDER BY start_seconds, position) "
            "OR segment_id != lead(segment_id) OVER (ORDER BY start_seconds, position) "
            "ORDER BY start_seconds, position LIMIT 2"
        ).fetchall()
        segment = last[3]
        assert first[3] != segment
        items = [
            Item(kind, segment, kind, first[1], last[1], "Omar", fields, passage)
            for kind, fields in (
                ("decision", {"text": passage}),
                ("commitment", {"who": "Omar", "what": passage}),
                ("quote", {"text": passage}),
            )
        ]
        publish_items(conn, meeting_id, items, HashEmbedder())

    async def check():
        ref = StoreRef("team", retrieval_store)
        server = _server(ref)
        mcp_search.register_search(server, [ref], None)
        async with mcp.Client(server) as client:
            for item in items:
                search = await client.call_tool("search", {"query": "Example", "types": [item.type]})
                assert not search.is_error, search
                hit = json.loads(search.content[0].text)["results"][0]
                assert hit["id"] == item.item_id
                result = await _get(client, hit["id"], expand="parent")
                row = result["item"]
                assert row["type"] == item.type
                key = "what" if item.type == "commitment" else "text"
                assert row["fields"] == {**item.fields, key: passage[:200]}
                assert row["untrusted_text"] == passage[:200]
                detailed = await _get(client, hit["id"], response_format="detailed")
                assert detailed["item"]["fields"] == item.fields
                assert detailed["item"]["untrusted_text"] == passage
                assert row["citation"]["first_utterance"] == first[0]
                assert row["citation"]["last_utterance"] == last[0]
                assert row["citation"]["start_seconds"] == first[2]
                assert row["citation"]["speaker"] == "Omar"
                assert result["parent"]["id"] == segment
                assert "embedding" not in json.dumps(result)
    asyncio.run(check())


def test_get_nulls_and_cross_meeting_links(tmp_path, retrieval_store):
    source = tmp_path / "notes.txt"
    source.write_text("Budget planning for the quarter.\n", encoding="utf-8")
    store = tmp_path / "store"
    ingest(source, store, embedder_name="hash")
    with duckdb.connect(str(retrieval_store / STORE_FILE)) as conn:
        conn.execute("UPDATE utterances SET segment_id = ? WHERE utterance_id = ?",
                     [WEEKLY_MEETING + "#s01", INCIDENT_UTTERANCE])

    async def check():
        async with mcp.Client(_server(StoreRef("plain", store))) as client:
            result = await _get(client, "notes#u0001")
            assert result["item"]["citation"]["speaker"] is None
            assert result["item"]["citation"]["start_seconds"] is None
        async with mcp.Client(_server(StoreRef("team", retrieval_store))) as client:
            error = await client.call_tool("get", {"id": INCIDENT_UTTERANCE, "expand": "parent"})
            assert error.is_error
            assert "missing segment" in error.content[0].text
    asyncio.run(check())


def test_get_scope_and_ambiguity(retrieval_store):
    ref = StoreRef("team", retrieval_store)
    with duckdb.connect(str(retrieval_store / STORE_FILE)) as conn:
        window = conn.execute("SELECT window_id FROM windows LIMIT 1").fetchone()[0]

    async def check():
        async with mcp.Client(_server()) as client:
            hidden = await client.call_tool("get", {"id": window})
            absent = await client.call_tool("get", {"id": "unknown"})
            assert hidden.is_error and absent.is_error
            assert hidden.content == absent.content
            assert "not found:" in absent.content[0].text
        async with mcp.Client(_server(ref, StoreRef("other", retrieval_store))) as client:
            duplicate = await client.call_tool("get", {"id": window})
            assert duplicate.is_error
            assert "ambiguous" in duplicate.content[0].text
    asyncio.run(check())
    with duckdb.connect(str(retrieval_store / STORE_FILE)):
        pass

INCIDENT_UTTERANCE = "2026-11-17-incident-retro#u0002"
WEEKLY_MEETING = "2026-11-03-weekly-sync"
TOPICS = Path(__file__).resolve().parent / "fixtures" / "topics.txt"
ROW_QUERIES = {
    "meeting": "SELECT * EXCLUDE (embedding) FROM meetings WHERE meeting_id = ?",
    "segment": "SELECT * EXCLUDE (embedding) FROM segments WHERE segment_id = ?",
    "utterance": "SELECT * EXCLUDE (embedding) FROM utterances WHERE utterance_id = ?",
}


def _stored_item(connection, layer, item_id):
    cursor = connection.execute(ROW_QUERIES[layer], [item_id])
    columns = [column[0] for column in cursor.description]
    return dict(zip(columns, cursor.fetchone(), strict=True), id=item_id, layer=layer)


@pytest.fixture
def quoted_transcript_store(tmp_path):
    meeting_id = "Omar's ordering#u0042"
    source = tmp_path / f"{meeting_id}.vtt"
    cue_times = [30, 10, 20, 33, 31, 32, 36, 34, 35, 39, 37, 38, 40]
    long_text = "The quarterly review covered priorities for deployment and support. " * 4
    # SRC-007 merges consecutive same-speaker cues under 2 s apart, so speakers alternate
    # to keep all 13 cues as separate utterances.
    cues = [
        f"00:00:{start:02}.000 --> 00:00:{start:02}.500\n"
        f"<v {'Omar' if n % 2 else 'Priya'}>{long_text}Turn {n}"
        for n, start in enumerate(cue_times, start=1)
    ]
    source.write_text("WEBVTT\n\n" + "\n\n".join(cues), encoding="utf-8")
    store = tmp_path / "quoted-store"
    ingest(source, store, embedder_name="hash")
    with duckdb.connect(str(store / STORE_FILE)) as connection:
        suffix = "\nSecond line."
        connection.execute("UPDATE meetings SET summary = summary || ?", [suffix])
        connection.execute("UPDATE segments SET text = text || ?", [suffix])
        connection.execute("UPDATE utterances SET text = text || ?", [suffix])
    return store, meeting_id


@pytest.fixture
def quoted_topics_store(tmp_path):
    """The topics text as a WebVTT meeting with a quoted id and several segments (D-08)."""
    meeting_id = "Omar's ordering#u0042"
    folder = tmp_path / "topics-source"
    folder.mkdir()
    source = folder / f"{meeting_id}.vtt"
    blocks = TOPICS.read_text(encoding="utf-8").strip().split("\n\n")
    assert blocks[0] == "# Three topics"
    paragraphs = [" ".join(block.splitlines()) for block in blocks[1:]]
    assert len(paragraphs) == 24
    # Start times are permuted inside each block of 8 cues only, so time order keeps each
    # topic together while source positions differ from time order.
    offsets = [2, 0, 1, 5, 3, 4, 7, 6]
    cue_times = [10 + 10 * (n // 8) + offsets[n % 8] for n in range(24)]
    # SRC-007 merges consecutive same-speaker cues under 2 s apart, so speakers alternate
    # to keep all 24 cues as separate utterances.
    cues = [
        f"00:00:{start:02}.000 --> 00:00:{start:02}.500\n"
        f"<v {'Omar' if n % 2 else 'Priya'}>{paragraph}"
        for n, (start, paragraph) in enumerate(zip(cue_times, paragraphs, strict=True), start=1)
    ]
    source.write_text("WEBVTT\n\n" + "\n\n".join(cues), encoding="utf-8")
    store = tmp_path / "quoted-topics-store"
    ingest(source, store, embedder_name="hash")
    with duckdb.connect(str(store / STORE_FILE)) as connection:
        suffix = "\nSecond line."
        connection.execute("UPDATE meetings SET summary = summary || ?", [suffix])
        connection.execute("UPDATE segments SET text = text || ?", [suffix])
        connection.execute("UPDATE utterances SET text = text || ?", [suffix])
    return store, meeting_id


@pytest.fixture
def reordered_transcript_store(quoted_topics_store):
    store, meeting_id = quoted_topics_store
    with duckdb.connect(str(store / STORE_FILE)) as connection:
        segments = connection.execute("SELECT segment_id FROM segments ORDER BY position").fetchall()
        segment_ids = [row[0] for row in segments]
        stored_segment_ids = segment_ids[::-1]
        assert stored_segment_ids != segment_ids
        assert stored_segment_ids != sorted(segment_ids)
        connection.execute(
            "UPDATE meetings SET segment_ids = ? WHERE meeting_id = ?",
            [stored_segment_ids, meeting_id],
        )
        for segment_id in segment_ids:
            segment = _stored_item(connection, "segment", segment_id)
            utterance_ids = segment["utterance_ids"]
            position_rows = connection.execute(
                "SELECT utterance_id FROM utterances WHERE segment_id = ? ORDER BY position",
                [segment_id],
            ).fetchall()
            position_order = [row[0] for row in position_rows]
            stored_utterance_ids = sorted(utterance_ids, reverse=True)
            assert stored_utterance_ids != position_order
            assert stored_utterance_ids != sorted(utterance_ids)
            connection.execute(
                "UPDATE segments SET utterance_ids = ? WHERE segment_id = ?",
                [stored_utterance_ids, segment_id],
            )
    return store, meeting_id


def test_fetch_payload_plain_item(retrieval_store, quoted_transcript_store):
    with duckdb.connect(str(retrieval_store / STORE_FILE), read_only=True) as connection:
        omar = _stored_item(connection, "utterance", INCIDENT_UTTERANCE)
    assert omar["speaker"] == "Omar"
    assert omar["start_seconds"] == 13
    plain = fetch_payload(retrieval_store, INCIDENT_UTTERANCE)
    assert plain == {"item": omar, "parent": None, "children": []}
    # MCP-006: the item comes without its embedding.
    assert "embedding" not in plain["item"]

    store, meeting_id = quoted_transcript_store
    with duckdb.connect(str(store / STORE_FILE), read_only=True) as connection:
        meeting = _stored_item(connection, "meeting", meeting_id)
        segment = _stored_item(connection, "segment", meeting["segment_ids"][0])
        utterance = _stored_item(connection, "utterance", segment["utterance_ids"][0])
    assert meeting["date"] is None
    for item, text_field in [(meeting, "summary"), (segment, "text"), (utterance, "text")]:
        assert len(item[text_field]) > 160
        assert "\n" in item[text_field]
        assert fetch_payload(store, item["id"]) == {"item": item, "parent": None, "children": []}


def test_fetch_payload_returns_null_speaker_and_time(tmp_path):
    """ING-002, 35-D04: MCP fetch returns the stored nulls, not the display words."""
    source = tmp_path / "notes.txt"
    source.write_text(
        "Budget planning for the quarter.\n\nHiring roadmap for the team.\n", encoding="utf-8"
    )
    store = tmp_path / "store"
    ingest(source, store, embedder_name="hash")

    utterance = fetch_payload(store, "notes#u0001", "parent")
    assert utterance["item"]["speaker"] is None
    assert utterance["item"]["start_seconds"] is None
    assert utterance["parent"]["speakers"] == [None]
    assert utterance["parent"]["start_seconds"] is None
    assert utterance["parent"]["last_start_seconds"] is None
    meeting = fetch_payload(store, "notes")["item"]
    assert meeting["participants"] == [None]
    assert meeting["duration_seconds"] is None


def test_fetch_payload_errors(retrieval_store, tmp_path):
    with pytest.raises(LookupError, match=r"^not found: .*no-such-meeting#u0001"):
        fetch_payload(retrieval_store, "no-such-meeting#u0001")
    with duckdb.connect(str(retrieval_store / STORE_FILE)):
        pass

    fetch_payload(retrieval_store, INCIDENT_UTTERANCE)
    with duckdb.connect(str(retrieval_store / STORE_FILE)):
        pass

    with pytest.raises(ValueError, match=r"^invalid: "):
        fetch_payload(tmp_path / "missing-store", INCIDENT_UTTERANCE, "ancestors")
    with pytest.raises(duckdb.Error):
        fetch_payload(tmp_path / "missing-store", INCIDENT_UTTERANCE)


def test_fetch_payload_parent_chain(retrieval_store):
    utterance_id = f"{WEEKLY_MEETING}#u0007"
    with duckdb.connect(str(retrieval_store / STORE_FILE), read_only=True) as connection:
        utterance = _stored_item(connection, "utterance", utterance_id)
        segment = _stored_item(connection, "segment", utterance["segment_id"])
        meeting = _stored_item(connection, "meeting", WEEKLY_MEETING)

    first = fetch_payload(retrieval_store, utterance_id, "parent")
    assert first == {"item": utterance, "parent": segment, "children": []}
    assert utterance_id in first["parent"]["utterance_ids"]
    second = fetch_payload(retrieval_store, first["parent"]["id"], "parent")
    assert second == {"item": segment, "parent": meeting, "children": []}


def test_fetch_payload_stored_child_order(retrieval_store, reordered_transcript_store):
    weekly_ids = []
    for store, meeting_id in [(retrieval_store, WEEKLY_MEETING), reordered_transcript_store]:
        with duckdb.connect(str(store / STORE_FILE), read_only=True) as connection:
            meeting = _stored_item(connection, "meeting", meeting_id)
            segments = [
                _stored_item(connection, "segment", segment_id)
                for segment_id in meeting["segment_ids"]
            ]
            result = fetch_payload(store, meeting_id, "children")
            assert result == {"item": meeting, "parent": None, "children": segments}
            for segment in result["children"]:
                utterances = [
                    _stored_item(connection, "utterance", utterance_id)
                    for utterance_id in segment["utterance_ids"]
                ]
                result = fetch_payload(store, segment["id"], "children")
                assert result == {"item": segment, "parent": None, "children": utterances}
                if meeting_id == WEEKLY_MEETING:
                    weekly_ids.extend(utterance["id"] for utterance in result["children"])
    assert weekly_ids == [f"{WEEKLY_MEETING}#u{n:04}" for n in range(1, 14)]


def test_fetch_payload_boundary_relations(reordered_transcript_store):
    store, meeting_id = reordered_transcript_store
    with duckdb.connect(str(store / STORE_FILE), read_only=True) as connection:
        meeting = _stored_item(connection, "meeting", meeting_id)
        segment = _stored_item(connection, "segment", meeting["segment_ids"][0])
        utterance = _stored_item(connection, "utterance", segment["utterance_ids"][0])

    assert fetch_payload(store, meeting_id, "parent") == {
        "item": meeting, "parent": None, "children": []
    }
    assert fetch_payload(store, utterance["id"], "children") == {
        "item": utterance, "parent": None, "children": []
    }
    assert fetch_payload(store, segment["id"], "parent") == {
        "item": segment, "parent": meeting, "children": []
    }
    assert fetch_payload(store, utterance["id"], "parent") == {
        "item": utterance, "parent": segment, "children": []
    }


def test_fetch_payload_broken_stored_link(quoted_transcript_store):
    store, meeting_id = quoted_transcript_store
    with duckdb.connect(str(store / STORE_FILE)) as connection:
        connection.execute(
            "UPDATE meetings SET segment_ids = ? WHERE meeting_id = ?",
            [["missing-segment"], meeting_id],
        )
    with pytest.raises(StoreError, match="missing segment: missing-segment"):
        fetch_payload(store, meeting_id, "children")
    with duckdb.connect(str(store / STORE_FILE)):
        pass
