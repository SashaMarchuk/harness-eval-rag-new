"""Enrich stored meetings with the configured summarize role."""

import duckdb

from mnv.build import BuildResult, build_lock
from mnv.config import Config, ConfigError
from mnv.enrich_store import Meeting, Segment, publish_notes, read_meetings
from mnv.providers import ProviderError
from mnv.role_chat import chat_role_json
from mnv.role_contracts import _data_message
from mnv.store import STORE_FILE, StoreError

SEGMENT_SCHEMA = {
    "type": "object",
    "properties": {"title": {"type": "string"}, "summary": {"type": "string"}},
    "required": ["title", "summary"],
    "additionalProperties": False,
}
MEETING_SCHEMA = {
    "type": "object",
    "properties": {"summary": {"type": "string"}},
    "required": ["summary"],
    "additionalProperties": False,
}


def segment_prompt(meeting: Meeting, segment: Segment) -> dict[str, str]:
    language = [line for line in meeting.metadata if line.casefold().startswith("language:")]
    lines = [
        f"[{position}] {' '.join((speaker or '-').split())}: {' '.join(text.split())}"
        for position, speaker, text in segment.utterances
    ]
    return _data_message(
        "Write a segment title (at most 12 words) and summary (at most 80 words) "
        "in the meeting's language.\n"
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
    return 0 < len(text.split()) <= limit


def segment_check(reply: dict) -> bool:
    return _word_limit(reply["title"], 12) and _word_limit(reply["summary"], 80)


def meeting_check(reply: dict) -> bool:
    return _word_limit(reply["summary"], 200)


def enrich(
    config: Config, collection: str | None = None, meeting_id: str | None = None,
) -> BuildResult:
    if config.models["summarize"].provider in (None, "off"):
        raise ConfigError("mnv enrich requires the summarize role, which is off")
    if collection is not None and collection not in config.collections:
        raise ConfigError(f"unknown collection {collection}")
    with build_lock(config.index_dir):
        return _enrich_locked(config, collection, meeting_id)


def _enrich_locked(config: Config, collection: str | None, meeting_id: str | None) -> BuildResult:
    result = BuildResult()
    names = [collection] if collection is not None else sorted(config.collections)
    for name in names:
        store = config.index_dir / name / STORE_FILE
        if not store.exists():
            continue
        for meeting in read_meetings(store, meeting_id):
            try:
                notes = []
                for segment in meeting.segments:
                    try:
                        note = chat_role_json(config, "summarize", [segment_prompt(meeting, segment)],
                                              SEGMENT_SCHEMA, check=segment_check)
                    except ProviderError as exc:
                        raise StoreError(f"{segment.segment_id}: {exc}") from exc
                    notes.append(note)
                reply = chat_role_json(config, "summarize", [meeting_prompt(meeting, notes)],
                                       MEETING_SCHEMA, check=meeting_check)
                publish_notes(store, meeting, notes, reply["summary"])
            except (ProviderError, StoreError, duckdb.Error, OSError) as exc:
                result.errors.append(f"{meeting.meeting_id}: {exc}")
            else:
                result.lines.append(f"{meeting.meeting_id}: enriched")
    return result
