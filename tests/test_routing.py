"""Routing conditions and the classify pre-score (COL-001 Condition forms, COL-002, D-07 to D-09).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md

Every test syncs a folder source `team`, runs `mnv build`, and reads the manifest `routing`
rows and the store meeting ids. Stores are read only inside `closing(...)` (39-RESEARCH
Pitfall 1).
"""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

import duckdb
import pytest
import yaml

from mnv.cli import main
from mnv.config import load_config
from mnv.docx_text import docx_lines
from mnv.ingest import transcript_text
from mnv.manifest import open_manifest
from mnv.routing import route_manifest

FORMATS = Path(__file__).resolve().parent / "fixtures" / "formats"
COLLECTIONS = {"eng": {"description": "Engineering work."}, "finance": {}}
ENG_TEXT = "Engineering work."
FINANCE_TEXT = "Money and invoices."
DESCRIBED = {"eng": {"description": ENG_TEXT}, "finance": {"description": FINANCE_TEXT}}
UNMATCHED = "misc/2026-03-02 planning.txt"
UNMATCHED_ID = "2026-03-02-planning"
# About 9,000 characters of speaker lines before anything that a test looks for.
FILLER = "".join(f"Ada: Filler line number {i:03d} about the roadmap.\n" for i in range(200))


def _setup(
    tmp_path: Path,
    monkeypatch,
    rules: list[dict],
    files: dict[str, str | bytes],
    *,
    collections: dict | None = None,
    models: dict | None = None,
    routing: dict | None = None,
) -> None:
    """Write mnv.yaml and the files under meetings/ (keys are paths inside the source)."""
    monkeypatch.chdir(tmp_path)
    document = {
        "sources": {"team": {"type": "folder", "path": "meetings"}},
        "collections": COLLECTIONS if collections is None else collections,
        "routing": {"rules": rules, **(routing or {})},
    }
    if models is not None:
        document["models"] = models
    (tmp_path / "mnv.yaml").write_text(yaml.safe_dump(document), encoding="utf-8")
    for name, content in files.items():
        target = tmp_path / "meetings" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            target.write_bytes(content)
        else:
            target.write_text(content, encoding="utf-8")


def _run(capsys, *args: str) -> tuple[int, list[str], list[str]]:
    code = main(list(args))
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err.splitlines()


def _sync_and_build(capsys) -> tuple[int, list[str], list[str]]:
    code, _, err = _run(capsys, "sync")
    assert (code, err) == (0, [])
    return _run(capsys, "build")


def _routing(tmp_path: Path) -> dict[str, tuple]:
    """meeting id -> (decision, collection, basis, rule, reason)."""
    conn = sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")
    try:
        rows = conn.execute(
            "SELECT meeting_id, decision, collection, basis, rule, reason FROM routing"
        ).fetchall()
    finally:
        conn.close()
    return {row[0]: row[1:] for row in rows}


def _scores(tmp_path: Path, meeting_id: str) -> dict[str, float] | None:
    conn = sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")
    try:
        (scores,) = conn.execute(
            "SELECT scores FROM routing WHERE meeting_id = ?", (meeting_id,)
        ).fetchone()
    finally:
        conn.close()
    return None if scores is None else json.loads(scores)


def _cached_scores(tmp_path: Path) -> int:
    conn = sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")
    try:
        return conn.execute("SELECT COUNT(*) FROM classify_scores").fetchone()[0]
    finally:
        conn.close()


def _classify_models(fake_classify, scores: dict[str, float], **kwargs) -> dict:
    return {"embed": {"type": "hash"}, "classify": fake_classify.declaration(scores, **kwargs)}


def _question(description: str) -> str:
    return f"Does this meeting belong here: {description}?"


def _stored(tmp_path: Path, collection: str) -> set[str]:
    path = tmp_path / "index" / collection / "layers.duckdb"
    if not path.exists():
        return set()
    with closing(duckdb.connect(str(path), read_only=True)) as conn:
        return {row[0] for row in conn.execute("SELECT meeting_id FROM meetings").fetchall()}


def test_keywords_rule_routes_on_the_first_5000_characters(tmp_path, monkeypatch, capsys):
    """COL-001 "Condition forms": keywords is a case-insensitive pattern on 5,000 characters."""
    late = FILLER + "Bo: Please send the invoice today.\n"
    assert late.index("invoice") > 5000
    _setup(
        tmp_path,
        monkeypatch,
        [{"folder": "eng/", "collection": "eng"}, {"keywords": "invoice", "collection": "finance"}],
        {
            "eng/2026-02-02 standup.txt": "Ada: The invoice service is down.\n",
            "misc/2026-02-03 a.txt": "Ada: Good morning.\nBo: The INVOICE went out late.\n",
            "misc/2026-02-04 b.txt": late,
        },
    )

    code, out, err = _sync_and_build(capsys)

    assert (code, err) == (0, [])
    routing = _routing(tmp_path)
    # Rule 1 decides first, although the eng file mentions an invoice too.
    assert routing["2026-02-02-standup"] == ("collection", "eng", "rule", 1, "rule 1")
    assert routing["2026-02-03-a"] == ("collection", "finance", "rule", 2, "rule 2")
    assert routing["2026-02-04-b"] == ("hold", None, "none", None, "no rule matched")
    assert _stored(tmp_path, "finance") == {"2026-02-03-a"}
    assert out[-1] == "held: 1"


def test_participants_rule_matches_any_speaker(tmp_path, monkeypatch, capsys):
    """D-07: a participants pattern matches when any speaker matches it, ignoring case."""
    _setup(
        tmp_path,
        monkeypatch,
        [{"participants": "^dana$", "collection": "eng"}],
        {
            "misc/2026-02-05 with dana.txt": "Ada: Hello all.\nDANA: Hi Ada.\n",
            "misc/2026-02-06 without.txt": "Ada: Hello all.\nBo: Hi Ada, Dana is out.\n",
        },
    )

    code, _, err = _sync_and_build(capsys)

    assert (code, err) == (0, [])
    routing = _routing(tmp_path)
    assert routing["2026-02-05-with-dana"] == ("collection", "eng", "rule", 1, "rule 1")
    # The name in the text is not a speaker, so it does not match.
    assert routing["2026-02-06-without"] == ("hold", None, "none", None, "no rule matched")
    assert _stored(tmp_path, "eng") == {"2026-02-05-with-dana"}


def test_transcript_text_follows_the_reader():
    """Resolution 2 (refines D-08): the text is what the chosen reader reads, not raw bytes."""
    lines = "Ada: Hello there.\nBo: Fine, thanks.\n"
    raw = lines.encode("utf-16")
    assert raw.startswith((b"\xff\xfe", b"\xfe\xff"))
    assert transcript_text(raw, filename="call.txt") == lines

    docx = (FORMATS / "document.docx").read_bytes()
    expected = "\n".join(docx_lines(docx))
    assert transcript_text(docx, filename="document.docx") == expected
    assert transcript_text(docx, format="docx") == expected

    whisper = transcript_text((FORMATS / "whisper.json").read_bytes(), filename="whisper.json")
    assert whisper == (
        "Good afternoon, this is the vendor review.\n"
        "We compare three offers today.\n"
        "The second offer is cheaper.\n"
        "Then we pick the second one."
    )
    assert "segments" not in whisper
    assert "{" not in whisper


def test_keywords_never_match_json_syntax(tmp_path, monkeypatch, capsys):
    """Resolution 2: a Whisper JSON file is matched on its segment texts only."""
    _setup(
        tmp_path,
        monkeypatch,
        [{"keywords": "segments", "collection": "eng"}],
        {"misc/2026-02-07 vendor review.json": (FORMATS / "whisper.json").read_bytes()},
    )

    code, _, err = _sync_and_build(capsys)

    assert (code, err) == (0, [])
    assert _routing(tmp_path) == {
        "2026-02-07-vendor-review": ("hold", None, "none", None, "no rule matched")
    }
    assert _stored(tmp_path, "eng") == set()


def _score_unmatched(
    tmp_path, monkeypatch, capsys, fake_classify, eng: float, finance: float, **kwargs
) -> tuple[int, list[str], list[str]]:
    """Route one unmatched file with the given eng and finance scores."""
    _setup(
        tmp_path,
        monkeypatch,
        [{"folder": "eng/", "collection": "eng"}],
        {UNMATCHED: "Ada: We planned the next quarter.\nBo: Agreed.\n"},
        collections=kwargs.pop("collections", DESCRIBED),
        models=_classify_models(fake_classify, {ENG_TEXT: eng, FINANCE_TEXT: finance}),
        **kwargs,
    )
    return _sync_and_build(capsys)


def test_confident_score_routes_to_best_collection(tmp_path, monkeypatch, capsys, fake_classify):
    """COL-002 "A confident score": 0.92 for eng and 0.10 for finance routes to eng."""
    code, out, err = _score_unmatched(tmp_path, monkeypatch, capsys, fake_classify, 0.92, 0.10)

    assert (code, err) == (0, [])
    assert _routing(tmp_path)[UNMATCHED_ID] == ("collection", "eng", "score", None, "classify")
    assert _scores(tmp_path, UNMATCHED_ID) == {"eng": 0.92, "finance": 0.1}
    assert _stored(tmp_path, "eng") == {UNMATCHED_ID}
    assert not any(line.startswith("held:") for line in out)


def test_unsure_score_holds_with_both_scores(tmp_path, monkeypatch, capsys, fake_classify):
    """COL-002 "An unsure score": 0.85 and 0.75 hold the file and keep both scores."""
    code, out, err = _score_unmatched(tmp_path, monkeypatch, capsys, fake_classify, 0.85, 0.75)

    assert (code, err) == (0, [])
    assert _routing(tmp_path)[UNMATCHED_ID] == (
        "hold", None, "score", None, "classify not confident"
    )
    assert _scores(tmp_path, UNMATCHED_ID) == {"eng": 0.85, "finance": 0.75}
    assert _stored(tmp_path, "eng") == _stored(tmp_path, "finance") == set()
    assert out[-1] == "held: 1"


@pytest.mark.parametrize(
    ("eng", "finance", "options", "expected"),
    [
        (0.9, 0.7, {}, "eng"),
        (0.8, 0.1, {}, "eng"),
        # 0.85 - 0.65 is 0.19999999999999996 in floats: the 1e-9 tolerance accepts it.
        (0.85, 0.65, {}, "eng"),
        (0.79, 0.1, {}, None),
        (0.95, 0.76, {}, None),
        # One described collection: the next score is 0.0 (resolution 4).
        (0.85, 0.0, {"collections": COLLECTIONS}, "eng"),
        (0.85, 0.1, {"routing": {"classify_threshold": 0.9}}, None),
    ],
)
def test_threshold_and_margin_edges(
    tmp_path, monkeypatch, capsys, fake_classify, eng, finance, options, expected
):
    """COL-002: best >= routing.classify_threshold and at least 0.2 above the next."""
    code, _, err = _score_unmatched(
        tmp_path, monkeypatch, capsys, fake_classify, eng, finance, **options
    )

    assert (code, err) == (0, [])
    decision = _routing(tmp_path)[UNMATCHED_ID]
    if expected is None:
        assert decision == ("hold", None, "score", None, "classify not confident")
    else:
        assert decision == ("collection", expected, "score", None, "classify")
    described = ["eng"] if "collections" in options else ["eng", "finance"]
    assert sorted(_scores(tmp_path, UNMATCHED_ID)) == described


def test_only_described_collections_are_scored_with_the_spec_question(
    tmp_path, monkeypatch, capsys, fake_classify
):
    """COL-002: one prompt per described collection, on the first 5,000 characters only."""
    _setup(
        tmp_path,
        monkeypatch,
        [],
        {UNMATCHED: FILLER + "Bo: LATE-MARKER-7Q.\n"},
        collections={**DESCRIBED, "ops": {}},
        models=_classify_models(fake_classify, {ENG_TEXT: 0.5, FINANCE_TEXT: 0.5}),
    )

    code, _, err = _sync_and_build(capsys)

    assert (code, err) == (0, [])
    calls = fake_classify.calls()
    assert len(calls) == 2
    assert _question(ENG_TEXT) in calls[0]
    assert _question(FINANCE_TEXT) in calls[1]
    for prompt in calls:
        assert "Ada: Filler line number 000 about the roadmap." in prompt
        assert "LATE-MARKER-7Q" not in prompt
    assert _scores(tmp_path, UNMATCHED_ID) == {"eng": 0.5, "finance": 0.5}


def test_rule_and_person_decided_files_are_never_scored(
    tmp_path, monkeypatch, capsys, fake_classify
):
    """COL-003: a file decided by a rule or a person is never sent to classify."""
    _setup(
        tmp_path,
        monkeypatch,
        [{"folder": "eng/", "collection": "eng"}],
        {
            "eng/2026-03-03 standup.txt": "Ada: RULE-MARKER deploy is green.\n",
            UNMATCHED: "Ada: PERSON-MARKER budget talk.\n",
        },
        collections=DESCRIBED,
        models=_classify_models(fake_classify, {ENG_TEXT: 0.92, FINANCE_TEXT: 0.1}),
    )
    assert _run(capsys, "sync")[0] == 0
    conn = sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")
    try:
        conn.execute("INSERT INTO person_decisions VALUES (?, 'finance', 't')", (UNMATCHED_ID,))
        conn.commit()
    finally:
        conn.close()

    code, _, err = _run(capsys, "build")

    assert (code, err) == (0, [])
    assert fake_classify.calls() == []
    routing = _routing(tmp_path)
    assert routing["2026-03-03-standup"] == ("collection", "eng", "rule", 1, "rule 1")
    assert routing[UNMATCHED_ID] == ("collection", "finance", "person", None, "person")


def test_classify_off_holds_without_calls(tmp_path, monkeypatch, capsys, fake_classify):
    """COL-001 "Nothing matches": with classify off the file is held, no score is asked."""
    _setup(
        tmp_path,
        monkeypatch,
        [],
        {UNMATCHED: "Ada: We planned the next quarter.\n"},
        collections=DESCRIBED,
        models={"embed": {"type": "hash"}, "classify": "off"},
    )

    code, _, err = _sync_and_build(capsys)

    assert (code, err) == (0, [])
    assert fake_classify.calls() == []
    assert _routing(tmp_path)[UNMATCHED_ID] == ("hold", None, "none", None, "no rule matched")
    assert _scores(tmp_path, UNMATCHED_ID) is None


def test_classify_without_type_is_one_error_line(tmp_path, monkeypatch, capsys, fake_classify):
    """A classify mapping with no `type` is a configuration error before any file is read."""
    declaration = fake_classify.declaration({ENG_TEXT: 0.92})
    del declaration["type"]
    _setup(
        tmp_path,
        monkeypatch,
        [],
        {UNMATCHED: "Ada: We planned the next quarter.\n"},
        collections=DESCRIBED,
        models={"embed": {"type": "hash"}, "classify": declaration},
    )
    assert _run(capsys, "sync")[0] == 0

    code, out, err = _run(capsys, "build")

    assert (code, out) == (1, [])
    assert err == ["mnv: error: missing required key models.classify.type. Check mnv.yaml and retry."]
    assert fake_classify.calls() == []
    assert _routing(tmp_path) == {}


def test_classify_failure_holds_with_a_safe_reason(tmp_path, monkeypatch, capsys, fake_classify):
    """D-09: a provider error holds the file with its first line only; other files go on."""
    marker = "LEAK-MARKER-9Z"
    _setup(
        tmp_path,
        monkeypatch,
        [{"folder": "eng/", "collection": "eng"}],
        {
            "eng/2026-03-03 standup.txt": "Ada: The deploy is green.\n",
            UNMATCHED: f"Ada: {marker} the budget.\n",
        },
        collections=DESCRIBED,
        models=_classify_models(fake_classify, {ENG_TEXT: 0.92}, exit_code=3),
    )

    code, out, err = _sync_and_build(capsys)

    reason = "classify failed: classify command: exited with code 3"
    assert code == 1
    assert err == [f"mnv: error: {UNMATCHED_ID}: {reason}. Check the meeting and configuration."]
    assert _routing(tmp_path)[UNMATCHED_ID] == ("hold", None, "error", None, reason)
    assert _scores(tmp_path, UNMATCHED_ID) is None
    # The command did receive the text and echoed it, so the checks below can fail.
    assert len(fake_classify.calls()) == 1
    assert marker in fake_classify.calls()[0]
    assert all(marker not in line for line in out + err)
    assert _stored(tmp_path, "eng") == {"2026-03-03-standup"}
    assert out[-1] == "held: 1"


def test_scores_are_cached_by_file_and_question(tmp_path, monkeypatch, capsys, fake_classify):
    """COL-002 cache: scores are kept by file SHA-256 and question; routing writes nothing."""
    _score_unmatched(tmp_path, monkeypatch, capsys, fake_classify, 0.85, 0.75)
    assert len(fake_classify.calls()) == 2
    assert _cached_scores(tmp_path) == 2

    code, _, err = _run(capsys, "build")
    assert (code, err) == (0, [])
    assert len(fake_classify.calls()) == 2

    # A changed description is a new question: only that collection is scored again.
    document = yaml.safe_load((tmp_path / "mnv.yaml").read_text(encoding="utf-8"))
    document["collections"]["finance"]["description"] = "Budgets and costs."
    document["models"]["classify"] = fake_classify.declaration(
        {ENG_TEXT: 0.85, "Budgets and costs.": 0.75}
    )
    (tmp_path / "mnv.yaml").write_text(yaml.safe_dump(document), encoding="utf-8")
    config = load_config(tmp_path / "mnv.yaml")
    with closing(open_manifest(config.data_dir)) as conn:
        run = route_manifest(conn, config)
    # route_manifest itself writes nothing; the build saves the new score.
    assert len(run.new_scores) == 1
    assert run.new_scores[0][1] == _question("Budgets and costs.")
    assert _cached_scores(tmp_path) == 2
    assert len(fake_classify.calls()) == 3
    code, _, err = _run(capsys, "build")
    assert (code, err) == (0, [])
    assert len(fake_classify.calls()) == 4
    assert _cached_scores(tmp_path) == 3

    # A changed file has a new SHA-256: every described collection is scored again.
    (tmp_path / "meetings" / UNMATCHED).write_text("Ada: A new plan.\n", encoding="utf-8")
    assert _sync_and_build(capsys)[0] == 0
    assert len(fake_classify.calls()) == 6
    assert _cached_scores(tmp_path) == 5
