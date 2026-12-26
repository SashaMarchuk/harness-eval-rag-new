---
phase: 63-lexical-search-and-fusion-audit
plan: "02"
requirements-completed: []
---

# Lexical adapters

Ticket 157's operator approved the reviewed MIT wheels for bm25s 0.3.17 and tantivy 0.27.0 in isolated runs. Both imported and returned the expected boat and train spans for ferry and Київ. Empty and punctuation-only queries agreed. SQLite passed the offline fixture.

The runner now strips exact pins for distribution metadata lookups. It retains the pins in installation diagnostics. The offline tests cover missing packages, score mapping and installed size.
