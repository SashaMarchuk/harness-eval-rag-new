## ADDED Requirements

### Requirement: LAY-004 Turn windows
A turn SHALL be a maximal run of utterances of one known speaker (an utterance without speaker is a turn). Windows SHALL be built greedily from whole turns, each at most `layers.window_max_tokens` (300) tokens; a longer turn SHALL be split at word boundaries into `ceil(tokens / max)` near-equal windows. A window SHALL start at the previous window's last turn when that window has two or more turns and the turn has at most `layers.overlap_max_tokens` (100) tokens.

#### Scenario: Token count
- **GIVEN** any text
- **WHEN** its tokens are counted for windows
- **THEN** the count is `len(mnv.index.tokenize(text))`

#### Scenario: Windows respect the budget
- **GIVEN** a synthetic meeting with 40 turns of 20 to 80 tokens each
- **WHEN** it is turned into layers
- **THEN** every window has at most 300 tokens, every turn is in at least one window, and two windows share at most one turn

#### Scenario: A long turn is split
- **GIVEN** a meeting with one turn of 700 tokens
- **WHEN** it is turned into layers
- **THEN** there are 3 windows of 233 or 234 tokens, all citing the same utterance, and their texts joined with one space give the turn text

#### Scenario: Text without punctuation
- **GIVEN** the 300-word unpunctuated Ukrainian fixture of SRC-005
- **WHEN** it is turned into layers
- **THEN** every window has at most 300 tokens and every word is in a window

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
The system SHALL group the windows of a meeting into contiguous topic segments that hold every window, by the rule of the scenarios. An utterance SHALL belong to the segment of the first window that holds it. Each segment SHALL have the id `<meeting_id>#s<NN>`, the meeting id, position, start times of its first and last utterance, speakers, window ids, utterance ids, text (its utterance texts joined with one space) and the embedding of that text.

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
- **THEN** each has fewer than 6 windows and one segment, `<meeting_id>#s01`

#### Scenario: Three topics
- **GIVEN** the `hash` embedder and the synthetic fixture `tests/fixtures/topics.txt`: three topics with disjoint vocabularies, each long enough for 8 windows
- **WHEN** it is turned into layers
- **THEN** there are 3 segments, each starting at the first window of a topic

## REMOVED Requirements

### Requirement: LAY-002 Topic segment layer
**Reason**: Segments over single utterances give topics of about a dozen lines, far too small for meetings of an hour or more. LAY-006 applies the same similarity-dip rule to turn windows.
**Migration**: Rebuild stores (format 2, STO-001). Segment ids keep the form `<meeting_id>#s<NN>`.
