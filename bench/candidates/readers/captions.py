import re
import sys
from pathlib import Path
from unittest.mock import patch

from candidates.readers import current

from mnv import store
from mnv.ingest import EmptyTranscriptError, Transcript, Utterance


def transcript(meeting_id, cues):
    utterances = []
    for start, end, payload in cues:
        text = " ".join(payload.split())
        voice = re.fullmatch(r"<v ([^>]+)>(.*?)(?:</v>)?", text)
        if voice:
            speaker, text = voice.groups()
        else:
            speaker, colon, body = text.partition(": ")
            if colon:
                text = body
            else:
                speaker = None
        utterances.append(Utterance(speaker, start, text, end))
    if not utterances:
        raise EmptyTranscriptError()
    return Transcript(meeting_id, utterances)


class CaptionAdapter(current.Adapter):
    def build(self, meetings, index):
        self.fallbacks = []

        def reader(raw, *, filename, meeting_id):
            if Path(filename).suffix[1:] in self.formats:
                return self.parse(raw, filename=filename, meeting_id=meeting_id)
            self.fallbacks.append(filename)
            return current.parse(raw, filename=filename, meeting_id=meeting_id)

        with patch.object(store, "parse_transcript_bytes", reader):
            super().build(meetings, index)
        print(f"fallbacks: {len(self.fallbacks)}", file=sys.stderr)
