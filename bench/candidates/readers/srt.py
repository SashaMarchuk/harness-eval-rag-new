from candidates.readers.captions import CaptionAdapter, transcript

PACKAGES = {"srt": "srt"}
FORMATS = {"srt"}


def parse(raw, *, filename, meeting_id):
    import srt

    cues = srt.parse(raw.decode("utf-8-sig"))
    return transcript(meeting_id, (
        (cue.start.total_seconds(), cue.end.total_seconds(), cue.content) for cue in cues
    ))


class Adapter(CaptionAdapter):
    formats = FORMATS

    def parse(self, *args, **kwargs):
        return parse(*args, **kwargs)
