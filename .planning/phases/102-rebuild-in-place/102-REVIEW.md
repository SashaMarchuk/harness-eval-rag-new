---
phase: 102-rebuild-in-place
reviewed: 2027-01-02
depth: independent review at aebaf442, second review at 8f69d37a
status: passed with remarks, the last change is not reviewed
---

# Phase 102 review

An independent review found no blocker and no data loss. Its findings and the fixes:

| Finding | Fix | Test |
| --- | --- | --- |
| Evaluation commands named a bare `mnv rebuild` for another store | Each open store keeps its own command, and every later check uses it | test_every_command_names_its_store, test_summary_evaluation_names_its_store |
| MCP `search` and `get` showed a folder that the shell quotes | Clients get the fixed `<store>` command. A file that cannot be opened is named without its folder | test_tool_errors_hide_the_folder, test_tool_errors_of_another_index_folder |
| `mnv serve` advised an import on a mismatch | The 503 text names `mnv rebuild`, or the collection | test_page_names_the_command |
| A refused store could cost provider requests | Every meeting is built in memory with zero vectors and compared before the first embedding | test_refused_store_sends_no_request |
| Advice texts for unsaved changes, missing translations, `embed: off` and a folder that starts with a dash | Each names the next step | test_store_with_unsaved_changes, test_linked_database_file, test_missing_extra_says_to_rebuild_again, test_every_command_names_its_store |

The changed page text: [search](102-search-mismatch.png) and [meeting](102-meeting-mismatch.png).

The second review confirmed the fixes. It found that the first form of the early check wrote the whole store twice. The check in memory replaces it. That change and the advice for an incomplete DuckDB log came after the second review.

A failure in the middle of a rebuild starts again from zero. This is accepted.
