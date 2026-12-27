"""The `index_dir`, `collections`, `routing` and `duplicates` configuration keys (D-04 to D-06).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md
(COL-001 collection names and routing rules, COL-002 `routing.classify_threshold`, COL-004 and
COL-005 `duplicates.*`) and the CFG-001 `MNV_*` overrides of the scalar keys (resolution 3).
"""

import re
from pathlib import Path

import pytest
import yaml

from mnv.cli import main
from mnv.config import (
    CollectionConfig,
    ConfigError,
    DuplicateSettings,
    RoutingRule,
    load_config,
)

COLLECTIONS = {"eng": {"description": "Engineering work."}, "finance": {}}


def _load(tmp_path: Path, document: dict | str, environ: dict[str, str] | None = None):
    text = document if isinstance(document, str) else yaml.safe_dump(document)
    path = tmp_path / "mnv.yaml"
    path.write_text(text, encoding="utf-8")
    return load_config(path, environ={} if environ is None else environ)


def _with_rule(rule: dict) -> dict:
    """Three rules; the one under test is rule 2."""
    return {
        "collections": COLLECTIONS,
        "routing": {
            "rules": [
                {"folder": "eng/", "collection": "eng"},
                rule,
                {"source": "upload", "hold": True},
            ]
        },
    }


def test_collections_and_index_dir_load(tmp_path):
    config = _load(
        tmp_path,
        "collections:\n"
        "  eng: {description: Engineering work.}\n"
        "  finance: {}\n"
        "  ops: null\n",
    )

    assert config.collections == {
        "eng": CollectionConfig("eng", "Engineering work."),
        "finance": CollectionConfig("finance"),
        "ops": CollectionConfig("ops"),
    }
    assert config.collections["ops"].description is None
    assert config.index_dir == Path("index")
    assert config.routing.rules == ()
    assert config.routing.classify_threshold == 0.8
    assert _load(tmp_path, {"index_dir": "store/idx"}).index_dir == Path("store/idx")
    assert _load(tmp_path, {"routing": {"classify_threshold": 1}}).routing.classify_threshold == 1.0


@pytest.mark.parametrize(
    ("name", "accepted"),
    [
        ("Eng", False),
        ("-eng", False),
        ("en_g", False),
        ("a" * 64, False),
        # T-39-01: the name becomes a folder under index_dir.
        ("..", False),
        ("a/b", False),
        ("a.b", False),
        ("a" * 63, True),
        ("eng", False),  # equal to the credential value below
    ],
)
def test_collection_names_follow_the_col_001_pattern(tmp_path, name, accepted):
    document = {
        "sources": {
            "drive": {"type": "gdrive", "folder_ids": ["root"], "credentials_env": "TOKEN"}
        },
        "collections": {name: {}},
    }
    # Only for the credential case: TOKEN is declared and holds "eng", so that name is
    # a secret. Every other name is refused by the pattern alone.
    environ = {"TOKEN": "eng"} if name == "eng" else {}
    if name == "eng":
        assert list(_load(tmp_path, document).collections) == ["eng"]

    if accepted:
        assert list(_load(tmp_path, document, environ).collections) == [name]
        return
    with pytest.raises(ConfigError, match=r"^invalid collection name ") as caught:
        _load(tmp_path, document, environ)
    if name == "eng":
        assert "eng" not in str(caught.value)


def test_rules_load_in_order_with_compiled_name_patterns(tmp_path):
    config = _load(
        tmp_path,
        {
            "collections": COLLECTIONS,
            "routing": {
                "rules": [
                    {"folder": "eng/", "collection": "eng"},
                    {"source": "upload", "name": "weekly", "exclude": True},
                    {"name": "budget", "hold": True},
                ]
            },
        },
    )

    rules = config.routing.rules
    assert [(rule.number, rule.action, rule.collection) for rule in rules] == [
        (1, "collection", "eng"),
        (2, "exclude", None),
        (3, "hold", None),
    ]
    assert rules[0] == RoutingRule(1, "collection", "eng", folder="eng/")
    assert rules[1].source == "upload"
    assert rules[1].name.flags & re.IGNORECASE
    assert rules[1].name.search("WEEKLY sync.txt")
    assert not rules[2].name.search("WEEKLY sync.txt")


def test_participants_and_keywords_compile_ignoring_case(tmp_path):
    """COL-001 "Condition forms": participants and keywords are case-insensitive patterns."""
    config = _load(
        tmp_path,
        _with_rule({"participants": "^dana$", "keywords": "invoice", "collection": "eng"}),
    )

    rule = config.routing.rules[1]
    assert rule.participants.flags & re.IGNORECASE
    assert rule.keywords.flags & re.IGNORECASE
    assert rule.participants.search("DANA")
    assert rule.keywords.search("The INVOICE is late")


@pytest.mark.parametrize(
    ("rule", "message", "raw"),
    [
        ({"folder": "x/"}, "routing.rules[2] needs exactly one of collection, exclude, hold", None),
        (
            {"folder": "x/", "collection": "eng", "exclude": True},
            "routing.rules[2] needs exactly one of collection, exclude, hold",
            None,
        ),
        (
            {"folder": "x/", "collection": "eng", "speaker": "Anna"},
            "unknown key routing.rules[2].speaker",
            "Anna",
        ),
        (
            {"folder": "x/", "collection": "secret-team"},
            "routing.rules[2].collection names an unknown collection",
            "secret-team",
        ),
        ({"collection": "eng"}, "routing.rules[2] needs at least one condition", None),
        ({"folder": "x/", "exclude": False}, "routing.rules[2].exclude has an invalid value", None),
        ({"folder": "x/", "hold": "yes"}, "routing.rules[2].hold has an invalid value", "yes"),
        ({"folder": "", "collection": "eng"}, "routing.rules[2].folder has an invalid value", None),
        ({"name": "(", "collection": "eng"}, "routing.rules[2].name has an invalid value", "("),
        (
            {"participants": "(dana", "collection": "eng"},
            "routing.rules[2].participants has an invalid value",
            "(dana",
        ),
        (
            {"keywords": "[invoice", "collection": "eng"},
            "routing.rules[2].keywords has an invalid value",
            "[invoice",
        ),
        ({"keywords": "", "collection": "eng"}, "routing.rules[2].keywords has an invalid value", None),
    ],
)
def test_rule_errors_name_the_rule_number(tmp_path, rule, message, raw):
    with pytest.raises(ConfigError) as caught:
        _load(tmp_path, _with_rule(rule))

    text = str(caught.value)
    assert text == message
    assert "routing.rules[2]" in text
    if raw is not None:
        # D-05: a message names the key path, never the value or pattern.
        assert raw not in text


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("collections: []\n", "collections must be a mapping"),
        ("collections: {eng: [1]}\n", "collections.eng must be a mapping"),
        ("collections: {eng: {colour: blue}}\n", "unknown key collections.eng.colour"),
        (
            "collections: {eng: {description: ''}}\n",
            "collections.eng.description has an invalid value",
        ),
        ("routing: []\n", "routing must be a mapping"),
        ("routing: {order: first}\n", "unknown key routing.order"),
        ("routing: {rules: {}}\n", "routing.rules must be a list"),
        ("routing: {rules: [eng]}\n", "routing.rules[1] must be a mapping"),
        ("index_dir: ''\n", "index_dir has an invalid value"),
        *(
            (f"routing: {{classify_threshold: {value}}}\n",
             "routing.classify_threshold has an invalid value")
            for value in ("1.5", "-0.1", "true", "'0.8'", ".nan", ".inf", "null")
        ),
    ],
)
def test_collection_and_routing_shape_errors(tmp_path, text, message):
    with pytest.raises(ConfigError) as caught:
        _load(tmp_path, text)
    assert str(caught.value) == message


def test_bad_rule_is_one_error_line_on_build(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(
        yaml.safe_dump(
            {
                "collections": COLLECTIONS,
                "routing": {"rules": [{"folder": "x/", "collection": "eng", "hold": True}]},
            }
        ),
        encoding="utf-8",
    )

    code = main(["build"])

    captured = capsys.readouterr()
    assert code == 1
    assert captured.out == ""
    assert captured.err.splitlines() == [
        "mnv: error: routing.rules[1] needs exactly one of collection, exclude, hold. Check mnv.yaml and retry."
    ]
    assert not (tmp_path / "index").exists()


def test_unknown_collection_option_is_one_error_line(tmp_path, monkeypatch, capsys):
    """T-39-01: `--collection` must name a configured collection before any path is built."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(yaml.safe_dump({"collections": COLLECTIONS}), "utf-8")

    code = main(["build", "--collection", "../x"])

    captured = capsys.readouterr()
    assert code == 1
    assert captured.out == ""
    assert captured.err.splitlines() == ["mnv: error: unknown collection ../x. Choose a collection listed in mnv.yaml."]
    assert not (tmp_path / "index").exists()
    assert not (tmp_path / "x").exists()


def test_duplicate_settings_defaults_and_values(tmp_path):
    """D-06: duplicates.threshold 0.5, review_threshold 0.3 and source_priority [] by default."""
    assert _load(tmp_path, {}).duplicates == DuplicateSettings(0.5, 0.3, ())

    config = _load(
        tmp_path,
        {
            "duplicates": {
                "threshold": 0.6,
                "review_threshold": 0.2,
                "source_priority": ["notes", "recorder", "upload"],
            }
        },
    )

    assert config.duplicates == DuplicateSettings(0.6, 0.2, ("notes", "recorder", "upload"))
    assert isinstance(config.duplicates.source_priority, tuple)
    # Whole numbers count, and equal thresholds are allowed (review_threshold <= threshold).
    assert _load(tmp_path, {"duplicates": {"threshold": 1, "review_threshold": 1}}).duplicates == (
        DuplicateSettings(1.0, 1.0, ())
    )


@pytest.mark.parametrize(
    ("text", "message"),
    [
        *(
            (f"duplicates: {{threshold: {value}}}\n", "duplicates.threshold has an invalid value")
            for value in ("1.5", "-0.1", "true", "'0.5'", ".nan", "null")
        ),
        (
            "duplicates: {review_threshold: -0.1}\n",
            "duplicates.review_threshold has an invalid value",
        ),
        # review_threshold above threshold (0.5 by default).
        (
            "duplicates: {review_threshold: 0.6}\n",
            "duplicates.review_threshold has an invalid value",
        ),
        (
            "duplicates: {threshold: 0.4, review_threshold: 0.45}\n",
            "duplicates.review_threshold has an invalid value",
        ),
        *(
            (f"duplicates: {{source_priority: {value}}}\n",
             "duplicates.source_priority has an invalid value")
            for value in ("notes", "[1]", "[Bad.Name]", "[notes, notes]", "[[notes]]")
        ),
        ("duplicates: {window: 3}\n", "unknown key duplicates.window"),
        ("duplicates: []\n", "duplicates must be a mapping"),
    ],
)
def test_duplicate_settings_errors(tmp_path, text, message):
    with pytest.raises(ConfigError) as caught:
        _load(tmp_path, text)
    assert str(caught.value) == message


def test_scalar_overrides_for_new_keys(tmp_path):
    """CFG-001, resolution 3: every new scalar key takes an MNV_* override."""
    document = {
        "collections": {"eng": {}, "finance": {"description": "Money."}},
        "duplicates": {"threshold": 0.35, "review_threshold": 0.3},
    }
    environ = {
        "MNV_INDEX_DIR": "store",
        "MNV_ROUTING__CLASSIFY_THRESHOLD": "0.9",
        # Checked after merging: 0.4 is above the file threshold 0.35 but below 0.6.
        "MNV_DUPLICATES__THRESHOLD": "0.6",
        "MNV_DUPLICATES__REVIEW_THRESHOLD": "0.4",
        "MNV_COLLECTIONS__ENG__DESCRIPTION": "Engineering.",
        # An override can describe a collection the file does not name.
        "MNV_COLLECTIONS__OPS__DESCRIPTION": "Operations.",
    }

    config = _load(tmp_path, document, environ)

    assert config.index_dir == Path("store")
    assert config.routing.classify_threshold == 0.9
    assert config.duplicates == DuplicateSettings(0.6, 0.4, ())
    assert config.collections == {
        "eng": CollectionConfig("eng", "Engineering."),
        "finance": CollectionConfig("finance", "Money."),
        "ops": CollectionConfig("ops", "Operations."),
    }


@pytest.mark.parametrize(
    ("name", "value", "message"),
    [
        ("MNV_DUPLICATES__REVIEW_THRESHOLD", "0.7", "duplicates.review_threshold has an invalid value"),
        ("MNV_ROUTING__CLASSIFY_THRESHOLD", "1.2", "routing.classify_threshold has an invalid value"),
        ("MNV_INDEX_DIR", "''", "index_dir has an invalid value"),
        ("MNV_COLLECTIONS__ENG__DESCRIPTION", "''", "collections.eng.description has an invalid value"),
        ("MNV_DUPLICATES__THRESHOLD", "[0.5]", "duplicates.threshold must be a YAML scalar"),
    ],
)
def test_override_values_are_checked_after_merging(tmp_path, name, value, message):
    with pytest.raises(ConfigError) as caught:
        _load(tmp_path, {"collections": COLLECTIONS}, {name: value})
    assert str(caught.value) == message


@pytest.mark.parametrize(
    "name",
    [
        "MNV_ROUTING",
        "MNV_ROUTING__RULES",
        "MNV_DUPLICATES",
        "MNV_DUPLICATES__SOURCE_PRIORITY",
        "MNV_COLLECTIONS",
        "MNV_COLLECTIONS__ENG",
    ],
)
def test_list_and_mapping_keys_refuse_scalar_overrides(tmp_path, name):
    with pytest.raises(ConfigError) as caught:
        _load(tmp_path, {"collections": COLLECTIONS}, {name: "x"})
    path = ".".join(name[4:].lower().split("__"))
    assert str(caught.value) == f"{path} does not accept a scalar override"


@pytest.mark.parametrize(
    ("name", "message"),
    [
        ("MNV_ROUTING__ORDER", "unknown key routing.order"),
        ("MNV_ROUTING__CLASSIFY_THRESHOLD__X", "unknown key routing.classify_threshold.x"),
        ("MNV_DUPLICATES__WINDOW", "unknown key duplicates.window"),
        ("MNV_INDEX_DIR__X", "unknown key index_dir.x"),
        ("MNV_COLLECTIONS__ENG__COLOUR", "unknown key collections.eng.colour"),
        ("MNV_COLLECTIONS__ENG__DESCRIPTION__X", "unknown key collections.eng.description.x"),
        ("MNV_COLLECTIONS__BAD.NAME__DESCRIPTION", "invalid collection name collections.bad.name"),
        ("MNV_COLLECTIONS__EN_G__DESCRIPTION", "invalid collection name collections.en_g"),
    ],
)
def test_unknown_override_keys_and_bad_collection_names(tmp_path, name, message):
    with pytest.raises(ConfigError) as caught:
        _load(tmp_path, {"collections": COLLECTIONS}, {name: "x"})
    assert str(caught.value) == message


def test_override_collection_name_holding_a_credential_is_refused(tmp_path):
    """T-39-11: a collection name from an override is checked like a source name."""
    document = {
        "sources": {
            "drive": {"type": "gdrive", "folder_ids": ["root"], "credentials_env": "TOKEN"}
        },
    }
    environ = {"TOKEN": "secret-team", "MNV_COLLECTIONS__SECRET-TEAM__DESCRIPTION": "x"}

    with pytest.raises(ConfigError) as caught:
        _load(tmp_path, document, environ)

    assert str(caught.value).startswith("invalid collection name ")
    assert "secret-team" not in str(caught.value)
