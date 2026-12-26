# Design: translate to English

## D1. Translate per utterance, keep the original
Each utterance is translated on its own, so speaker, start and end times stay exact. The store keeps `text_original`, `text` (English) and `language`. Search, windows and the keyword index use the English text; citations and `mnv show` print the original and, when it differs, the English text under it.

## D2. Who translates
The `translate` role accepts `local` (a pinned open model that runs on CPU), any chat provider (`openai` and its presets) or `command`. The default is `local`. A provider is used only when the user configures it, because it sends transcripts out. Tests use recorded translations (replay, like EVAL-007), never a live model.

## D3. Choosing the local model
Candidates must have a licence that allows commercial use (no CC BY-NC models). The choice is measured on a parallel set written for this project: chrF against reference translations, the share of names, numbers and code tokens that survive, and seconds per 1,000 words on CPU.

## D4. Only translate what is not English
Utterances whose language is detected as English with confidence are not translated. Results are cached by text hash, so re-ingest translates only new text.

## D5. Default mode by numbers
The default becomes `english` when, on the benchmark with cached weights, it beats `multilingual` on the cross-language and other-language questions by the milestone 10 D4 quality rule and does not lose on English questions (lower bound above -0.02). Otherwise the default stays `multilingual` and the report says why.
