"""Enrich stored meetings with the configured summarize role."""

from contextlib import ExitStack

import duckdb

from mnv.build import BuildResult, _Embedders, build_lock, embedder_name
from mnv.config import Config, ConfigError
from mnv.embeddings import ModelLoadError, select_embedder
from mnv.enrich_cache import EnrichCache, digest
from mnv.enrich_items import Item, ItemRejected, validate_item
from mnv.enrich_store import Meeting, Segment, publish_notes, read_meetings, store_width
from mnv.openai_embeddings import OpenAIEmbedder
from mnv.providers import ProviderError
from mnv.role_chat import chat_role_json
from mnv.role_contracts import _data_message
from mnv.store import STORE_FILE, StoreError

SEGMENT_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "summary": {"type": "string"},
        # Validate the envelope here and reject invalid entries individually.
        "items": {"type": "array", "items": {}},
    },
    "required": ["title", "summary", "items"],
    "additionalProperties": False,
}
MEETING_SCHEMA = {
    "type": "object",
    "properties": {"summary": {"type": "string"}},
    "required": ["summary"],
    "additionalProperties": False,
}


def segment_prompt(meeting: Meeting, segment: Segment) -> dict[str, str]:
    language = _language(meeting)
    lines = [
        f"[{position}] {' '.join((speaker or '-').split())}: {' '.join(text.split())}"
        for position, speaker, text in segment.utterances
    ]
    return _data_message(
        "Write a segment title (at most 12 words) and summary (at most 80 words) "
        "in the meeting's language.\n"
        "Extract decisions, commitments and quotes into the items array. Each item "
        "has type (decision, commitment or quote), first_utterance and last_utterance "
        "(inclusive numbered positions). Decisions have text; commitments have who, "
        "to_whom (null when unstated), what, due_phrase and due_date (ISO YYYY-MM-DD "
        "or null; resolve relative dates using the meeting date); quotes have speaker "
        "and verbatim text. Use an empty items array when there are none.\n"
        f"Meeting date: {meeting.date or 'unknown'}\nLanguage: infer from the transcript",
        ["\n".join(lines), *language],
    )


def meeting_prompt(meeting: Meeting, notes: list[dict]) -> dict[str, str]:
    return _data_message(
        "Write a meeting summary of at most 200 words in the meeting's language.\n"
        f"Meeting date: {meeting.date or 'unknown'}",
        [f"{note['title']}\n{note['summary']}" for note in notes],
    )


def _word_limit(text: str, limit: int) -> bool:
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return 0 < len(text.split()) <= limit


def segment_check(reply: dict) -> bool:
    return _word_limit(reply["title"], 12) and _word_limit(reply["summary"], 80)


def meeting_check(reply: dict) -> bool:
    return _word_limit(reply["summary"], 200)


def _language(meeting: Meeting) -> list[str]:
    return [line for line in meeting.metadata if line.casefold().startswith("language:")]


def _utterances(meeting: Meeting) -> dict[int, tuple[str | None, str]]:
    return {position: (speaker, text) for segment in meeting.segments
            for position, speaker, text in segment.utterances}


def segment_source(meeting: Meeting, segment: Segment) -> str:
    # Items can cite or name people elsewhere in the meeting. Bind that validation
    # context as well as the prompt input, without binding to a store or meeting ID.
    return digest(["segment", meeting.date, _language(meeting), segment.utterances,
                   _utterances(meeting)])


def meeting_source(meeting: Meeting) -> str:
    return digest(["meeting", meeting.date, [segment_source(meeting, s) for s in meeting.segments]])


def _validated_segment(note: dict, meeting: Meeting, segment: Segment) -> tuple[dict, list[Item], list[str]]:
    items, drops, accepted = [], [], []
    utterances = _utterances(meeting)
    for index, raw in enumerate(note["items"], 1):
        try:
            item = validate_item(raw, meeting.meeting_id, segment.segment_id, utterances, meeting.date)
        except ItemRejected as exc:
            drops.append(f"{segment.segment_id} item {index}: {exc}")
        else:
            items.append(item)
            accepted.append({"type": item.type, "first_utterance": item.first,
                             "last_utterance": item.last, **item.fields})
    return {**note, "items": accepted}, items, drops


def _cached_segment_valid(note: dict, meeting: Meeting, segment: Segment) -> bool:
    if not segment_check(note):
        return False
    validated, _, drops = _validated_segment(note, meeting, segment)
    return not drops and validated == note


def enrich(
    config: Config, collection: str | None = None, meeting_id: str | None = None,
) -> BuildResult:
    if config.models["summarize"].provider in (None, "off"):
        raise ConfigError("mnv enrich requires the summarize role, which is off")
    if collection is not None and collection not in config.collections:
        raise ConfigError(f"unknown collection {collection}")
    role = config.models["embed"]
    try:
        alias, backend = select_embedder(embedder_name(config), role=role)
    except (ValueError, ProviderError) as exc:
        raise StoreError(str(exc)) from exc
    remote_role = role if backend is OpenAIEmbedder else None
    with build_lock(config.index_dir), ExitStack() as resources:
        embedders = _Embedders(alias, backend, remote_role, resources)
        return _enrich_locked(config, collection, meeting_id, embedders)


def _enrich_locked(
    config: Config, collection: str | None, meeting_id: str | None, embedders: _Embedders,
) -> BuildResult:
    result = BuildResult()
    cache = EnrichCache(config.data_dir / "enrich-cache", config.models["summarize"])
    names = [collection] if collection is not None else sorted(config.collections)
    for name in names:
        store = config.index_dir / name / STORE_FILE
        if not store.exists():
            continue
        try:
            width = store_width(store, embedders.backend, embedders.remote_role)
            meetings = read_meetings(store, meeting_id)
        except (StoreError, duckdb.Error, OSError) as exc:
            result.errors.append(f"{name}: {exc}")
            continue
        for meeting in meetings:
            drops = []
            try:
                notes = []
                items: list[Item] = []
                identities = []
                all_hits = True
                for segment in meeting.segments:
                    prompt = segment_prompt(meeting, segment)
                    key = cache.key(segment_source(meeting, segment), prompt, SEGMENT_SCHEMA)
                    note = cache.read(key, SEGMENT_SCHEMA, lambda reply, m=meeting, s=segment:
                                      _cached_segment_valid(reply, m, s))
                    try:
                        cached = note is not None
                        if not cached:
                            all_hits = False
                            note = chat_role_json(config, "summarize", [prompt],
                                                  SEGMENT_SCHEMA, check=segment_check)
                    except ProviderError as exc:
                        raise StoreError(f"{segment.segment_id}: {exc}") from exc
                    note, segment_items, segment_drops = _validated_segment(note, meeting, segment)
                    if not cached:
                        cache.write(key, note)
                    items.extend(segment_items)
                    drops.extend(segment_drops)
                    notes.append(note)
                    identities.append([key.key, note])
                prompt = meeting_prompt(meeting, notes)
                key = cache.key(meeting_source(meeting), prompt, MEETING_SCHEMA)
                reply = cache.read(key, MEETING_SCHEMA, meeting_check)
                if reply is None:
                    all_hits = False
                    reply = chat_role_json(config, "summarize", [prompt], MEETING_SCHEMA, check=meeting_check)
                    cache.write(key, reply)
                publication = digest([identities, key.key, reply])
                if all_hits and meeting.published == publication:
                    continue
                publish_notes(store, meeting, notes, reply["summary"], embedders.get(width), items, publication)
            except (ProviderError, ModelLoadError, StoreError, duckdb.Error, OSError) as exc:
                result.errors.append(f"{meeting.meeting_id}: {exc}")
            else:
                result.lines.append(f"{meeting.meeting_id}: enriched")
            if drops:
                result.lines.append(f"{meeting.meeting_id}: {len(drops)} items dropped")
                result.lines.extend(drops)
    return result
