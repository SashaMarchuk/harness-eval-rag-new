## MODIFIED Requirements

### Requirement: LAY-001 Utterance layer
The system SHALL turn each utterance of a transcript (read by any reader of SRC-005) into one layer-1 item, and SHALL skip utterances whose text is empty or only whitespace. Each item SHALL have the id `<meeting_id>#u<NNNN>` (the 1-based position among kept utterances, 4 digits), the meeting id, the id of its segment (LAY-006), its window ids (LAY-004), the position, the speaker, the start time in seconds, the text and the embedding of its text alone, without the speaker.

#### Scenario: The weekly sync utterances
- **GIVEN** the `hash` embedder
- **WHEN** `data/2026-11-03-weekly-sync.txt` is turned into layers
- **THEN** there are 13 utterance items, the first has id `2026-11-03-weekly-sync#u0001`, speaker `Anna` and start time 5, and the last has id `2026-11-03-weekly-sync#u0013` and start time 260

#### Scenario: Empty utterances are skipped
- **GIVEN** a transcript with three utterances whose second has only spaces as text
- **WHEN** it is turned into layers
- **THEN** there are 2 utterance items with ids ending `#u0001` and `#u0002`

### Requirement: LAY-003 Meeting layer
The system SHALL make one layer-3 item per meeting. Its id SHALL be the meeting id. It SHALL have a title, a date, the participants, the duration, an extractive summary, its segment ids in order and the embedding of `<title>. <summary>`, as the scenarios below fix.

#### Scenario: Title, date, participants and duration
- **GIVEN** any meeting
- **WHEN** its meeting item is made
- **THEN** the title and date are those of SRC-008; the participants are the distinct speakers in order of first appearance; the duration in seconds is the start time of the last utterance with a time, else unknown

#### Scenario: Summary rule
- **GIVEN** any meeting
- **WHEN** its summary is made
- **THEN** it holds the 3 utterances (all of them when fewer) whose embeddings have the highest dot product with the unit-length mean of all utterance embeddings of the meeting (ties: the earlier utterance), written in time order and joined with one space

#### Scenario: Weekly sync metadata
- **GIVEN** the `hash` embedder
- **WHEN** `data/2026-11-03-weekly-sync.txt` is turned into layers
- **THEN** the meeting item has title `Weekly sync — 2026-11-03`, date `2026-11-03`, participants `Anna`, `Marco`, `Priya` in that order and duration 260

#### Scenario: Weekly sync summary (hash embedder)
- **GIVEN** the `hash` embedder
- **WHEN** `data/2026-11-03-weekly-sync.txt` is turned into layers
- **THEN** the summary is the texts of the utterances at `00:00:05`, `00:01:02` and `00:01:44`, in that order, joined with one space

#### Scenario: A WebVTT meeting has no title
- **GIVEN** the `hash` embedder
- **WHEN** `data/2026-11-17-incident-retro.vtt` is turned into layers
- **THEN** the meeting title is `2026-11-17-incident-retro` and the participants are `Priya`, `Omar`, `Anna`

## ADDED Requirements

### Requirement: LAY-004 Turn windows
A turn SHALL be a maximal run of utterances of one known speaker (an utterance without speaker is a turn). Windows SHALL be built greedily from whole turns, each at most `layers.window_max_tokens` (200) tokens of window text, header excluded; a longer turn SHALL be split as the scenarios state. Windows SHALL overlap by at most one short turn, as the scenarios state.

#### Scenario: Token count
- **GIVEN** any text
- **WHEN** its tokens are counted for windows
- **THEN** the count is the number of elements of `mnv.index.tokenize(text)`, except that each Chinese, Japanese or Korean character counts as one token

#### Scenario: Overlap rule
- **GIVEN** a closed window with two or more turns whose last turn has at most `layers.overlap_max_tokens` (60) tokens
- **WHEN** the next window starts
- **THEN** it starts with that turn only when that turn and the next turn together fit the budget; otherwise it starts with the next turn

#### Scenario: Windows respect the budget
- **GIVEN** a synthetic meeting with 40 turns of 20 to 80 tokens each
- **WHEN** it is turned into layers
- **THEN** every window has at most 200 tokens, every turn is in at least one window, and two windows share at most one turn

#### Scenario: A long turn is split
- **GIVEN** a meeting with one turn of 500 tokens without a speaker, one word per token
- **WHEN** it is turned into layers
- **THEN** `n = ceil(500 / 200) = 3` windows hold 167, 166 and 167 tokens (window `i` ends after the word at which the running count first reaches `round(i * 500 / 3)`), all cite the same utterance, and their texts joined with one space give the turn text

#### Scenario: A full window is not cut
- **GIVEN** a Ukrainian window of 200 tokens with its header
- **WHEN** it is embedded with the default `max_input_chars`
- **THEN** no text is cut (CFG-005)

#### Scenario: Text without punctuation
- **GIVEN** the 300-word unpunctuated Ukrainian fixture of SRC-007
- **WHEN** it is turned into layers
- **THEN** every window has at most 200 tokens and every word is in a window

### Requirement: LAY-005 Window rows and headers
Each window SHALL have the id `<meeting_id>#w<NNNN>` (1-based, 4 digits), its first and last utterance ids, the start time of its first utterance, its speakers in order of first appearance, a header `<meeting title> | <date or "no date"> | <segment title, only when enrichment set one> | <speakers joined with ", ">` and its text. The embedded and keyword-indexed text SHALL be the header, a newline and the text; searches SHALL return the text without the header.

#### Scenario: Window text
- **GIVEN** a window over utterances of Anna and of an unknown speaker
- **WHEN** its text is made
- **THEN** it is the utterance texts joined with one space, each prefixed `Anna: ` where the speaker is known and with no prefix otherwise

#### Scenario: Stable ids
- **GIVEN** one meeting ingested with the same configuration into two new stores
- **WHEN** their window rows are compared
- **THEN** ids, utterance ranges and texts are equal

#### Scenario: The header is stored, not returned
- **GIVEN** a stored window
- **WHEN** a search returns it
- **THEN** the returned text does not start with the meeting title, and the `header` column holds `<title> | <date> | <speakers>`

### Requirement: LAY-006 Topic segments over windows
The system SHALL group the windows of a meeting into contiguous topic segments that hold every window, by the rule of the scenarios. An utterance SHALL belong to the segment of the first window that holds it. Each segment SHALL have the id `<meeting_id>#s<NN>`, the meeting id, position, start times of its first and last utterance, speakers, window ids, utterance ids, text (its utterance texts joined with one space) and an embedding: the mean of its window embeddings, scaled to unit length.

#### Scenario: Short meetings are not split
- **GIVEN** a meeting with fewer than 6 windows
- **WHEN** it is segmented
- **THEN** it is one segment

#### Scenario: Gap similarity
- **GIVEN** a meeting with `n` windows with embeddings `e_0` to `e_(n-1)`
- **WHEN** the gap `g` (1 to `n-1`, between windows `g-1` and `g`) is scored
- **THEN** `left` is the mean of `e` over windows `max(0, g-2)` to `g-1`, `right` the mean over `g` to `min(n, g+2)-1`, both scaled to unit length (zero stays zero), and `sim[g]` is their dot product

#### Scenario: Boundaries
- **GIVEN** the gap scores of a meeting with at least 6 windows
- **WHEN** boundaries are chosen
- **THEN** `threshold = mean(sim) - 0.5 * std(sim)` (population standard deviation); candidates are gaps with `sim[g] < threshold` in ascending order of `sim` (ties: smaller `g`); a candidate becomes a boundary only when every segment keeps at least 3 windows

#### Scenario: Long segments are split
- **GIVEN** a segment longer than `layers.segment_max_windows` (15) windows
- **WHEN** segmentation finishes
- **THEN** it is split at its inner gap with the lowest `sim` (ties: smaller `g`) that leaves both parts at least 3 windows, repeated until none is too long

#### Scenario: Segments cover the meeting
- **GIVEN** the `hash` embedder and any transcript in `data/`
- **WHEN** it is turned into layers
- **THEN** the segments in order list every window id and every utterance id exactly once, in order

#### Scenario: The sample meetings
- **GIVEN** the `hash` embedder
- **WHEN** each transcript in `data/` is turned into layers
- **THEN** each has fewer than 6 windows and one segment, `<meeting_id>#s01`, so `segment_hit@3` of EVAL-001 on `data/` is 1.00 by construction and segmentation is checked by the three-topic scenario below

#### Scenario: Three topics
- **GIVEN** the `hash` embedder and the synthetic fixture `tests/fixtures/topics.txt`: three topics with disjoint vocabularies, each long enough for 8 windows
- **WHEN** it is turned into layers
- **THEN** there are 3 segments, each starting at the first window of a topic

## REMOVED Requirements

### Requirement: LAY-002 Topic segment layer
**Reason**: Segments over single utterances give topics of about a dozen lines, far too small for meetings of an hour or more. LAY-006 applies the same similarity-dip rule to turn windows.
**Migration**: Rebuild stores (format 2, STO-001). Segment ids keep the form `<meeting_id>#s<NN>`.
