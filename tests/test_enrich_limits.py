"""Exercise configured budgets and provider limit stops through the offline CLI."""

import json

import pytest
import yaml
from test_enrich_cli import FIXTURES, REPLIES, calls, setup_project
from test_enrich_publication import read_notes

from mnv.cli import main
from mnv.config import ConfigError, load_config
from mnv.embeddings import HashEmbedder
from mnv.enrich import segment_prompt
from mnv.enrich_store import read_meetings
from mnv.providers import ProviderError
from mnv.windows import token_count

TOPICS = (FIXTURES.parent / "topics.txt").read_text().split("\n\n")[1:]
MEETINGS = {
    "2026-11-01.txt": "\n\n".join(TOPICS[:16]),
    "2026-11-02.txt": "\n\n".join(TOPICS[8:24]),
    "2026-11-03.txt": "\n\n".join(TOPICS[:8] + TOPICS[16:24]),
}
SINGLE = {
    "a.txt": "Anna: Finish the release.",
    "b.txt": "Omar: Prepare the manual.",
    "c.txt": "Priya: Review the report.",
}
SEGMENT, SUMMARY = REPLIES["segment"], REPLIES["meeting"]


def set_limits(tmp_path, **limits):
    path = tmp_path / "mnv.yaml"
    config = yaml.safe_load(path.read_text())
    config["enrich"] = limits
    path.write_text(yaml.safe_dump(config))


def assert_attempts(tmp_path, out, first=0):
    prompts = calls(tmp_path)[first:]
    assert f"Summarize attempts: {len(prompts)} calls, {sum(map(token_count, prompts))} input tokens" in out


def test_call_limit_and_resume(tmp_path, monkeypatch, capsys, offline_network):
    store = setup_project(tmp_path, monkeypatch, capsys, MEETINGS, [SEGMENT, SEGMENT, SUMMARY] * 3)
    meetings = read_meetings(store)
    assert [len(m.segments) for m in meetings] == [2, 2, 2]
    set_limits(tmp_path, max_calls=4)
    assert main(["enrich"]) == 0
    output = capsys.readouterr()
    assert "stopped at configured limit enrich.max_calls" in output.out
    assert output.err == ""
    assert len(calls(tmp_path)) == 3
    assert_attempts(tmp_path, output.out)
    assert [row[0] for row in read_notes(store)[1]] == [meetings[0].meeting_id]

    set_limits(tmp_path)
    assert main(["enrich"]) == 0
    assert_attempts(tmp_path, capsys.readouterr().out, first=3)
    assert len(calls(tmp_path)) == 9
    assert [row[0] for row in read_notes(store)[1]] == [m.meeting_id for m in meetings]

    set_limits(tmp_path, max_calls=0, max_tokens=0)
    assert main(["enrich"]) == 0
    assert "Summarize attempts: 0 calls, 0 input tokens" in capsys.readouterr().out
    assert len(calls(tmp_path)) == 9


def test_token_admission_stops_before_later_smaller_meeting(tmp_path, monkeypatch, capsys, offline_network):
    files = {"a.txt": MEETINGS["2026-11-01.txt"], "b.txt": SINGLE["b.txt"]}
    store = setup_project(tmp_path, monkeypatch, capsys, files, [])
    meetings = read_meetings(store)
    estimates = [sum(token_count(segment_prompt(m, s)["content"]) for s in m.segments)
                 + 92 * len(m.segments) for m in meetings]
    assert estimates[0] > estimates[1]
    set_limits(tmp_path, max_tokens=estimates[1])
    before = store.read_bytes()
    assert main(["enrich"]) == 0
    assert "a: stopped at configured limit enrich.max_tokens" in capsys.readouterr().out
    assert store.read_bytes() == before
    assert calls(tmp_path) == []


def test_correction_denied_after_admission(tmp_path, monkeypatch, capsys, offline_network):
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": SINGLE["a.txt"]},
                          [SEGMENT, {}, SUMMARY])
    set_limits(tmp_path, max_calls=2)
    before = store.read_bytes()
    assert main(["enrich"]) == 0
    output = capsys.readouterr()
    assert "stopped at configured limit enrich.max_calls" in output.out
    assert output.err == ""
    assert len(calls(tmp_path)) == 2
    assert_attempts(tmp_path, output.out)
    assert store.read_bytes() == before
    assert len(list((tmp_path / ".mnv" / "enrich-cache").glob("*.json"))) == 1

    # The valid segment was cached. Only the summary is attempted on resume.
    set_limits(tmp_path, max_calls=1)
    assert main(["enrich"]) == 0
    assert len(calls(tmp_path)) == 3
    assert_attempts(tmp_path, capsys.readouterr().out, first=2)
    assert read_notes(store)[1] == [("a", SUMMARY["summary"])]


def test_usage_limit_retains_finished_meetings_and_cache(tmp_path, monkeypatch, capsys, offline_network):
    store = setup_project(tmp_path, monkeypatch, capsys, SINGLE,
                          [SEGMENT, SUMMARY, {**SEGMENT, "title": "Manual"}, 75, SUMMARY,
                           {**SEGMENT, "title": "Report"}, SUMMARY])
    script = tmp_path / "fake_summarize.py"
    script.write_text(script.read_text().replace("print(json.dumps(reply))",
        "if isinstance(reply, int):\n    sys.exit(reply)\nprint(json.dumps(reply))"))
    assert main(["enrich"]) == 1
    output = capsys.readouterr()
    assert "b: stopped at provider usage limit (command exit code 75)" in output.err
    assert len(calls(tmp_path)) == 4
    assert_attempts(tmp_path, output.out)
    assert read_notes(store)[1] == [("a", SUMMARY["summary"])]
    assert main(["enrich"]) == 0
    assert len(calls(tmp_path)) == 7
    assert_attempts(tmp_path, capsys.readouterr().out, first=4)
    assert read_notes(store)[1] == [(name, SUMMARY["summary"]) for name in "abc"]


def test_prior_failure_takes_precedence_over_configured_cap(tmp_path, monkeypatch, capsys, offline_network):
    store = setup_project(tmp_path, monkeypatch, capsys, SINGLE, [{}, {}])
    set_limits(tmp_path, max_calls=3)
    assert main(["enrich"]) == 1
    output = capsys.readouterr()
    assert "a#s01" in output.err
    assert "b: stopped at configured limit enrich.max_calls" in output.out
    assert len(calls(tmp_path)) == 2
    assert read_notes(store)[1] == []


@pytest.mark.parametrize("key", ["max_calls", "max_tokens"])
@pytest.mark.parametrize("value", [True, -1, 2.5, "four", []])
def test_limit_config_rejects_invalid_values(tmp_path, key, value):
    path = tmp_path / "mnv.yaml"
    path.write_text(yaml.safe_dump({"enrich": {key: value}}))
    with pytest.raises(ConfigError, match=f"enrich.{key}"):
        load_config(path, environ={})


def test_limit_config_environment_and_unlimited(tmp_path):
    path = tmp_path / "mnv.yaml"
    path.write_text(yaml.safe_dump({"enrich": {"max_calls": 4, "max_tokens": 5}}))
    config = load_config(path, environ={"MNV_ENRICH__MAX_CALLS": "0",
                                       "MNV_ENRICH__MAX_TOKENS": "null"})
    assert config.enrich.max_calls == 0 and config.enrich.max_tokens is None
    path.write_text(json.dumps({"enrich": {"max_call": 4}}))
    with pytest.raises(ConfigError, match="enrich.max_call"):
        load_config(path, environ={})


def test_token_cap_checks_actual_correction_input(tmp_path, monkeypatch, capsys, offline_network):
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": SINGLE["a.txt"]}, [{}])
    meeting, = read_meetings(store)
    estimate = token_count(segment_prompt(meeting, meeting.segments[0])["content"]) + 92
    set_limits(tmp_path, max_calls=10, max_tokens=estimate)
    before = store.read_bytes()
    assert main(["enrich"]) == 0
    output = capsys.readouterr()
    assert "stopped at configured limit enrich.max_tokens" in output.out
    assert output.err == ""
    assert len(calls(tmp_path)) == 1
    assert token_count(calls(tmp_path)[0]) <= estimate
    assert_attempts(tmp_path, output.out)
    assert store.read_bytes() == before


def test_embedding_limit_stops_before_next_meeting(tmp_path, monkeypatch, capsys, offline_network):
    store = setup_project(tmp_path, monkeypatch, capsys, SINGLE, [SEGMENT, SUMMARY] * 3)
    before = store.read_bytes()

    def exhausted(*_args):
        raise ProviderError("embedding quota exhausted", status_code=402)

    monkeypatch.setattr(HashEmbedder, "embed", exhausted)
    assert main(["enrich"]) == 1
    assert len(calls(tmp_path)) == 2
    assert "a: stopped at provider usage limit (HTTP 402)" in capsys.readouterr().err
    assert store.read_bytes() == before
