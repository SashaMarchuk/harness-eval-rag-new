"""Validate extracted items against the stored meeting."""

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass
from datetime import date


class ItemRejected(ValueError):
    """An extracted item that cannot be attributed to the meeting."""

    def __init__(self, message: str, *, permanent: bool = False):
        super().__init__(message)
        self.permanent = permanent


@dataclass(frozen=True)
class Item:
    item_id: str
    segment_id: str
    type: str
    first: int
    last: int
    speaker: str | None
    fields: dict[str, str | None]
    text: str


def normalize(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def _string(value: object) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _person_occurs(name: str, utterances: dict[int, tuple[str | None, str]]) -> bool:
    name = normalize(name)
    pattern = re.compile(r"(?<!\w)" + re.escape(name) + r"(?!\w)")
    return any(
        (speaker is not None and name == normalize(speaker)) or pattern.search(normalize(text))
        for speaker, text in utterances.values()
    )


def _calendar_date(value: object) -> date | None:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _due_date(value: object, meeting_date: str | None) -> str | None:
    due = _calendar_date(value)
    meeting = _calendar_date(meeting_date)
    if due is None or (meeting is not None and due < meeting):
        return None
    return due.isoformat()


def validate_item(
    raw: object, meeting_id: str, segment_id: str,
    utterances: dict[int, tuple[str | None, str]],
    meeting_date: str | None,
    *,
    originals: dict[int, str] | None = None,
) -> Item:
    """Return a validated item or raise ItemRejected with a safe rejection reason."""
    if not isinstance(raw, dict):
        raise ItemRejected("item must be an object", permanent=True)
    kind = raw.get("type")
    if kind not in ("decision", "commitment", "quote"):
        raise ItemRejected("unknown item type", permanent=True)
    first, last = raw.get("first_utterance"), raw.get("last_utterance")
    if type(first) is not int or type(last) is not int:
        raise ItemRejected("missing or invalid utterance range", permanent=True)
    if first < 1 or first > last:
        raise ItemRejected("utterance range outside meeting", permanent=True)

    text = raw.get("what" if kind == "commitment" else "text")
    if not _string(text):
        raise ItemRejected("missing or invalid item text", permanent=True)
    speaker = None
    fields = {"text": text}
    if kind == "quote":
        speaker = raw.get("speaker")
        if not _string(speaker):
            raise ItemRejected("quote speaker does not occur in meeting", permanent=True)
        fields = {"speaker": speaker, "text": text}
    elif kind == "commitment":
        speaker = raw.get("who")
        if not _string(speaker):
            raise ItemRejected("commitment who does not occur in meeting", permanent=True)
        to_whom = raw.get("to_whom")
        due_phrase = raw.get("due_phrase")
        if any(value is not None and not _string(value)
               for value in (to_whom, due_phrase)):
            raise ItemRejected("invalid commitment fields", permanent=True)
        fields = {"who": speaker, "to_whom": to_whom, "what": text,
                  "due_phrase": due_phrase, "due_date": _due_date(raw.get("due_date"), meeting_date)}

    # Only structurally valid items can become valid after a transcript edit.
    if first not in utterances or last not in utterances:
        raise ItemRejected("utterance range outside meeting")
    cited = [utterances[position][1] for position in range(first, last + 1)
             if position in utterances]
    if len(cited) != last - first + 1:
        raise ItemRejected("utterance range outside meeting")
    if speaker is not None and not _person_occurs(speaker, utterances):
        reason = ("quote speaker does not occur in meeting" if kind == "quote"
                  else "commitment who does not occur in meeting")
        raise ItemRejected(reason)
    if kind == "quote":
        quote = normalize(text)
        if quote not in normalize(" ".join(cited)):
            # Never concatenate the two versions: a quote must belong to a single stream.
            source = [originals[pos] for pos in range(first, last + 1) if originals and pos in originals]
            if len(source) != len(cited) or quote not in normalize(" ".join(source)):
                raise ItemRejected("quote is not in cited utterances")

    identity = json.dumps([meeting_id, kind, first, last, normalize(text)], ensure_ascii=False)
    item_id = hashlib.sha256(identity.encode("utf-8")).hexdigest()
    return Item(item_id, segment_id, kind, first, last, speaker, fields, text)
