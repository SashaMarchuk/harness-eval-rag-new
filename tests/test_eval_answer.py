from dataclasses import replace

import pytest

from mnv import role_contracts
from mnv.answer import answer_result
from mnv.answer_eval import score_row
from mnv.config import load_config
from mnv.find import FindHit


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
