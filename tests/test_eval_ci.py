"""Run the judged stages offline with a reproducible, enriched hash index."""

import json
from pathlib import Path

import pytest

from mnv import role_chat
from mnv.cli import main
from mnv.config import ROLE_DEFAULTS, AnswerSettings
from mnv.embeddings import get_embedder
from mnv.enrich_items import Item
from mnv.enrich_store import publish_notes, read_meetings
from mnv.store import STORE_FILE

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/eval"
REPLAY = FIXTURES / "replay"
STAGES = ("answer", "summary", "extraction")
SUMMARY = "The verification link is valid for 24 hours."


def command(stage, replay=REPLAY):
    return ["eval", stage, "--gold", str(FIXTURES / f"{stage}-gold.jsonl"), "--replay", str(replay)]


@pytest.fixture
def index(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    Path("launch.txt").write_text(f"[00:00:01] Ada: {SUMMARY}\n")
    for name in ("a", "b"):
        Path(f"{name}.yaml").write_text(
            f"index_dir: {name}\n"
            "language: {mode: multilingual}\n"
            "models:\n"
            "  embed: {type: hash}\n"
            "  answer: {type: command, argv: [scripted-answer]}\n"
            "  judge: {type: command, argv: [scripted-judge]}\n"
        )
        assert main(["--config", f"{name}.yaml", "ingest", "launch.txt", "--embedder", "hash", "--store", name]) == 0
        store = Path(name) / STORE_FILE
        meeting, = read_meetings(store)
        segment, = meeting.segments
        item = Item("quote-1", segment.segment_id, "quote", 1, 1, "Ada", {}, SUMMARY)
        publish_notes(store, meeting, [{"title": "Launch", "summary": SUMMARY}], SUMMARY,
                      get_embedder("hash"), [item], "synthetic")
    monkeypatch.setenv("MNV_CONFIG", "a.yaml")
    capsys.readouterr()

    def forbidden(*args, **kwargs):
        pytest.fail("replay constructed a provider")

    monkeypatch.setattr(role_chat, "OpenAIProvider", forbidden)
    monkeypatch.setattr(role_chat, "CommandProvider", forbidden)


@pytest.mark.parametrize("stage", STAGES)
def test_offline_stage(index, stage, capsys):
    args = command(stage)
    assert main([*args, "--json"]) == 0
    report = json.loads(capsys.readouterr().out)
    keys = {"stage", "config_hash", "n", "excluded", "metrics", "rows"}
    if stage == "answer":
        keys.add("translate_provider")
        assert report["translate_provider"] == "local"
    assert report.keys() == keys
    assert report["stage"] == stage
    assert len(bytes.fromhex(report["config_hash"])) == 32
    assert report["n"] == len(report["rows"]) > 0
    metrics = report["metrics"]
    if stage == "answer":
        assert metrics["faithfulness"] == metrics["correctness"] == 1
        assert metrics["abstention_accuracy"] == 1
        assert metrics["false_abstention"] == 0
        assert report["excluded"]["faithfulness"] == report["excluded"]["correctness"] == 1
    elif stage == "summary":
        assert metrics == {"coverage": 1, "faithfulness": 1}
    else:
        assert metrics["micro_f1"] == metrics["quote_f1"] == 1

    assert main([*args, "--limit", "1"]) == 0
    text = capsys.readouterr().out
    assert f"{stage}: 1 rows" in text
    assert "excluded:" in text
    assert main([*args, "--dry-run", "--json"]) == 0
    calls = json.loads(capsys.readouterr().out)["calls"]
    if stage == "answer":
        assert calls["judge"] == "one per claim"
    elif stage == "summary":
        assert calls["judge"] == 2
    else:
        assert not any(calls.values())


def test_answer_dry_run_across_stores(two_collections, capsys, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("dry run called a provider")

    monkeypatch.setattr("mnv.answer.find", unexpected)
    monkeypatch.setattr(role_chat, "chat_role_json", unexpected)
    assert main([*command("answer"), "--dry-run", "--json"]) == 0
    calls = json.loads(capsys.readouterr().out)["calls"]
    assert calls["embed"] == 4
    assert calls["judge"] == "one per claim"
    assert calls["judge_correctness"] == 1


@pytest.mark.parametrize("stage", STAGES)
def test_compare(index, stage, capsys):
    args = [*command(stage), "--compare", "a.yaml", "b.yaml"]
    assert main([*args, "--json"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["a"]["config_hash"] != result["b"]["config_hash"]
    assert result["a"]["metrics"] == result["b"]["metrics"]
    assert all(value == 0 for value in result["difference"].values())
    assert main(args) == 0
    text = capsys.readouterr().out
    assert "B minus A" in text
    if stage == "answer":
        assert "translate_provider | local | local |" in text
    Path("b.yaml").write_text("index_dir: absent\n")
    assert main(args) == 1
    out, err = capsys.readouterr()
    assert not out and "b.yaml" in err and len(err.splitlines()) == 1
    assert not Path("absent").exists()


@pytest.mark.parametrize("stage", STAGES)
def test_bad_gold(index, stage, capsys):
    first = (FIXTURES / f"{stage}-gold.jsonl").read_text().splitlines()[0]
    Path("bad").write_text(f"{first}\n{first}\n{{}}\n")
    assert main(["eval", stage, "--gold", "bad"]) == 1
    out, err = capsys.readouterr()
    assert not out and "line 3" in err and len(err.splitlines()) == 1


def test_missing_answer_reply(index, capsys):
    first, *rest = (REPLAY / "replies.jsonl").read_text().splitlines(keepends=True)
    Path("partial").mkdir()
    Path("partial/replies.jsonl").write_text("".join(rest))
    assert main(command("answer", "partial")) == 1
    out, err = capsys.readouterr()
    assert not out and "answer" in err and json.loads(first)["key"] in err


def test_milestone_configuration():
    text = (ROOT / "README.md").read_text()
    for name, value in vars(AnswerSettings()).items():
        default = "off" if value is None or value is False else value
        modes = " (modes: `off`, `classify`, `local`)" if name == "rerank" else ""
        assert f"| `answer.{name}` | — | Any | `{default}`{modes} |" in text
    for role in ("answer", "judge", "classify", "translate"):
        assert f"`{role}`" in text.partition("Chat means")[2].partition(".")[0]
        assert f"| `models.{role}` | — | Any | `{ROLE_DEFAULTS[role]}` |" in text
