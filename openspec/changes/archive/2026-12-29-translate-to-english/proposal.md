# Translate everything to English (milestone 12)

## Why
The owner decided on two language modes, with English as the focus: in the main mode everything that comes in is translated to English; the other mode supports many languages directly (milestone 14, `ranking-for-every-language`). The milestone 10 audit showed that today a question in English finds 1 of 54 answers in Spanish, French or German meetings. Translating meetings and questions to English lets the English keyword index and the small default embedder work for every language.

## What changes
- A `translate` model role and a pinned free local translator, chosen by measurement (TRN-001, TRN-002).
- `language.mode: english` translates each utterance at ingest, keeps the original text and times next to the translation, and indexes the English text (TRN-003).
- Questions in another language are translated before search (TRN-004).
- A store remembers its mode; using it in the other mode is refused with a rebuild hint (TRN-005).
- Translation is resumable and cached, and every search entry point and result shows both texts (TRN-007, TRN-008).
- The benchmark gains questions asked in other languages; both modes are measured and recorded, and `english` is the default (BEN-007, TRN-006).

## Impact
- Ingest, find, ask, show, MCP results (original and English text), the configuration table, `bench/`, `docs/audit/`.
- A local translator model is downloaded on first use of the english mode; its size is stated in the README.

## Non-goals
- No change to rank fusion (milestone 14). No transcript is sent to an outside service unless a user configures a provider for the `translate` role.
