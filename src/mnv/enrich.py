"""Enrich stored meetings with the configured summarize role."""

from mnv.build import BuildResult
from mnv.config import Config, ConfigError
from mnv.enrich_store import Meeting, Segment, publish_notes, read_meetings
from mnv.role_chat import chat_role_json
from mnv.role_contracts import _data_message
from mnv.store import STORE_FILE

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
    language = next(
        (line for line in meeting.metadata if line.casefold().startswith("language:")),
        "Language: infer from the transcript",
    )
    lines = [
        f"[{position}] {' '.join((speaker or '-').split())}: {' '.join(text.split())}"
        for position, speaker, text in segment.utterances
    ]
    return _data_message(
        "Write a segment title (at most 12 words) and summary (at most 80 words) "
        "in the meeting's language.\n"
        f"Meeting date: {meeting.date or 'unknown'}\n{language}",
        ["\n".join(lines)],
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


def enrich(config: Config) -> BuildResult:
    if config.models["summarize"].provider in (None, "off"):
        raise ConfigError("mnv enrich requires the summarize role, which is off")
    result = BuildResult()
    for collection in sorted(config.collections):
        store = config.index_dir / collection / STORE_FILE
        if not store.exists():
            continue
        for meeting in read_meetings(store):
            notes = [
                chat_role_json(config, "summarize", [segment_prompt(meeting, segment)],
                               SEGMENT_SCHEMA, check=segment_check)
                for segment in meeting.segments
            ]
            reply = chat_role_json(config, "summarize", [meeting_prompt(meeting, notes)],
                                   MEETING_SCHEMA, check=meeting_check)
            publish_notes(store, meeting, notes, reply["summary"])
            result.lines.append(f"{meeting.meeting_id}: enriched")
    return result
