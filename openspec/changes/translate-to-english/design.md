# Design: translate to English

## D1. Translate per utterance, keep the original
Each utterance is translated on its own, so speaker, start and end times stay exact. The store keeps `text_original`, `text` (English) and `language`. Windows and vectors use the English text; the keyword index holds both texts, so an exact phrase in the original language is still found; citations and `mnv show` print the original and, when it differs, the English text under it.

## D2. Who translates
The `translate` role accepts `local` (a pinned open model that runs on CPU), any chat provider (`openai` and its presets) or `command`. The default is `local`. A provider is used only when the user configures it, because it sends transcripts out. Tests use recorded translations (replay, like EVAL-007), never a live model.

The local adapter splits at line breaks and after `．`, `。`, `！` and `？`. The marks `.`, `!`, `?` and `…` end a sentence only before whitespace or the end of the text. This keeps numbers, versions and addresses intact. The adapter cuts longer spans into pieces of at most 40 words and joins the translations in order.

## D3. Choosing the local model
Candidates must have a licence that allows commercial use (no CC BY-NC models). Quality is measured as chrF on the public FLORES-200 devtest sentences (CC BY-SA 4.0), downloaded by a script at a pinned revision with checksums and not committed. Survival of names, numbers, dates and code tokens is measured on sentences written for this project, which needs no reference translation. Speed is seconds per 1,000 words on CPU. The model with the best mean chrF over es, fr, de and uk wins among those that keep at least 95% of protected tokens; ties go to the smaller download.

## D4. Only translate what is not English
For ingest, py3langid ranks languages for every utterance, including short ones. Each utterance votes for its top language with that language's probability as its weight. The meeting languages are English and every language with at least 10% of the meeting's total vote weight. Each utterance keeps its top language at probability 0.9 or higher. Below 0.9 it takes the highest-scoring meeting language.

Ingest stores that language before applying the following rules in order.

1. English keeps its original text and adds nothing to the summary.
2. An utterance needs at least three words separated by whitespace or six letters from Han, Hiragana, Katakana, Thai, Lao, Khmer or Myanmar scripts. Only letters from these scripts count toward six. Anything shorter keeps its original text and adds one to the short total, even for an unsupported language.
3. An unsupported language keeps its original text and adds one to that language's count.
4. Ingest translates the rest. A failed translation keeps the original text, adds one to the failure count and is retried on re-ingest.

For questions, py3langid ranks each question independently. Use its top language if its probability is at least 0.4. If the configured translate role does not support that language, search with the original question and report the detected language and "not translated". Below 0.4, use the highest-scoring language among English and the languages of the searched stores. A language qualifies when at least 10% of the utterances in a store have that language. With multiple collections, take the union of the languages that qualify in each searched collection.

Questions have no minimum length. Never send English questions to the translator. In English mode, translate other questions before search and show both forms. If translation fails or is unavailable, search with the original question and say it was not translated. Multilingual stores search the original question.

## D5. Default mode
`english` is the default: the owner chose it as the main mode. `multilingual` here means today's behaviour without translation; milestone 14 improves it and measures both modes again. Both modes are measured per tag; if english mode loses on English questions (lower bound of the D4 gain below -0.02), the report says so and a follow-up ticket is opened, but the default stays.

## D6. Answers and quotes
The answer is written in the question's language. Citations show the original text with its speaker and time, and the English text under it. Quote validation (ENR-004) accepts a quote from either text.
