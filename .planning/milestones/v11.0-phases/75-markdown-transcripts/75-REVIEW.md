---
phase: 75-markdown-transcripts
reviewed: 2026-12-27T09:57:42Z
depth: standard
files_reviewed: 17
files_reviewed_list:
  - README.md
  - pyproject.toml
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/demo.py
  - src/mnv/doctor.py
  - src/mnv/index.py
  - src/mnv/ingest.py
  - src/mnv/markdown.py
  - tests/test_cli_add.py
  - tests/test_cli_ingest.py
  - tests/test_cli_sync.py
  - tests/test_config_docs.py
  - tests/test_console_script.py
  - tests/test_demo.py
  - tests/test_doctor.py
  - tests/test_ingest_markdown.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 75 Markdown transcripts

## Summary

I reviewed the same 17 files after commit 85e7441 (fence spans before YAML detection). All 54 Markdown reader and console dependency checks passed. The tests cover every previous finding.

## Narrative Findings (AI reviewer)

No open findings. Both fence styles preserve the literal title and rule in Ana’s reply. Ben starts on line 8. Invalid metadata before a fence still raises an error. The earlier lowercase key ambiguity remains documented in the first fix log.

---

## Previous review evidence

---
phase: 75-markdown-transcripts
reviewed: 2026-12-27T09:56:17Z
depth: standard
files_reviewed: 17
files_reviewed_list:
  - README.md
  - pyproject.toml
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/demo.py
  - src/mnv/doctor.py
  - src/mnv/index.py
  - src/mnv/ingest.py
  - src/mnv/markdown.py
  - tests/test_cli_add.py
  - tests/test_cli_ingest.py
  - tests/test_cli_sync.py
  - tests/test_config_docs.py
  - tests/test_console_script.py
  - tests/test_demo.py
  - tests/test_doctor.py
  - tests/test_ingest_markdown.py
findings:
  critical: 1
  warning: 0
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

# Phase 75 Markdown transcripts

## Summary

I checked the same 17 files and repeated the five original cases. All five now give the expected results. A combined case still fails when a speaker precedes a fence.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01 (BLOCKER) A fence after speech can trigger a YAML error

**File** `src/mnv/markdown.py:18-39,65-71`

The reader rejects this transcript with `invalid Markdown front matter`.

````text
---

Ana: hello
~~~
title: private
---
~~~
Ben: hi
````

The first line after the opening rule is speech. The leading fence check misses the fence on line 4. The YAML fallback then mistakes the literal title on line 5 for metadata. Removing that line lets both speakers through. The same problem occurs with a backtick fence.

**Fix** Check for fenced blocks before using a candidate closing rule or metadata key. Preserve actual YAML blocks with explicit metadata. Test both fence styles and verify Ana's text is `hello title: private ---` and Ben starts on line 8.

---

## Previous review evidence

---
phase: 75-markdown-transcripts
reviewed: 2026-12-27T09:52:20Z
depth: standard
files_reviewed: 17
files_reviewed_list:
  - README.md
  - pyproject.toml
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/demo.py
  - src/mnv/doctor.py
  - src/mnv/index.py
  - src/mnv/ingest.py
  - src/mnv/markdown.py
  - tests/test_cli_add.py
  - tests/test_cli_ingest.py
  - tests/test_cli_sync.py
  - tests/test_config_docs.py
  - tests/test_console_script.py
  - tests/test_demo.py
  - tests/test_doctor.py
  - tests/test_ingest_markdown.py
findings:
  critical: 4
  warning: 1
  info: 0
  total: 5
  necessity: 0
status: issues_found
---

# Phase 75 Markdown transcripts

## Summary

I reviewed the source, configuration, documentation and test diff. I reproduced five cases with the local transcript reader. The console script test includes the pinned Markdown dependency.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01 (BLOCKER) Bracketed speakers disappear

**File** `src/mnv/markdown.py:79-103`, `src/mnv/ingest.py:883-889`

CommonMark consumes `[Ana]: hello` as a link definition. The input `# Notes\n[Ana]: hello\nBen: hi` returns only Ben on line 3. Two bracketed speakers alone raise a no-utterances error.

**Fix** Disable the reference block rule for transcripts. Test both mixed and bracketed-only speakers with physical line numbers.

### CR-02 (BLOCKER) A heading before the first reply defeats the speaker exception

**File** `src/mnv/markdown.py:86-95`, `tests/test_ingest_markdown.py:175-185`

Remove the blank before the closing rule in the heading regression test. With `---\n\n# Notes\n\nAna: hello\n---\nBen: hi`, only Ben survives. Front matter detection recognizes Ana. The parser then treats her reply as an underlined heading. The exception requires the reply on line 2.

**Fix** Carry the rejected front matter span into block parsing. Preserve the speaker block that ends at its closing rule. Test both blank variants and a later genuine underlined heading.

### CR-03 (BLOCKER) A literal separator triggers a front matter error

**File** `src/mnv/markdown.py:15-22,35-68`

The input `---\n\n```\nApproved\n---\n```\nDone` raises `invalid Markdown front matter`. The first rule starts the document. The next rule belongs to the fence. The reader tries YAML before checking the fence.

**Fix** Recognize an opening Markdown fence after the rule before treating its contents as YAML. Test both fence styles and keep the explicit invalid metadata checks.

### CR-04 (BLOCKER) Deep quotes silently lose text

**File** `src/mnv/markdown.py:79-108`

After `A\n\n`, append `" >" * 20 + "Important"`. Only A remains. At 19 markers both utterances survive. The parser skips nested content at its default depth limit. The reader accepts the partial token stream.

**Fix** Detect skipped nonblank source spans. Preserve their text or reject the file with a clear error. Test both sides of the depth limit.

## Warnings

### WR-01 (WARNING) Fenced text can change speaker attribution

**File** `src/mnv/markdown.py:96-107`, `src/mnv/ingest.py:261-271,883-889`

The input `Ana: hello\n~~~\nStatus: pending\n~~~` creates a second speaker named Status. The reader discards the literal marker before speaker detection. A fenced `# Inside` before Ana also becomes the meeting title.

**Fix** Keep the code block flag through speaker and header parsing. Test a literal label after a reply and a literal heading before it.

---

## Previous review evidence

---
phase: 75-markdown-transcripts
reviewed: 2026-12-27T07:10:41Z
depth: standard
files_reviewed: 8
files_reviewed_list:
  - README.md
  - src/mnv/config.py
  - src/mnv/ingest.py
  - src/mnv/markdown.py
  - tests/test_cli_add.py
  - tests/test_cli_ingest.py
  - tests/test_cli_sync.py
  - tests/test_ingest_markdown.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 75 Markdown transcripts

## Summary

The follow-up review checked all eight files. The fix in d74b246 (speech after Markdown headings) preserves the title and both replies. I ran the original examples with and without the second speaker. All four returned Ana on line 5. When present, Ben appeared on line 9.

## Narrative Findings (AI reviewer)

No new findings. The earlier lowercase key ambiguity remains documented in the fix log.
