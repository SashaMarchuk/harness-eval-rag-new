# Design: translate to English

## D1. Translate per utterance, keep the original
Each utterance is translated on its own, so speaker, start and end times stay exact. The store keeps `text_original`, `text` (English) and `language`. Windows and vectors use the English text; the keyword index holds both texts, so an exact phrase in the original language is still found; citations and `mnv show` print the original and, when it differs, the English text under it.

## D2. Who translates
The `translate` role accepts `local` (a pinned open model that runs on CPU), any chat provider (`openai` and its presets) or `command`. The default is `local`. A provider is used only when the user configures it, because it sends transcripts out. Tests use recorded translations (replay, like EVAL-007), never a live model. The local adapter splits utterances into sentences, cuts longer spans into pieces of at most 40 words and joins the translations in order.

## D3. Choosing the local model
Candidates must have a licence that allows commercial use (no CC BY-NC models). Quality is measured as chrF on the public FLORES-200 devtest sentences (CC BY-SA 4.0), downloaded by a script at a pinned revision with checksums and not committed. Survival of names, numbers, dates and code tokens is measured on sentences written for this project, which needs no reference translation. Speed is seconds per 1,000 words on CPU. The model with the best mean chrF over es, fr, de and uk wins among those that keep at least 95% of protected tokens; ties go to the smaller download.

## D4. Only translate what is not English
Language is detected with py3langid (already a dependency). An utterance is translated only when it has at least 3 words and its detected language is not English with probability at least 0.9; shorter or uncertain utterances ("ok", names) keep their text. A language the model does not support keeps its original text and is counted. Translations are cached by text hash, model and revision; a crash keeps finished translations, and re-ingest retries failed ones.

## D5. Default mode
`english` is the default: the owner chose it as the main mode. `multilingual` here means today's behaviour without translation; milestone 14 improves it and measures both modes again. Both modes are measured per tag; if english mode loses on English questions (lower bound of the D4 gain below -0.02), the report says so and a follow-up ticket is opened, but the default stays.

## D6. Answers and quotes
The answer is written in the question's language. Citations show the original text with its speaker and time, and the English text under it. Quote validation (ENR-004) accepts a quote from either text.
