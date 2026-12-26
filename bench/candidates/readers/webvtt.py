from candidates.readers.captions import CaptionAdapter, transcript

PACKAGES = {"webvtt": "webvtt-py"}
FORMATS = {"vtt"}


def seconds(timestamp):
    hours, minutes, seconds = timestamp.split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def parse(raw, *, filename, meeting_id):
    import webvtt

    cues = webvtt.from_string(raw.decode("utf-8-sig"))
    return transcript(meeting_id, (
        (seconds(cue.start), seconds(cue.end), cue.raw_text) for cue in cues
    ))


class Adapter(CaptionAdapter):
    formats = FORMATS

    def parse(self, *args, **kwargs):
        return parse(*args, **kwargs)
