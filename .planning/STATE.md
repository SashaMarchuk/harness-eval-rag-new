---
gsd_state_version: "1.0"
milestone: v15.0
milestone_name: One store, one way in (milestone 15)
current_phase: 104
status: verifying
stopped_at: Phase 104 execution complete
last_updated: "2026-12-29T20:33:56.464Z"
last_activity: 2026-12-30
last_activity_desc: Completed phase 104 execution
state_head: 4f9bbf52f4b478d34243380d1361028260bf00fd
progress:
  total_phases: 6
  completed_phases: 0
  total_plans: 8
  completed_plans: 8
  percent: 100
current_phase_name: Cite the matching passage
---

# Project State

## Project Reference

See [PROJECT.md](PROJECT.md), [roadmap](ROADMAP.md), [index](REQUIREMENTS.md) and [OpenSpec](../openspec/changes/one-store/proposal.md).

## Current Position

Phase: 104 - Cite the matching passage
Plan: 3 of 3
Status: Execution complete
Last activity: 2026-12-30 — Completed phase 104
Also completed phase 100 — Ingest folders into the default store.
Next: Code review

### Phase 101 — Remove a meeting

Phase: 101 (Remove a meeting) — VERIFIED
Plan: 4 of 4
Status: Corrective round complete. Verification passed.
Last activity: 2027-01-02 — Verified phase 101
Next: Pull request

### Phase 102 — Rebuild in place

Phase: 102 (Rebuild in place) — VERIFIED
Plan: 1 of 1
Status: Reviewed and verified on main with ticket 275.
Last activity: 2027-01-02 — Verified phase 102
Next: Pull request

## Milestone v14.0

See [PROJECT.md](PROJECT.md), the [roadmap](milestones/v14.0-ROADMAP.md), [index](milestones/v14.0-REQUIREMENTS.md), [audit](milestones/v14.0-MILESTONE-AUDIT.md) and [OpenSpec archive](../openspec/changes/archive/2026-12-29-ranking-for-every-language/proposal.md).

### Final position

Phase: Milestone v14.0 complete
Plan: 1 of 1
Status: Complete (6 phases, 12 plans)
Last activity: 2026-12-29 — Milestone v14.0 completed and archived

## Previous milestone

See [PROJECT.md](PROJECT.md), the [roadmap](milestones/v12.0-ROADMAP.md), [index](milestones/v12.0-REQUIREMENTS.md) and [audit](milestones/v12.0-MILESTONE-AUDIT.md).

### Final position

Phase: Milestone v12.0 complete
Plan: 1 of 1
Status: Complete (11 phases, 30 plans)
Last activity: 2026-12-29 — Milestone v12.0 completed and archived

## Earlier milestone

See [PROJECT.md](PROJECT.md) and the [roadmap](milestones/v11.0-ROADMAP.md), [index](milestones/v11.0-REQUIREMENTS.md) and [audit](milestones/v11.0-MILESTONE-AUDIT.md).

### Final position

Phase: 78 of 78 (Milestone closeout)
Plan: 1 of 1
Status: Complete
Last activity: 2026-12-28 — Completed v11.0 with nine phases and 15 plans.

Phase 70 (Demo) passed [verification](milestones/v11.0-phases/70-demo/70-VERIFICATION.md).

Phase 74 (MCP client config) passed [verification](milestones/v11.0-phases/74-mcp-client-config/74-VERIFICATION.md).

Phase 75 (Markdown transcripts) passed [verification](milestones/v11.0-phases/75-markdown-transcripts/75-VERIFICATION.md).
Phase 75 completed [plan 75-02](milestones/v11.0-phases/75-markdown-transcripts/75-02-SUMMARY.md) for the Markdown reader follow-up.

Phase 76 (Provider presets) passed [verification](milestones/v11.0-phases/76-provider-presets/76-VERIFICATION.md).

Phase 77 (macOS access control test maintenance) passed [verification](milestones/v11.0-phases/77-ticket-214-macos-access-control-test-maintenance/77-VERIFICATION.md).

Phase 71 passed [verification](milestones/v11.0-phases/71-doctor/71-VERIFICATION.md).

Phase 72 passed [verification](milestones/v11.0-phases/72-error-contract/72-VERIFICATION.md).

Phase 73 passed [verification](milestones/v11.0-phases/73-short-help/73-VERIFICATION.md).

Phase 78 passed [verification](milestones/v11.0-phases/78-ticket-172-close-milestone-v11-0-and-archive-first-answer-in/78-VERIFICATION.md).

## Segment language follow-up

Ticket 121 passed [offline verification](milestones/v8.0-phases/42-enrichment/42-121-VERIFICATION.md) after the German compound and product name fixes.

## Accumulated Context

Phase 80 completed both translator choice plans.
Phase 81 completed independently of phase 80. See [the benchmark summary](milestones/v12.0-phases/81-other-language-questions/81-01-SUMMARY.md).
Phase 85 (reader input limits) completed all four plans.
Phase 87 completed both [path checks plans](milestones/v12.0-phases/87-ticket-176-path-checks-for-every-entry-point/87-02-SUMMARY.md).
Phase 88 completed the [dependency audit plan](milestones/v12.0-phases/88-ticket-177-dependency-audit-in-ci/88-01-PLAN.md). See [verification](milestones/v12.0-phases/88-ticket-177-dependency-audit-in-ci/88-VERIFICATION.md).
Phase 89 completed the [scale measurements](milestones/v12.0-phases/89-ticket-178-synthetic-generator-and-scale-floors/89-01-SUMMARY.md).
Phase 90 completed the [public benchmark](milestones/v12.0-phases/90-ticket-179-public-qmsum-benchmark/90-01-SUMMARY.md).


Phase 64 (Reranking audit) also completed. See [plan 64-02](milestones/v10.0-phases/64-reranking-audit/64-02-SUMMARY.md).
Phase 60 (Chunking audit), plan 60-01, passed [verification](milestones/v10.0-phases/60-chunking-audit/60-VERIFICATION.md).
Phase 63 (Lexical search and fusion audit) passed [verification](milestones/v10.0-phases/63-lexical-search-and-fusion-audit/63-VERIFICATION.md).
Phase 65 (Eval metrics cross-check) also completed [plan 65-01](milestones/v10.0-phases/65-eval-metrics-cross-check/65-01-SUMMARY.md).

### Decisions
- Requirements in OpenSpec; GSD plans and builds (see CLAUDE.md).
- [Phase 1]: CI shape tests read the workflow as text (stdlib only); no PyYAML, pyproject.toml and uv.lock unchanged
- [Phase 1]: CI actions pinned by commit SHA; token contents: read; one job, Python 3.11, no matrix
- [Phase 02]: read_txt_dir returns list of (Path, Transcript) sorted by path; only line 1 can be the title; empty speaker/text lines skipped; .txt suffix case-sensitive; invalid UTF-8 raises
- Phase 3: `chunk_utterances` takes `meeting_id` as a string (caller uses `Path(file).stem`); no path helper. Input is a structural `UtteranceLike` protocol, so the chunker does not import the readers.
- Phase 3 Task 3 (A7): no merge or other cross-branch git write. The weekly-sync test is written only if `src/mnv/ingest.py` with the `.txt` reader is already on this branch; otherwise the SUMMARY records that, plus a read-only note on whether main has the file.
- [Phase 3]: A7 weekly-sync test not added: .txt reader (src/mnv/ingest.py) absent on this branch and on main (3663c7f); follow-up needed once ticket #2 lands.
- [Phase 07]: Fractional WebVTT cue starts are truncated to int; Utterance.start_seconds stays int
- [Phase 07]: A cue without a voice tag gets speaker Unknown and is kept (ING-002 overrides ticket wording)
- [Phase 9]: Blank check is str.strip() as first loop statement in chunk_utterances; skipped utterances dropped silently (no log, no exception); scenario test asserts chunk starts [5, 181]
- [Phase 10]: Lucene-style idf ln(1 + (N - df + 0.5) / (df + 0.5)) with saved k1 and b; MAX_RESULTS=5, SNIPPET_CHARS=160 fixed; cited speaker is speakers[0]
- [Phase 10]: mnv search: no match prints 'no matches found' with exit 0; missing, unreadable or not-JSON index is one 'mnv: error:' line with exit 1
- [Phase 11]: mnv search replaces each C0, DEL and C1 character with one space in format_hit only; stored data and Hit stay raw
- [Phase 12]: Index rows carry raw title and reader-order utterances (FORMAT_VERSION 2); API falls back to meeting id at response time; 404 fixed text; 503 fixed INDEX_UNAVAILABLE
- [Phase 13]: FORMAT_VERSION 2 stores title per meetings row; API returns 503 for other versions, CLI still reads old ones
- [Phase 13]: Title fallback to meeting id applied only in api.result_fields; test client is httpx2
- [Phase 13]: 13-02: k accepts 1 to 9 ASCII digits valued 1 to 20 (empty k and leading signs give 400, 05 is 5); checks run q, k, index
- [Phase 13]: 13-02: only SearchError and structural errors become 503 with the fixed INDEX_UNAVAILABLE text; other errors stay visible
- [Phase 17]: 17-01: meeting page shares one API-002 lookup (_load_meeting); page 404 and 503 are fixed HTML text, /api/* errors stay JSON
- [Phase 16]: A-DEL: deleted or renamed UI files make a PR a UI PR (git diff --no-renames); owner confirms on the PR
- [Phase 16]: A-WEB: web module is src/mnv/web.py or src/mnv/web/; the later web phase must keep these UI_PATH_GLOBS entries in sync
- [Phase 16]: PR media check lives in its own workflow pr-media.yml (ci.yml unchanged); UI path list only in UI_PATH_GLOBS
- [Phase 15]: Result links are /meetings/<quoted id>#t-<seconds>; the first utterance of each second gets the id; highlight is a CSS :target rule with no script
- [Phase 19]: mnv serve uses plain uvicorn (>=0.55.0, no extras) and passes app, host, port and workers=1 to uvicorn.run (empty --host and out-of-range --port are rejected, kept after code review with author approval); index path fixed to ./index
- [Phase 18]: Page routes move to web.py through register_search_page and register_meeting_page (no APIRouter), keeping app.routes flat
- [Phase 18]: Page routes registered at their base positions so /openapi.json stays byte-identical (OD-2)
- [Phase 18]: web.py imports the lookups from mnv.api at top level; create_app imports mnv.web inside the function to avoid the import cycle
- [Phase 20]: mnv search --limit is checked by an argparse type= callable before the index loads (bad value: exit 2); it uses the API k rule, 1-9 ASCII digits valued 1 to api.MAX_K, so 05 is 5 (remarks accepted by the owner on PR #39)
- [Phase 24]: The optional ISO date uses nullable VARCHAR to match the layer builder's data type.
- [Phase 24]: The closed DuckDB store is published from an adjacent private directory with a hard link that preserves an existing destination.
- [Phase 24]: Read canonical backend metadata from the selected class before constructing a backend.
- [Phase 24]: Keep the existing vector-dimension guard and batch transaction around every replacement.

- [Phase 29]: Serialize guarded calls because DuckDB shares Python UDF registrations between connections to the same database.
- [Phase 29]: Disable DuckDB progress output before locking configuration to protect MCP stdio.
- [Phase 29]: Return the measured JSON string directly so the MCP adapter can send it verbatim.
- [Phase 29]: Resolve the store's embedder alias on the guarded query connection and load the backend on its first invocation.
- [Phase 29]: Keep a single run_query registration in the server factory for ticket 59 to reuse.
- [Phase 35]: 35-01: null speaker/time stays null in data; display shows Unknown and --:--:-- (mnv.search.display_speaker, format_time(None)); API start_seconds null, never 0; untimed items get no anchor and untimed links no #t- fragment
- [Phase 35]: 35-01: API-002 utterance start must be null or a non-negative int (negative start now 503); index validation allows None only for chunk start, speakers-list elements, utterance speaker and start
- [Phase 35]: 35-01: ING-002 left unticked in REQUIREMENTS.md; only its display part is done, plans 35-04 to 35-08 finish it
- [Phase 35]: 35-D02: READERS holds the implemented reader ids in SRC-005 order (speaker-lines, paragraphs now); unknown format raises ValueError
- [Phase 35]: 35-D03: Utterance.start_seconds stays int or None; end_seconds float|None is the new last field
- [Phase 35]: 35-D05: a speaker name needs a letter; words may start with a digit and hold combining marks
- [Phase 35]: 35-D11: comment 78 title rule is a closed English word scan; ISO date-time T/Z are separators (A1: 2026-11-10T14:00:00Z never the title); and is not in the set (A2: 1 hr and 30 may be the title)
- [Phase 35]: 35-D12/35-D19: speaker-lines when 2*speaker >= all non-blank lines; paragraphs take only a first # line as header, one utterance per blank-line block
- [Phase 35]: 35-D08/35-D10: format_parse_report prints timed=k/n exactly; title falls back to meeting_id, else the SRC-004 id of the file name; naive Drive time is UTC
- [Phase 35]: 35-D20: python-docx==1.2.0 pinned and locked without a human checkpoint (tasks.md group 4 names it; exact pin, committed uv.lock hashes, offline install)
- [Phase 35]: 35-D16: docx_lines reads Document.paragraphs only; table cells and tracked changes are not read (candidate new ticket)
- [Phase 35]: 35-03: docx_lines maps BadZipFile, KeyError, ValueError, XMLSyntaxError and PackageNotFoundError to ValueError('cannot read the file as DOCX')
- [Phase 35]: 35-D15 (35-04): only known caption tags are stripped (WebVTT c,i,b,u,v,ruby,rt,lang and timestamp tags; SRT i,b,u,font); a broken --> line is dropped and its block's other lines stay as stray text
- [Phase 35]: 35-D18 (35-04): captions decode only complete, semicolon-terminated references with bounded digit counts; URL query text such as &copy=2 stays as typed
- [Phase 35]: 35-D06 (35-04): Whisper segment shape errors raise ValueError naming the index; a bad start or end keeps the text with no time
- [Phase 35]: 35-04: caption hour fields take at most 9 digits; the first stray block before any cue is one unreported speakerless utterance, later stray lines are appended and reported
- [Phase 35]: 35-05: read_transcript(path, *, format, meeting_id, drive_created_time) is the path wrapper of parse_transcript_bytes (SRC-005)
- [Phase 35]: 35-05: index_folder passes meeting_id=path.stem; a zero-utterance file stops mnv index with 'cannot read <file>: no utterances' and exit 1 (SRC-009, 35-D07)
- [Phase 35]: 35-05: the BM25 index stores the meeting id as title where it stored null; FORMAT_VERSION stays 2
- [Phase 35]: 35-05: requirement IDs left unticked in REQUIREMENTS.md; plans 35-06 to 35-08 share them
- [Phase 35]: 35-06: store.py reads through parse_transcript_bytes; DuckDB keeps NULL speakers and times; older stores drop NOT NULL in place inside the write transaction, FORMAT_VERSION stays 1 (35-D17)
- [Phase 35]: 35-06: build_layers sorts by start only when every kept utterance is timed; MeetingItem.date comes from Transcript.date, else the meeting-id prefix
- [Phase 35]: 35-07: 35-D02 READERS is the final six-id tuple (docx, whisper, webvtt, srt, speaker-lines, paragraphs)
- [Phase 35]: 35-07: 35-D13 DOCX uses the speaker-lines rule when it has at least one speaker line, else paragraphs (the 35-D12 threshold would break the document.docx oracle)
- [Phase 35]: 35-07: speaker-lines with no speaker line at all falls back to the paragraphs rule and keeps its reader id (SRC-007, SRC-008)
- [Phase 35]: 35-07: an explicit format wins over the .docx name; DOCX is read for format=docx or (no format and a .docx name)
- [Phase 35]: 35-07: 35-D09 old helpers are thin wrappers (parse_txt, parse_vtt with format=webvtt, read_txt/read_vtt = read_transcript, read_txt_dir keeps its file selection); old regex readers removed
- [Phase 35]: 35-08: PRC-001 screenshots in .planning/phases/35-readers/ui-check/ (35-D22); the meeting-page must-have needs two images (notes untimed, retro speakerless timed)
- [Phase 36]: 36-01: An unreadable file whose manifest row is already removed stays removed, so every non-removed row has a cache copy
- [Phase 36]: 36-01: record_entry writes the new cache file before COMMIT, deletes the stale one after it, and on rollback deletes a cache file no committed row points at
- [Phase 36]: 36-01: The removal pass runs only after a complete folder listing and touches only origin sync rows; errored keys count as present
- [Phase 36]: 36-02: source values are validated after overrides merge (_build_sources re-checks keys against the effective type), so the environment wins over a bad file value, as for models
- [Phase 36]: 36-02: sources.*.credentials_env is a credential reference like api_key_env; mnv sync on a gdrive source stays unsupported until 36-05 (see deferred-items.md)
- [Phase 36]: 36-03: walk_folder(exclude=data_dir.resolve()) skips a data folder inside a source folder; it prints one skipped <name>/ line and is not entered
- [Phase 36]: 36-04: mnv add keys a file by its resolved absolute path and takes its meeting id from the file name; rows get origin add, so no sync removes them
- [Phase 36]: 36-04: a missing file gives the same one-line not-a-regular-file refusal as a directory or a symlink; every check runs before the manifest opens
- [Phase 36]: 36-05: Drive rows are keyed by Drive file id; a removed Drive row is printed by its stored name, and a dot-named Drive folder is skipped and not entered
- [Phase 36]: 36-05: Drive credential failures use fixed texts only; a failed page or incompleteSearch disables the removal pass for that source
- [Phase 37]: 37-01: mnv add reads the file with the --format reader (else the SRC-005 order) before the manifest opens and prints a second parsed line holding the format_parse_report text
- [Phase 37]: 37-01: an unknown --format is an argparse usage error (exit 2); a source format outside READERS is a ConfigError in validate_sources (exit 1), not at load time
- [Phase 37]: 37-01: UnicodeDecodeError gets the fixed reason 'cannot decode the file as UTF-8 or UTF-16'; other reader errors keep their mnv text
- [Phase 37]: 37-02: folder sync parses each accepted file with parse_summary before _record; a ValueError is an error line plus _mark_error, so a new key gets no row and an existing row keeps its data with status error
- [Phase 37]: 37-02: _record takes an optional keyword summary and appends the parsed line only after a successful status line; _sync_drive is unchanged until 37-03
- [Phase 37]: 37-03: a Google Doc is parsed with filename=None, so a Doc titled *.docx reads as its exported text; every other Drive file passes item.name, so a real .docx file is still detected by name (RESEARCH A1)
- [Phase 37]: 37-03: _record requires summary as a keyword-only str; a Drive file the reader cannot read is an error line plus _mark_error, so a new key gets no row and an existing row keeps its data
- [Phase 38]: 38-01: store format 2 refusal line is 'unsupported layer store format <found>: delete <path> and rebuild it with mnv ingest', checked first inside the transaction before any embedder check or model load
- [Phase 38]: 38-01: build_meeting_layers defaults to the module constant DEFAULT_SETTINGS (ruff B008); MeetingLayers(utterances, windows, segments, meeting, terms, term_docs) is the layer contract
- [Phase 38]: 38-01: terms rows are deleted through the term_docs meeting-id subselect, never by id prefix; sample store has 999 terms rows and 37 term_docs rows
- [Phase 38]: 38-01: only LAY-003 ticked in REQUIREMENTS.md; STO-001, STO-002, LAY-001, LAY-002, LAY-004, LAY-005, LAY-006 and SEM-002 wait for sibling plans 38-02 to 38-08 (requirements.ready-ids)
- [Phase 38]: 38-02: topics.txt keeps one line per paragraph; paragraph k of a topic takes pool sentences from index 3k onward until it reaches 110 tokens
- [Phase 38]: 38-02: quoted_topics_store cue starts are 10 + 10*block + [2,0,1,5,3,4,7,6][n % 8] seconds, permuted only inside each topic block of 8
- [Phase 38]: 38-02: mcp_fetch reads SELECT * EXCLUDE (embedding), so new store columns reach MCP clients with no change in mcp_fetch
- [Phase 38]: 38-03: a timed cue starts at its identifier line, else its timing line, never at the first line of its block
- [Phase 38]: 38-03: a later cue in one SRT block starts at its number line only when the reader accepts it as the next cue number, else at its timing line
- [Phase 38]: 38-03: a cue in the WEBVTT header block starts at its timing line
- [Phase 38]: 38-04: a word of more than 16 tokens (or more than the room after the Name: prefix) is cut into one-token parts sliced from the original text, so the n + 1 recompute ends in a few steps (T-38-09)
- [Phase 38]: 38-04 (D-18): when the Name: prefix alone has window_max_tokens tokens or more, each piece is the full prefix plus one token; the only window allowed over budget
- [Phase 38]: 38-04: zero-cost words after the word that reaches a piece target stay in that piece; n starts at max(ceil(T/B), ceil(text/(B - prefix)))
- [Phase 38]: 38-05 (D-15): each layers key has its own rule in LAYER_FIELDS (whole number, bool refused, window >= 50, overlap >= 0, segments >= 6); the cross-field rule overlap < window runs last and names layers.overlap_max_tokens
- [Phase 38]: 38-05: store.ingest takes layers=DEFAULT_SETTINGS from mnv.layers (ruff B008 refuses a call default); settings are not stored, so only the file digest marks a change (D-16)
- [Phase 38]: 38-05: the Whisper NULL source_line test ingests a .txt copy of whisper.json, because mnv ingest takes only .txt and .vtt until plan 38-07
- [Phase 38]: 38-06: duckdb_extensions() fails on a locked connection (it lists the user's extension folder), so the locked SEM-002 test checks that every duckdb_functions() provider is a statically linked extension and that fts is not one
- [Phase 38]: 38-06: tests/fixtures/ukrainian-meeting.txt has 2 windows; the release phrase window is ukrainian-meeting#w0001; src/mnv/terms.py unchanged
- [Phase 38]: 38-07 (D-04): mnv ingest refuses an openai store whose document_prefix or query_prefix differs from the embed role; the check runs in _write_store after openai_store_dimension, before the unchanged check and before any provider request; values printed with repr
- [Phase 38]: 38-07: the prefix check is ingest-only; semantic.py and mcp_query_safety.py (query side of STO-002) still check only model and dimension
- [Phase 38]: 38-07: mnv ingest takes SRC-002 types through mnv.sources.accepted(name, DEFAULT_SUFFIXES); mnv index keeps TRANSCRIPT_SUFFIXES
- [Phase 38]: 38-07: STO-002 left unticked in REQUIREMENTS.md; only its ingest part is done, mnv build is phase 39 and the openai query refusal is phase 40
- [Phase 38]: 38-08: src/mnv/layers.py unchanged; every LAY-006 and D-11 check passed on the code from plans 38-01, 38-04 and 38-05, so the tests went in as test-only commits
- [Phase 38]: 38-08 (D-09): format 2 eval numbers are hash 0.80 / 1.00 / 0.75 and model2vec 0.95 / 1.00 / 0.80 (utterance_hit@5 / segment_hit@3 / meeting_hit@1); both meet EVAL-001
- [Phase 39]: 39-01: mnv build prints '<name>: no meetings' whenever a collection has no members and nothing to remove, also for an empty existing store
- [Phase 39]: 39-01: COL-001 and COL-006 stay unticked until the later phase 39 plans that also list them are done
- [Phase 39]: 39-02: routing text is transcript_text (decoded lines, DOCX paragraphs, Whisper segment texts joined by newlines); keywords read its first 5,000 characters
- [Phase 39]: 39-02: only files with basis none reach classify; a ProviderError holds the file with the redacted first error line only; scores cached in classify_scores by (sha256, question) and written by save_decisions
- [Phase 39]: 39-02: MNV_COLLECTIONS__<NAME>__DESCRIPTION may create a collection entry after the name and credential checks; list and mapping keys refuse scalar overrides
- [Phase 39]: 39-04: mnv review KEY without a manifest reports unknown meeting id and creates no .mnv folder; the collection name is checked before any manifest opens
- [Phase 39]: 39-04: mnv route --dry-run on a project with no manifest prints nothing and creates nothing (resolution 7)
- [Phase 39]: 39-08: build.py unchanged; real-process tests prove the D2 swap and the D-15 lock (mutation-checked)
- [Phase 39]: 39-03: mnv build --collection NAME gives every other existing store a removal-only plan (deletes only, no embedder load, no truncated-inputs line); unreadable cache files never enter a removal set
- [Phase 39]: 39-03: D-18 warnings for stray folders under index_dir are collected after the lock; a build that then fails prints only its error line
- [Phase 39]: 39-05: sync writes files.source_path on every write (unchanged rows too); folder sync stores the relative path, Drive the label, uploads NULL; routing.py unchanged
- [Phase 39]: 39-05: upload folder test also uses the upload's absolute parent folder as prefix (T-39-23); a Doc titled *.txt taking a file-name date is deferred (needs mime type in manifest)
- [Phase 39]: 39-07: README Collections and routing is its own section with no table; the Configuration table stays for phase 40
- [Phase 39]: 39-07: README notes that a Drive file name with / can match a folder rule (39-05 deferred item)
- [Phase 39]: Review-band duplicate pairs are filtered after every union, so a pair inside one linked group is never listed (A9)
- [Phase 39]: A removal-only rewrite relinks only the meetings it keeps, and a link-only change rewrites the store with one UPDATE of duplicate_of
- [Phase 39.1]: Duplicate detection runs over every meeting a store keeps, unreadable ones included, with the content the store keeps; the cache is used only when its digest equals the stored one (ticket #104)
- [Phase 39.1]: Unreadable meetings take source and first_sync from their manifest files row, read once per build with bound placeholders
- [Phase 39.1]: The failed-write fallback reuses plan.kept and does no new store read; the cache-only _links helper is removed
- [Phase 39.1]: 39.1-04: every kept meeting a build does not rewrite takes text and date from the store; only inserted meetings use a fresh parse. A Doc export is told from the current manifest row (name suffix differs from cache suffix), as routing does
- [Phase 40]: 40-01: load_candidates returns item id -> (Candidate, embedding); find splits it into candidate and vector-score maps
- [Phase 40]: 40-01: mnv.find is imported at the top of cli.py (mnv.semantic and numpy already load at CLI start)
- [Phase 40]: 40-01: store format check for mnv find deferred (Pitfall 6, A13 optional)
- [Phase 40]: 40-02: README lists one row per routing rule condition and action (routing.rules[].<name>), built in the docs test from RULE_CONDITIONS and RULE_ACTIONS (A7 decided against research)
- [Phase 40]: 40-03: the mnv find speaker filter (mnv.find.speaker_matches, D-14) runs in load_candidates, before either top-50 list is cut (D-06)
- [Phase 40]: 40-03: with only unbuilt --type values, _run_find opens and closes each store but never calls find, so no embedder loads; the D-16 line goes to stderr with exit 0
- [Phase 40]: 40-04: mnv.find.resolve_stores picks --store, chosen collections (checked against config.collections before any path is built) or every configured collection in name order; unknown and no-collection cases are ConfigError lines with exit 1
- [Phase 40]: 40-04: open_find_store refuses a store whose format_version is not 2 (rebuild hint), closing the connection first; the existing missing-store line also covers an unbuilt collection store
- [Phase 40]: 40-04: _MEETING_PREDICATES (date bounds plus bound $include_duplicates) is shared by every find projection and the BM25 allowed CTE; N, avgdl and df stay whole-store
- [Phase 40]: mnv show returns the meeting from the first store, in collection name order, that holds the id; an unknown or empty id is one mnv: error: line with exit 1 (SEM-005, D-13)
- [Phase 40]: mnv show header is <title><TAB><date or no date> (Assumption A11); title, date, speaker and text pass through _field
- [Phase 41]: 41-01: archived change folder is openspec/changes/archive/2026-12-15-add-collections-and-hybrid-search; later plans link this path
- [Phase 41]: 41-01: STO-002 and COL-001 to COL-004 ticked in v7.0-REQUIREMENTS.md per orchestrator decision 2; LAY-002 points at the archived layers delta
- [Phase 41]: 41-02: the v7.0 audit lists two tech-debt items (STO-002 MCP prefix check, #105) and maps phase 41 to 'this closeout PR (ticket #111)', no guessed number
- [Phase 41]: 41-03: MILESTONES v7.0 closeout names two deferred gaps only (STO-002 MCP prefix check, #105), matching the audit
- [Phase 41]: 41-03: PROJECT.md Next milestone says only Awaiting milestone planning.; the milestone 8 change is not named
- [Phase 42]: Reuse the build lock and staged store writer for enrichment; derive segment embeddings from refreshed windows.

### Roadmap Evolution
- Phase 98 added: Ticket 229 - Open milestone v15.0 for parallel lanes
- Phase 97 added: Ticket 202 - Close milestone v14.0 and archive ranking-for-every-language
- Phase 92 added: Ticket 197 - Open milestone v14.0 for parallel lanes
- Phase 91 added: Ticket 210 - Close milestone v12.0 and archive both changes
- Phase 90 added: Ticket 179 - Public QMSum benchmark
- Phase 87 added: Ticket 176 - Path checks for every entry point
- Phase 88 added: Ticket 177 - Dependency audit in CI
- Phase 79 added: Ticket 204 - Open milestone v12.0 for parallel lanes
- Phase 78 added: Ticket 172 - Close milestone v11.0 and archive first-answer-in-minutes
- Phase 73 short help executed. See [plan 73-01](milestones/v11.0-phases/73-short-help/73-01-SUMMARY.md).
- Phase 77 added: Ticket 214 - macOS access control test maintenance
- Phase 77 planned: 77-01-PLAN.md

- Phase 69.1 added: Ticket 184 - Open milestone v11.0 for parallel lanes

- Phase 69 added: Ticket 163 - Close milestone v10.0 and archive the component audit

- Phase 68 added: Ticket 194 - Cross-language retrieval audit correction

- Phase 58 added: Ticket 162 - Benchmark set and baseline

- Phase 57 added: Ticket 150 - Close milestone v9.0 and archive add-answers-and-evals

- Phase 54 added: Ticket 143 - Answer mode and cited responses

- Phase 53 added: Ticket 141 - Close milestone v8.0

- Phase 52 added: Ticket 137 - Short segment phrase validation and replay

- Executed phase 50 for ticket 127 (enrichment cache replay after partial rejection). The offline regression, enrichment suite, full default suite and Ruff passed.

- Standalone phase 51 for ticket 105 (Google Doc renames and duplicate links) is executed outside v8.0. All 15 rename cases passed after review. The earlier full offline suite and Ruff passed.

- Standalone phase 49 for ticket 88 (CFG-007) is executed outside v8.0. Plan 49-01 passed its focused regression checks; the orchestrator owns repository gates.

- Standalone phase 48 for ticket 123 (STO-002) is executed outside v8.0. Plan 48-01 passed the six regression cases, full offline suite and lint.
- Added standalone phase 47 for ticket 120 outside v8.0. Plan 47-01 executed and passed the offline suite and lint.
- Added standalone phase 46 for ticket 82 outside v8.0.
- Phase 46 plan 01 executed and passed the project gates. Phase verification passed all three plan checks.
- Phase 41 added: Close milestone v7.0 (ticket #111)
- Phase 28 added: Let the agent write its own queries (ticket 59)
- Phase 1 added: CI: ruff and pytest in GitHub Actions (ticket 1, CI-001)
- Phase 3 added: Chunking (ticket #4, ING-003)
- Phase 7 added: Read .vtt transcripts (ticket 3, ING-002)
- Phase 8 added: BM25 index and mnv index command (ticket #5, IDX-001)
- Phase 9 added: Chunking: skip utterances with empty text (ticket 7, ING-003)
- Phase 10 added: Command-line search with citations (ticket 6, SRCH-001)
- Phase 12 added: Meeting API: GET /api/meetings/<id> (ticket 21, API-002)
- Phase 13 added: Search API (ticket 20, API-001)
- Phase 14 added: Search page (ticket 22, WEB-001)
- Phase 15 added: Results open the meeting at the cited time (ticket 24, WEB-003); 12-14 are taken by tickets 21, 20, 22 in this run
- Phase 16 added: PR screenshots: template, CI media check, agent rule (ticket 25, PRC-001)
- Phase 17 added: Meeting page: /meetings/<id> (ticket 23, WEB-002)
- Phase 18 added: Move page rendering out of api.py into web.py (ticket 28)
- Phase 19 added: mnv serve: run the web app locally (ticket 29)
- Phase 20 added: mnv search: --limit N option (ticket 38, SRCH-002)
- Phase 27 added: MCP server (ticket 58, MCP-001).
- Phase 37 added: Wire readers into sync and add (ticket #93, SRC-005, SRC-009, SRC-004)

- Phase 28-01 integrated the server and bounded executor in f41b99d. The six public-client scenarios are in tests/test_mcp_query.py.

- Phase 29 added: Lock down agent queries (ticket 60, MCP-004)

- Phase 30 added: Search and open context (ticket 61, MCP-005, MCP-006). Ticket 58 supplies the MCP server in phase 27.
- Ticket 61 integrated the handlers on the phase 27 server base d0efb80. All 22 original server checks passed on t61. The orchestrator owns the ticket 58 retry.

- Phase 31 added: Retrieval eval (ticket 62, EVAL-001)
- Phase 39.1 inserted after Phase 39: Fix duplicate links after build for unreadable kept meetings and removal-only plans (ticket #104) (URGENT)

### Blockers/Concerns

- The owner checkpoint closed with commit `e1bf095` and its context test in `fd79420`.
- The three reader checks left by ticket #77 (phase 36) are resolved by phase 37 (ticket #93). `mnv sync` and `mnv add` now read each file with its reader and print the parse summary. The `pending_checks` rows in Deferred Items name the covering tests.

### Quick Tasks Completed

| # | Description | Date | Commit | Status | Directory |
|---|-------------|------|--------|--------|-----------|
| 261210-0tc | Integrate corrected MCP query executor and fetch ambiguity handling | 2026-12-10 | 0e4a7f0 | Verified | [261210-0tc-integrate-corrected-mcp-query-executor-a](./quick/261210-0tc-integrate-corrected-mcp-query-executor-a/) |
| 261210-115 | Port remaining MCP dependency regressions for ticket 58 | 2026-12-10 | 1a81589 | Verified | [261210-115-port-missing-mcp-dependency-regressions-](./quick/261210-115-port-missing-mcp-dependency-regressions-/) |
| 261210-0p1 | Integrate ticket 59 review fixes | 2026-12-10 | e63c93e | passed | [261210-0p1-integrate-ticket-59-review-fixes](./quick/261210-0p1-integrate-ticket-59-review-fixes/) |
| 261210-117 | Preserve literal meeting IDs for ticket 59 | 2026-12-10 | 5b7c654 | passed | [261210-117-preserve-literal-meeting-ids-for-ticket-](./quick/261210-117-preserve-literal-meeting-ids-for-ticket-/) |
| 261210-1bi | Reconcile ticket 58 with pinned integration | 2026-12-10 | c85f3b0 | passed | [261210-1bi-reconcile-ticket-58-with-pinned-integrat](./quick/261210-1bi-reconcile-ticket-58-with-pinned-integrat/) |
| 261210-0e1 | Repair ticket 60 query handling | 2026-12-10 | 3c90952 | passed | [261210-0e1-repair-ticket-60-query-handling](./quick/261210-0e1-repair-ticket-60-query-handling/) |
| 261210-1j6 | Reconcile ticket 60 with pinned integration | 2026-12-10 | ec881e9 | Verified | [261210-1j6-reconcile-ticket-60-phase-29](./quick/261210-1j6-reconcile-ticket-60-phase-29/) |
| 261210-1ph | Reconcile ticket 61 phase 30 with pinned integration | 2026-12-10 | 408f9ac | Verified | [261210-1ph-reconcile-ticket-61-phase-30](./quick/261210-1ph-reconcile-ticket-61-phase-30/) |
| 261210-0dx | Reuse the eval embedder and verify installed CLI streams | 2026-12-10 | 348aab6 | passed | [261210-0dx-quiet-model-backed-retrieval-eval](./quick/261210-0dx-quiet-model-backed-retrieval-eval/) |
| 261210-20a | Reconcile phase 31 with reviewed MCP integration | 2026-12-10 | 1676083 | Verified | [261210-20a](./quick/261210-20a-reconcile-phase-31-with-reviewed-integra/) |
| 261214-c7m | Close milestone v6.0 and start milestone v7.0 (ticket #95) | 2026-12-14 | 65f5643 | Executed (EMB-001 strict warning accepted, #96) | [261214-c7m](./quick/261214-c7m-close-v6-0-and-start-v7-0/) |
| 261215-3w1 | mnv find refuses openai store with mismatched prefixes (ticket 107, STO-002) | 2026-12-15 | 1b849f3 | — | [261215-3w1-mnv-find-refuses-openai-store-with-misma](./quick/261215-3w1-mnv-find-refuses-openai-store-with-misma/) |
| 261220-8qg | Concurrent first syncs (ticket #124) | 2026-12-20 | 33f12fc | Tested | [261220-8qg](./quick/261220-8qg-serialize-first-sync-manifest-initializa/) |
| 261220-bgm | Correct ticket 131 enrichment prompt lines | 2026-12-20 | ae9c3c0 | complete | [261220-bgm-correct-ticket-131-enrichment-prompt-lin](./quick/261220-bgm-correct-ticket-131-enrichment-prompt-lin/) |
| 261225-p44 | Shorten OpenSpec bodies for ticket 96 | 2026-12-25 | f6cdcc2 | Tested | [261225-p44](./quick/261225-p44-shorten-current-openspec-requirement-bod/) |

## Deferred Items

Items acknowledged and deferred at milestone close, most recent first:

| Category | Item | Status | Deferred At | Milestone |
|----------|------|--------|-------------|-----------|
| tech_debt | STO-002: the MCP query paths (`make_query_embedder` in `src/mnv/mcp_query.py`; `_prepare_store_embedder` in `src/mnv/mcp_query_safety.py` with `src/mnv/mcp_embed_worker.py`) do not compare an openai store's prefixes with the embed role (quick task 261215-3w1 follow-up) | resolved by phase 48 (PR #126) | 2026-12-15 | v7.0 |
| tech_debt | #105: a Google Doc renamed to a `.txt` title (phase 39.1 probe P9) | resolved by phase 51 (PR #136) | 2026-12-15 | v7.0 |
| pending_checks | SRC-005: a source format reaches the reader through mnv sync (tests/test_cli_sync.py::test_sync_source_format_chooses_the_reader, tests/test_gdrive.py::test_drive_source_format_chooses_the_reader) | resolved by phase 37 (ticket #93) | 2026-12-13 | v6.0 |
| pending_checks | SRC-005: mnv add --format selects the reader (tests/test_cli_add.py::test_add_format_chooses_the_reader) | resolved by phase 37 (ticket #93) | 2026-12-13 | v6.0 |
| pending_checks | SRC-009: mnv sync and mnv add print one parse-summary line per file read (tests/test_cli_sync.py::test_sync_twice_reports_new_then_unchanged, tests/test_gdrive.py::test_drive_source_exports_doc_and_downloads_vtt, tests/test_cli_add.py::test_add_upload_registers_weekly_sync); zero utterances is an error (tests/test_cli_sync.py::test_sync_suffix_edges, tests/test_cli_add.py::test_add_file_without_utterances_is_refused) | resolved by phase 37 (ticket #93) | 2026-12-13 | v6.0 |
| verification_gaps | 36/36-VERIFICATION.md: two first mnv sync runs at once on an empty data_dir; one fails with "database is locked" (no rows lost, a rerun works) | addressed by ticket #124 (33f12fc) | 2026-12-14 | v6.0 |
| verification_gaps | 01/01-VERIFICATION.md (archived v1.0) | human_needed | 2026-12-06 | v2.0 |
| verification_gaps | 07/07-VERIFICATION.md (archived v1.0) | gaps_found | 2026-12-06 | v2.0 |

## Performance Metrics

| Plan | Duration | Tasks | Files |
|------|----------|-------|-------|
| Phase 1 P01 | 5min | 3 tasks | 2 files |
| Phase 02 P01 | 3 min | 3 tasks | 2 files |
| Phase 3 P01 | 3 min | 3 tasks | 2 files |
| Phase 07 P01 | 5min | 3 tasks | 2 files |
| Phase 9 P01 | 3 min | 3 tasks | 2 files |
| Phase 10 P01 | 3 min | 3 tasks | 5 files |
| Phase 11 P01 | 4 min | 3 tasks | 2 files |
| Phase 12 P01 | 3 min | 2 tasks | 3 files |
| Phase 12 P02 | 10 min | 3 tasks | 4 files |
| Phase 13 P01 | 15min | 2 tasks | 7 files |
| Phase 13 P02 | 20min | 3 tasks | 4 files |
| Phase 15 P01 | 25 min | 3 tasks | 8 files |
| Phase 16 P01 | 8 min | 3 tasks | 6 files |
| Phase 17 P01 | 20 min | 3 tasks | 3 files |
| Phase 18 P01 | 3 min | 3 tasks | 5 files |
| Phase 19 P01 | 8 min | 3 tasks | 5 files |
| Phase 24 P01 | 5 min | 2 tasks | 4 files |
| Phase 24 P02 | 4 min 30 sec | 3 tasks | 4 files |
| Phase 29 P01 | 7min | 3 tasks | 2 files |
| Phase 29 P02 | 6min 44s | 2 tasks | 5 files |
| Phase 35 P01 | 9min | 3 tasks | 9 files |
| Phase 35 P02 | 17min | 3 tasks | 8 files |
| Phase 35 P03 | 7min | 2 tasks | 7 files |
| Phase 35 P04 | 13 min | 3 tasks | 10 files |
| Phase 35 P05 | 7min | 2 tasks | 9 files |
| Phase 35 P06 | 9min | 3 tasks | 9 files |
| Phase 35 P07 | 22min | 3 tasks | 7 files |
| Phase 35 P08 | 3min | 2 tasks | 3 files |
| Phase 36 P01 | 11 min | 2 tasks | 5 files |
| Phase 36 P02 | 7min | 3 tasks | 6 files |
| Phase 36 P03 | 7 min | 2 tasks | 3 files |
| Phase 36 P04 | 8 min | 3 tasks | 4 files |
| Phase 36 P05 | 9 min | 3 tasks | 7 files |
| Phase 37 P01 | 10 min | 3 tasks | 7 files |
| Phase 37 P02 | 7min | 2 tasks | 5 files |
| Phase 37 P03 | 8 min | 2 tasks | 4 files |
| Phase 38 P01 | 18 min | 4 tasks | 12 files |
| Phase 38 P02 | 5min | 2 tasks | 5 files |
| Phase 38 P03 | 4min | 2 tasks | 2 files |
| Phase 38 P04 | 13 min | 2 tasks | 3 files |
| Phase 38 P05 | 10 min | 2 tasks | 8 files |
| Phase 38 P06 | 5 min | 2 tasks | 2 files |
| Phase 38 P07 | 8 min | 2 tasks | 4 files |
| Phase 38 P08 | 11 min | 2 tasks | 3 files |
| Phase 39 P01 | 15min | 2 tasks | 9 files |
| Phase 39 P02 | 12min | 3 tasks | 6 files |
| Phase 39 P04 | 7min | 2 tasks | 3 files |
| Phase 39 P08 | 6min | 2 tasks | 1 files |
| Phase 39 P03 | 7min | 3 tasks | 2 files |
| Phase 39 P05 | 6min | 2 tasks | 4 files |
| Phase 39 P07 | 4min | 2 tasks | 3 files |
| Phase 39 P06 | 10min | 3 tasks | 4 files |
| Phase 39.1 P01 | 8min | 3 tasks | 2 files |
| Phase 40 P01 | 7 min | 3 tasks | 3 files |
| Phase 40 P02 | 5 min | 2 tasks | 3 files |
| Phase 40 P03 | 7 min | 3 tasks | 3 files |
| Phase 40 P04 | 8 min | 3 tasks | 4 files |
| Phase 40 P05 | 5min | 2 tasks | 3 files |
| Phase 41 P01 | 3min | 3 tasks | 98 files |
| Phase 46 P01 | 4min 11s | 2 tasks | 2 files |
| Phase 48 P01 | 5min 38s | 2 tasks | 5 files |
| Phase 49 P01 | 1min 41s | 2 tasks | 2 files |

## Session

### Phase 101 session

Last session: 2026-12-29T14:12:21Z
Stopped at: Review phase 101 execution
Resume file: .planning/ROADMAP.md

### Phase 104 session

Last session: 2026-12-29T20:21:32.338Z
Stopped at: Phase 104 execution complete
Resume file: .planning/phases/104-cite-the-matching-passage/104-03-SUMMARY.md
