import json
from dataclasses import replace

import pytest

from mnv import role_contracts
from mnv.answer import answer_result
from mnv.answer_eval import calls, score_row, valid_row
from mnv.config import load_config
from mnv.eval import EvalError
from mnv.find import FindHit
from mnv.retrieval_eval import _text, aggregate, read_gold


def _hit(collection, text, key="same"):
    return FindHit(
        collection=collection, item_type="window", item_id=key, fused=0.03,
        vector_score=0.7, keyword_matched=True, meeting_id="launch", title="Launch",
        date=None, start_seconds=1, speakers=("Ada",), text=text,
    )


ROW = {"qid": "q", "query": "When?", "relevant": [{"meeting_id": "launch", "first": 2, "last": 3}]}


def test_sent_context_and_citations(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = load_config(environ={})
    config = replace(config, answer=replace(config.answer, max_context_tokens=3))
    hits = [_hit("a", "first"), _hit("b", "second"), _hit("a", "third", "other"), _hit("b", "excluded", "last")]
    monkeypatch.setattr("mnv.answer.find", lambda *a, **kw: hits)
    positions = {"a": {("window", "same"): (1, 2), ("window", "other"): (3, 4)},
                 "b": {("window", "same"): (4, 5)}}

    def recorded(config, role, messages, schema, **kw):
        prompt = messages[0]["content"]
        if role == "answer":
            assert "ID: hit-1\nfirst" in prompt and "ID: hit-2\nsecond" in prompt
            assert "third" in prompt and "excluded" not in prompt
            return {"claims": [{"text": "combined", "citations": ["hit-2", "hit-1", "hit-2"]}]}
        assert role == "judge" and "Rubric: supported" in prompt
        assert prompt.count("second") == 1 and prompt.index("second") < prompt.index("first")
        assert "third" not in prompt and "excluded" not in prompt
        return {"verdict": 1, "reason": "Both sources agree."}

    monkeypatch.setattr(role_contracts, "chat_role_json", recorded)
    result = answer_result(config, [], ROW["query"])
    assert result.evidence == [["second", "first"]]
    assert [c["collection"] for c in result.public["claims"][0]["citations"]] == ["b", "a"]
    metrics = score_row(ROW, config, [], positions)
    assert metrics["context_precision"] == pytest.approx(2 / 3)
    assert metrics["faithfulness"] == 1


def test_early_abstention(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = load_config(environ={})
    monkeypatch.setattr("mnv.answer.find", lambda *a, **kw: [])
    monkeypatch.setattr(role_contracts, "chat_role_json", lambda *a, **kw: pytest.fail("unexpected call"))
    assert score_row(ROW, config, [], {}) == {
        "context_precision": None, "faithfulness": None, "correctness": None,
        "abstention_accuracy": None, "false_abstention": 1,
    }


@pytest.mark.parametrize("support", [True, False])
@pytest.mark.parametrize("correctness", [0, 0.5, 1])
def test_judgments(tmp_path, monkeypatch, support, correctness):
    path = tmp_path / "mnv.yaml"
    path.write_text(
        "models: {classify: {type: command, argv: [fake]}}\n"
        f"answer: {{support_check: {str(support).lower()}}}"
    )
    config = load_config(path, environ={})
    monkeypatch.setattr("mnv.answer.find", lambda *a, **kw: [_hit("a", "evidence")])
    positions = {"a": {("window", "same"): (1, 3)}}
    seen = []

    def recorded(config, role, messages, schema, **kw):
        prompt = messages[0]["content"]
        seen.append(role)
        if role == "answer":
            return {"claims": [
                {"text": "one", "citations": ["same"]},
                {"text": "two", "citations": ["same"]},
                {"text": "three", "citations": ["same"]},
            ]}
        if role == "classify":
            return {"p_yes": 0}
        if "Rubric: correct" in prompt:
            assert "Statement: one\ntwo\nthree" in prompt
            assert "reference" in prompt and "evidence" not in prompt.split("_BEGIN>>>")[1]
            return {"verdict": correctness, "reason": "scripted"}
        assert "Rubric: supported" in prompt and "evidence" in prompt
        return {"verdict": int("Statement: three" not in prompt), "reason": "scripted"}

    monkeypatch.setattr(role_contracts, "chat_role_json", recorded)
    result = score_row(dict(ROW, reference_answer="reference"), config, [], positions)
    assert result["correctness"] == correctness
    assert result["faithfulness"] == pytest.approx(2 / 3)
    assert seen.count("classify") == (3 if support else 0)
    assert seen.count("judge") == 4
    report = {"stage": "answer", "n": 1, "config_hash": "test", "metrics": result,
              "excluded": {name: int(value is None) for name, value in result.items()}}
    assert "faithfulness: 0.67" in _text(report)


def test_abstention_and_exclusions(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = load_config(environ={})
    monkeypatch.setattr("mnv.answer.find", lambda *a, **kw: [_hit("a", "evidence")])
    positions = {"a": {("window", "same"): (2, 3)}}
    judgments = []

    def recorded(config, role, messages, schema, **kw):
        prompt = messages[0]["content"]
        if role == "answer":
            claims = [{"text": "unresolved", "citations": ["same", "missing"]}]
            if "Question: answer" in prompt:
                claims.append({"text": "resolved", "citations": ["same"]})
            return {"claims": claims}
        judgments.append(prompt)
        return {"verdict": 1, "reason": "scripted"}

    monkeypatch.setattr(role_contracts, "chat_role_json", recorded)
    gold = [
        dict(ROW, query="answer"), dict(ROW, query="abstain", reference_answer="expected"),
        dict(ROW, query="answer", relevant=[]), dict(ROW, query="abstain", relevant=[]),
    ]
    rows = [score_row(row, config, [], positions) for row in gold]
    assert [row["faithfulness"] for row in rows] == [0.5, None, 0.5, None]
    assert [row["false_abstention"] for row in rows] == [0, 1, None, None]
    assert [row["abstention_accuracy"] for row in rows] == [None, None, 0, 1]
    assert [row["correctness"] for row in rows] == [None, 1, None, None]
    assert len(judgments) == 3
    assert all("unresolved" not in prompt for prompt in judgments)
    assert "Rubric: correct" in judgments[1] and "expected" in judgments[1]
    metrics, excluded = aggregate(rows)
    assert metrics == {
        "context_precision": 0.5, "faithfulness": 0.5, "correctness": 1,
        "abstention_accuracy": 0.5, "false_abstention": 0.5,
    }
    assert excluded == {
        "context_precision": 0, "faithfulness": 2, "correctness": 3,
        "abstention_accuracy": 2, "false_abstention": 2,
    }
    assert calls(gold, config, []) == {"answer": 4, "judge": "one per claim"}
    assert len(judgments) == 3


@pytest.mark.parametrize("value", [None, 1, [], {}])
def test_invalid_reference(tmp_path, value):
    path = tmp_path / "gold.jsonl"
    path.write_text(json.dumps(ROW) + "\n" + json.dumps(dict(ROW, reference_answer=value)))
    with pytest.raises(EvalError, match="invalid gold line 2"):
        read_gold(path, valid_row)


def test_gold_unicode(tmp_path):
    path = tmp_path / "gold.jsonl"
    valid = json.dumps(dict(ROW, reference_answer="😀")) + "\n"
    path.write_text(valid * 2)
    assert read_gold(path, valid_row)[0]["reference_answer"] == "😀"
    path.write_text(valid * 2 + json.dumps(dict(ROW, reference_answer="\ud800")))
    with pytest.raises(EvalError, match="invalid gold line 3"):
        read_gold(path, valid_row)
