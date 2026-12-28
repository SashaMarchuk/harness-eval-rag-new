"""Offline checks for the synthetic benchmark (BEN-001, BEN-002 and BEN-007)."""

import json
import math
import re
from collections import Counter
from contextlib import redirect_stdout
from datetime import date
from decimal import Decimal
from io import StringIO
from pathlib import Path

import pytest

from mnv.answer_eval import valid_row
from mnv.cli import main
from mnv.ingest import Transcript, Utterance, meeting_id_from_name, read_transcript
from mnv.retrieval_eval import read_gold, valid_query_row

BENCH = Path(__file__).parent / "eval" / "bench"
GOLD = BENCH / "retrieval-gold.jsonl"
OTHER_LANGUAGE_GOLD = BENCH / "retrieval-gold-other-language.jsonl"
ANSWERS = BENCH / "answer-gold.jsonl"
BASELINE = BENCH.parents[2] / "docs/audit/baseline.json"
FLOORS = ("recall@5", "mrr@10")
TOLERANCE = Decimal("0.02")


@pytest.fixture(scope="module")
def meetings():
    parsed = {}
    for path in (BENCH / "meetings").iterdir():
        key = meeting_id_from_name(path.name)
        assert key not in parsed, key
        parsed[key] = read_transcript(path)
    return parsed


@pytest.fixture(scope="module")
def gold():
    return read_gold(GOLD), read_gold(ANSWERS, valid_row)


def check_gold(meetings, retrieval, answers):
    seen = set()
    for rows, validator in [(retrieval, valid_query_row), (answers, valid_row)]:
        for row in rows:
            assert isinstance(row, dict) and validator(row), row
            assert row["qid"] not in seen, row["qid"]
            seen.add(row["qid"])
            for span in row["relevant"]:
                key = span["meeting_id"]
                assert key in meetings, span
                assert span["last"] <= len(meetings[key].utterances), span
    assert all(row["relevant"] for row in retrieval)


def test_valid_gold(meetings, gold):
    check_gold(meetings, *gold)


def test_other_language_counts(meetings, inventory, gold):
    rows = read_gold(OTHER_LANGUAGE_GOLD)
    check_gold(meetings, rows, [])
    original_ids = {row["qid"] for row in gold[0]}
    languages = Counter(row["language"] for row in rows)
    assert languages.keys() == {"es", "fr", "de", "uk"}
    assert sum(languages.values()) >= 60
    assert all(count >= 15 for count in languages.values())

    records, _ = inventory
    english = 0
    non_english = 0
    ukrainian = set()
    for row in rows:
        assert row["qid"] not in original_ids
        assert row["query"].strip()
        referenced = set()
        for span in row["relevant"]:
            key = span["meeting_id"]
            language = records[key][0]
            referenced.add(language)
            if language == "uk":
                ukrainian.add(key)
            utterances = evidence(meetings, span)
            assert len(utterances) == span["last"] - span["first"] + 1, span
            assert all(u.text.strip() for u in utterances), span
        english += "en" in referenced
        non_english += bool(referenced - {"en"})

    assert english >= 15
    assert non_english > 0
    assert {"uk-garden", "uk-theatre", "uk-workshop"} <= ukrainian


@pytest.fixture(scope="module")
def hash_metrics(tmp_path_factory, gold):
    store = tmp_path_factory.mktemp("benchmark") / "index"
    with pytest.MonkeyPatch.context() as env:
        env.delenv("MNV_CONFIG", raising=False)
        env.setenv("MNV_EMBEDDER", "hash")
        env.setenv("MNV_LANGUAGE__MODE", "multilingual")
        env.setenv("HF_HUB_OFFLINE", "1")
        assert main([
            "ingest", str(BENCH / "meetings"), "--embedder", "hash", "--store", str(store)
        ]) == 0
        with redirect_stdout(StringIO()) as output:
            assert main([
                "eval", "retrieval", "--gold", str(GOLD), "--store", str(store), "--json"
            ]) == 0
    report = json.loads(output.getvalue())
    assert report["n"] == len(gold[0])
    assert [row["qid"] for row in report["rows"]] == [row["qid"] for row in gold[0]]
    assert report["excluded"] and not any(report["excluded"].values())
    assert all(math.isfinite(value) for value in report["metrics"].values())
    return report["metrics"]


def test_live_hash_report(hash_metrics):
    assert {"recall@5", "mrr@10", "ndcg@10"} <= hash_metrics.keys()


STOP_WORDS = {
    "en": (
        "a an the and or of to in on at by for from with is are was were be been has have had "
        "do does did will would can could should what which who when where why how it its they "
        "their we our you your he she that this as if but not no"
    ),
    "es": "el la los las un una de del al en por para con y o que qué cuál quién cuándo dónde cómo es son fue se su",
    "fr": "le la les un une des du de à en pour par avec et ou que qui quel quelle quand où comment est sont a ont se",
    "uk": "що хто де коли як який яка які чи і та або в у на до з за для від під про",
    "de": "der die das den dem ein eine einen in von zu für mit und oder was wer wann wo wie ist sind war hat wurde",
}
TAGS = {"paraphrase", "speaker", "time", "cross-language", "multi"}


@pytest.fixture(scope="module")
def inventory():
    readme = (BENCH / "README.md").read_text(encoding="utf-8")
    assert "synthetic" in readme.lower() and "written for this project" in readme.lower()
    for language, stop in STOP_WORDS.items():
        assert f"- {language} {stop}" in readme.splitlines()
    records = {}
    counts = {}
    for line in readme.splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if cells[0] in {"ID", "Item"} or cells[0].lstrip(":").startswith("-"):
            continue
        if len(cells) == 2:
            name, count = cells
            assert name not in counts
            counts[name] = int(count)
        else:
            key, language, topic, pair, positions = cells
            assert key not in records and language in STOP_WORDS and topic
            records[key] = (language, topic, pair, list(map(int, positions.split(","))))
    return records, counts


def words(text):
    return set(re.findall(r"[^\W_]+", text.lower()))


def evidence(meetings, span):
    utterances = meetings[span["meeting_id"]].utterances
    return utterances[span["first"] - 1:span["last"]]


def check_pairs(meetings, records, retrieval):
    distractors = 0
    for key, (_, topic, pair, positions) in records.items():
        if pair == "-":
            continue
        assert pair != key and records[pair][1] == topic
        distractors += 1
        for position in positions:
            assert 1 <= position <= len(meetings[key].utterances)
            assert any(
                span["meeting_id"] == key and span["first"] <= position <= span["last"]
                for row in retrieval for span in row["relevant"]
            )
            text = meetings[key].utterances[position - 1].text
            assert text.lower() not in " ".join(u.text for u in meetings[pair].utterances).lower()
    return distractors


def test_size_and_spread(meetings, inventory, gold):
    records, counts = inventory
    assert records.keys() == meetings.keys()
    readers = Counter(transcript.report.reader for transcript in meetings.values())
    languages = Counter(record[0] for record in records.values())
    assert len(readers) >= 5
    assert sum(languages.values()) - languages["en"] >= 8
    assert len(languages.keys() - {"en"}) >= 3
    assert len(meetings) >= 40 and len(gold[0]) >= 240
    distractors = check_pairs(meetings, records, gold[0])
    assert distractors >= 6
    assert counts["meetings"] == len(meetings)
    assert counts["retrieval"] == len(gold[0])
    assert counts["distractors"] == distractors
    for name, value in (readers + languages).items():
        assert counts[name] == value
    assert counts.keys() == readers.keys() | languages.keys() | TAGS | {
        "meetings", "retrieval", "answers", "unanswerable", "distractors", "speaker/time"
    }


def test_answer_rows(gold, inventory):
    answers = gold[1]
    empty = sum(not row["relevant"] for row in answers)
    assert len(answers) >= 60 and empty >= 15
    counts = inventory[1]
    assert counts["answers"] == len(answers)
    assert counts["unanswerable"] == empty


def check_question(row, meetings, records):
    language = row["language"]
    assert language in STOP_WORDS
    assert isinstance(row["tags"], list)
    tags = set(row["tags"])
    assert tags <= TAGS and len(tags) == len(row["tags"])
    spans = row["relevant"]
    parts = [evidence(meetings, span) for span in spans]
    query = row["query"]
    if "paraphrase" in tags:
        stop = set(STOP_WORDS[language].split())
        relevant = words(" ".join(u.text for part in parts for u in part))
        overlap = (words(query) & relevant) - stop
        assert not overlap, (row["qid"], overlap)
    if "cross-language" in tags:
        assert all(records[span["meeting_id"]][0] != language for span in spans)
    if "multi" in tags:
        assert len(spans) == 2
        first, second = spans
        assert first["meeting_id"] != second["meeting_id"] or (
            first["last"] < second["first"] or second["last"] < first["first"]
        )
        assert parts[0] != parts[1]
    if "speaker" in tags:
        assert any(u.speaker and u.speaker.lower() in query.lower() for part in parts for u in part)
    if "time" in tags:
        assert any(
            u.start_seconds is not None
            and "{:02d}:{:02d}".format(*divmod(u.start_seconds, 60)) in query
            for part in parts for u in part
        )


def test_hard_questions(meetings, gold, inventory):
    records, counts = inventory
    retrieval = gold[0]
    tags = Counter()
    for row in retrieval:
        check_question(row, meetings, records)
        tags.update(row["tags"])
        if {"speaker", "time"}.intersection(row["tags"]):
            tags["speaker/time"] += 1
    for tag in TAGS | {"speaker/time"}:
        assert counts[tag] == tags[tag]
    for tag, minimum in [
        ("paraphrase", 40), ("speaker/time", 15), ("cross-language", 10), ("multi", 10)
    ]:
        assert tags[tag] * 100 >= minimum * len(retrieval), tag


@pytest.mark.parametrize("error", ["qid", "meeting", "position", "query", "reference"])
def test_invalid_gold(error):
    meetings = {"test": Transcript(None, [Utterance(None, None, "Blue.")])}
    span = {"meeting_id": "test", "first": 1, "last": 1}
    row = {"qid": "a", "query": "Which color?", "relevant": [span]}
    answer = {**row, "qid": "b"}
    if error == "qid":
        answer["qid"] = row["qid"]
    elif error == "meeting":
        span["meeting_id"] = "missing"
    elif error == "position":
        span["last"] = 2
    elif error == "query":
        row["query"] = ""
    else:
        answer["reference_answer"] = 4
    with pytest.raises(AssertionError):
        check_gold(meetings, [row], [answer])


@pytest.mark.parametrize("tag", ["paraphrase", "cross-language", "multi", "speaker", "time"])
def test_invalid_tag(tag):
    meetings = {"test": Transcript(None, [
        Utterance(None, None, "Blue."), Utterance(None, None, "Red.")
    ])}
    span = {"meeting_id": "test", "first": 1, "last": 2}
    row = {"qid": "a", "query": "Was it RED?", "language": "en", "tags": [tag],
           "relevant": [span]}
    with pytest.raises(AssertionError):
        check_question(row, meetings, {"test": ("en", "color", "-", [1, 2])})


@pytest.fixture(scope="module")
def baseline():
    return json.loads(BASELINE.read_text(encoding="utf-8"), parse_float=Decimal)


def test_headroom(baseline, gold):
    date.fromisoformat(baseline["date"])
    for section, keys in [
        ("machine", ("model", "os", "architecture")),
        ("versions", ("python", "uv", "mini-mnv", "model2vec", "duckdb")),
    ]:
        for key in keys:
            assert baseline[section][key].strip()
    default = baseline["default"]
    assert default["embedder"] == "model2vec"
    assert default["model"] == "minishlab/potion-base-8M"
    assert re.fullmatch("[a-f0-9]{40}", default["revision"])
    assert baseline["hash"]["embedder"] == "hash"
    for run in (default, baseline["hash"]):
        assert run["n"] == len(gold[0])
        for metric in (*FLOORS, "ndcg@10"):
            value = run["metrics"][metric]
            assert isinstance(value, (int, Decimal)) and 0 <= value <= 1
    assert default["metrics"]["recall@5"] <= Decimal("0.85")


def check_floors(metrics, measured):
    for metric in FLOORS:
        actual = Decimal(str(metrics[metric]))
        floor = measured[metric] - TOLERANCE
        assert actual >= floor, f"{metric} was {actual}, minimum {floor}"


def test_ci_floors(hash_metrics, baseline):
    check_floors(hash_metrics, baseline["hash"]["metrics"])


def test_floor_equality(baseline):
    measured = baseline["hash"]["metrics"]
    check_floors({key: measured[key] - TOLERANCE for key in FLOORS}, measured)


@pytest.mark.parametrize("metric", FLOORS)
def test_independent_regressions(baseline, metric):
    measured = baseline["hash"]["metrics"]
    actual = measured.copy()
    actual[metric] -= TOLERANCE + Decimal("0.0001")
    with pytest.raises(AssertionError, match=metric):
        check_floors(actual, measured)
