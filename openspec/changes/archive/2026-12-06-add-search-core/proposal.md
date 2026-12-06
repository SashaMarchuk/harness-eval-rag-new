# Add the search core (milestone 1)

## Why
Teams want to find what was said in a meeting without re-watching it. The first step is a local search over transcript files, used from the terminal.

## What changes
- CI runs lint and tests on every push and pull request.
- Plain-text and WebVTT transcripts are read into utterances with speaker and time.
- Utterances are grouped into chunks that keep the meeting, the speakers and the time range.
- A BM25 index over the chunks is built and saved locally.
- A command-line search prints the best chunks with a citation.

## Non-goals
- No web page or HTTP API (milestone 2).
- No embeddings, no external services, no API keys.
