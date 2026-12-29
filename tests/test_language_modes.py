"""Offline checks for the paired retrieval benchmark (TRN-006)."""
import json
from pathlib import Path

import pytest

from mnv import embeddings, local_translation, retrieval_eval, translation
from mnv.store import StoreError


@pytest.fixture
def driver(monkeypatch, offline_network):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "bench"))
    import language_modes

    def forbidden(*args, **kwargs):
        pytest.fail("unexpected live translation")

    monkeypatch.setattr(local_translation, "load_model", forbidden)
    monkeypatch.setattr(translation, "translate", forbidden)
    monkeypatch.setattr(embeddings.Model2VecEmbedder, "__init__", forbidden)
    monkeypatch.delenv("MNV_EMBEDDER", raising=False)
    return language_modes


@pytest.fixture
def sample(driver, tmp_path, monkeypatch):
    corpus, replies = tmp_path / "corpus", tmp_path / "replies"
    meetings = corpus / "meetings"
    meetings.mkdir(parents=True)
    (meetings / "garden.txt").write_text("Ana: La menta crece en el jardín.\n")
    for suffix, row in [
        ("", {"qid": "en", "query": "Where does the mint grow?", "tags": ["garden"]}),
        ("-other-language", {"qid": "es", "query": "¿Dónde crece la menta?", "language": "es"}),
    ]:
        row["relevant"] = [{"meeting_id": "garden", "first": 1, "last": 1}]
        (corpus / f"retrieval-gold{suffix}.jsonl").write_text(json.dumps(row) + "\n")
    with monkeypatch.context() as fake:
        fake.setattr(local_translation, "check_runtime", lambda: None)
        fake.setattr(local_translation, "load_model", lambda: lambda text: "Mint grows in the garden.")
        fake.setattr(translation, "translate", lambda *args: "Where does the mint grow?")
        recording = driver.role_chat.Recording(replies, True)
        gold = [row for path in sorted(corpus.glob("*.jsonl")) for row in retrieval_eval.read_gold(path)]
        report = driver.evaluate(corpus, gold, tmp_path, "hash", "english", recording)
    return corpus, replies, report


def test_modes_measured_again(driver, sample, tmp_path, monkeypatch):
    from compare import default_fusion, refresh_modes

    corpus, replies, _ = sample
    audit = tmp_path / "language-modes"
    monkeypatch.setattr(driver, "AUDIT", audit)
    metadata = dict.fromkeys(("date", "platform", "python", "translator", "adapter", "embedder"), "fake")
    metadata.update(commands=driver.COMMANDS, packages={})

    def record():
        results = driver.run(corpus, replies, record=False)
        driver.publish({"metadata": metadata, "runs": {"hash": results}})

    path = audit.with_suffix(".json")
    path.write_text("previous")
    refresh_modes("rrf", default_fusion(False), record)
    assert path.read_text() == "previous"
    refresh_modes("rrf", default_fusion(True), record)
    groups = json.loads(path.read_text())["runs"]["hash"]
    assert set(groups) == {"English", "tag: garden", "language: es"}
    for group in groups.values():
        assert group["n"] == 1
        assert all(0 <= group[mode] <= 1 for mode in ("english", "multilingual"))


def test_record_replay_round_trip(driver, sample, monkeypatch):
    corpus, replies, report = sample
    assert len((replies / "replies.jsonl").read_text().splitlines()) == 2
    queries = []
    embed = embeddings.HashEmbedder.embed_query

    def capture(self, text):
        queries.append(text)
        return embed(self, text)

    monkeypatch.setattr(embeddings.HashEmbedder, "embed_query", capture)
    result = driver.run(corpus, replies, record=False)
    assert queries.count("Where does the mint grow?") == 3
    assert queries.count("¿Dónde crece la menta?") == 1
    for group, qid in [("English", "en"), ("language: es", "es")]:
        assert result[group]["english"] == driver.questions(report)[qid]["recall@5"]


@pytest.mark.parametrize("invalid", [True, False])
def test_replay_missing_question(driver, sample, invalid):
    corpus, replies, _ = sample
    path = replies / "replies.jsonl"
    utterance, question = path.read_text().splitlines()
    path.write_text(utterance + "\n")
    if invalid:
        path.write_text(utterance + "\n" + json.dumps({**json.loads(question), "reply": ""}) + "\n")
    with pytest.raises(ValueError, match="question translation"):
        driver.run(corpus, replies, record=False)


def test_replay_missing_utterance(driver, sample):
    corpus, replies, _ = sample
    (replies / "replies.jsonl").unlink()
    with pytest.raises(StoreError, match="replay miss"):
        driver.run(corpus, replies, record=False)


def pairs():
    english = [{"qid": str(i), "tags": ["all", "overlap"] if i < 2 else ["all"]} for i in range(3)]
    other = [{"qid": code, "language": code} for code in ("uk", "de", "fr", "es")]
    reports = {
        mode: {"rows": [
            {"qid": row["qid"], "metrics": {"recall@5": score}}
            for row, score in zip(english + other, values, strict=True)
        ]}
        for mode, values in [
            ("english", [1, 1, 0, 1, 0, 1, 0]), ("multilingual", [0, 1, 1, 0, 1, 0, 1])
        ]
    }
    reports["english"]["rows"].reverse()
    return english, other, reports


def test_paired_groups(driver):
    result = driver.grouped(*pairs())
    for group, differences in [
        ("English", [1, 0, -1]), ("tag: all", [1, 0, -1]), ("tag: overlap", [1, 0])
    ]:
        row = result[group]
        assert row["n"] == len(differences)
        assert (row["gain"], row["lower"], row["upper"]) == driver.bootstrap(differences)
    for code, gain in [("uk", 1), ("de", -1), ("fr", 1), ("es", -1)]:
        assert result[f"language: {code}"]["gain"] == gain


@pytest.mark.parametrize("duplicate", [True, False])
def test_reject_unpaired_rows(driver, duplicate):
    english, other, reports = pairs()
    rows = reports["english"]["rows"]
    if duplicate:
        rows.append(rows[0])
    else:
        rows.pop()
    with pytest.raises(ValueError):
        driver.grouped(english, other, reports)


@pytest.mark.parametrize("lower", [-0.020001, -0.02, -0.019999])
def test_report_lower_bound(driver, lower):
    groups = driver.grouped(*pairs())
    groups["English"]["lower"] = lower
    metadata = dict.fromkeys(("date", "platform", "python", "translator", "adapter", "embedder"), "fake")
    metadata.update(commands=driver.COMMANDS, packages={})
    report = driver.render({"metadata": metadata, "runs": {"hash": groups}})
    intro = report.split("\n\n")[1]
    assert ("below -0.02" in intro) == (lower < -0.02)
    assert "default" in intro


@pytest.mark.parametrize("mode", ["english", "multilingual"])
def test_floor_boundary(driver, mode):
    baseline = {"English": {"english": 0.8, "multilingual": 0.8}}
    actual = {"English": {**baseline["English"], mode: 0.78}}
    driver.check_floors(actual, baseline)
    actual["English"][mode] = 0.779999
    with pytest.raises(ValueError, match=mode):
        driver.check_floors(actual, baseline)
    with pytest.raises(ValueError):
        driver.check_floors(actual, {})
    del baseline["English"][mode]
    with pytest.raises(KeyError):
        driver.check_floors(actual, baseline)


def test_hash_replay_floor(driver):
    report = json.loads(driver.AUDIT.with_suffix(".json").read_text())
    assert driver.AUDIT.with_suffix(".md").read_text() == driver.render(report)
    assert report["runs"]["model2vec"]["English"]["n"] == 240
    actual = driver.run(driver.CORPUS, driver.REPLIES, record=False)
    driver.check_floors(actual, report["runs"]["hash"])
