from candidates.readers.captions import CaptionAdapter, transcript

PACKAGES = {"pysrt": "pysrt"}
FORMATS = {"srt"}


def parse(raw, *, filename, meeting_id):
    import pysrt

    cues = pysrt.from_string(raw.decode("utf-8-sig"))
    return transcript(meeting_id, (
        (cue.start.ordinal / 1000, cue.end.ordinal / 1000, cue.text) for cue in cues
    ))


class Adapter(CaptionAdapter):
    formats = FORMATS

    def parse(self, *args, **kwargs):
        return parse(*args, **kwargs)
