# Meeting Notes Vectorization

A small local search over meeting transcripts. It reads transcript files, splits them into search windows with the speaker and the time, builds a local DuckDB store and finds the windows that answer a question, with a citation to the meeting and the time. Each reader rounds utterance starts down to whole seconds so citations never start after the words.

Search uses convex fusion by default. Set `search.fusion: rrf` for reciprocal rank fusion. Set `search.keyword_weight` from 0 to 1 to control the keyword share. When the question and indexed text have different known languages, convex fusion uses the full normalised vector score. Existing stores need no rebuild.

Search combines BM25 keyword scores with local embeddings. The default embedding backend, model2vec, runs the open-source model `minishlab/potion-base-8M` locally. On first real use it downloads revision `bf8b056651a2c21b8d2565580b8569da283cab23` from Hugging Face and caches it for reuse. It needs no API keys or paid services.

The [embedding audit](docs/audit/embeddings.md) selected `potion-base-8M` for English and `potion-multilingual-128M` for multilingual search. Both use 256 dimensions. The larger English candidate failed the QMSum training check. The multilingual model raised recall@5 from 0.167 to 0.623 on the pooled questions. On questions in the meeting language it fell from 0.742 to 0.656, a loss of 0.086. The larger model has 512 MB of weights. The English default has about 30 MB.

## Install

To use `mnv` from any folder, install it as a tool with [uv](https://docs.astral.sh/uv/). You need no checkout.

```sh
uv tool install git+https://github.com/SashaMarchuk/harness-eval-rag-new
mnv demo
```

Three features need an optional extra: `gdrive` for Google Drive sources, `translate` for the local translator and `rerank` for local reranking. Name all the extras you need in one command, because a new install replaces the earlier choice.

```sh
uv tool install --force "mini-mnv[gdrive,translate] @ git+https://github.com/SashaMarchuk/harness-eval-rag-new"
```

Run `uv tool upgrade mini-mnv` to update the tool and `uv tool uninstall mini-mnv` to remove it. Both keep your stores.

The examples below run in a checkout. With an installed tool, write `mnv` instead of `uv run mnv`, and use the command above instead of `uv sync --extra`.

## Status

Run `uv run mnv demo` to search three synthetic meetings without configuration. The demo uses a temporary store and prints the meeting, speaker and time for each hit. It uses hybrid search with cached model weights and keyword search alone otherwise. Use `uv run mnv demo --download` to allow a model download.

Run `uv run mnv --help` to see the eight everyday commands. Run `uv run mnv help --all` for the full list. Add `--help` after any command to see its options, for example `uv run mnv find --help`.

Import a folder and a file in one command. The folder can contain subfolders.

```sh
uv sync
mnv="$PWD/.venv/bin/mnv"
sample=$(mktemp -d)
mkdir -p "$sample/notes/team" "$sample/search"
cp data/2026-11-03-weekly-sync.txt "$sample/notes/team/"
"$mnv" ingest "$sample/notes" data/2026-11-10-product-review.txt
(cd "$sample/search" && "$mnv" find "charged twice")
```

In a fresh checkout, both commands use your user data folder. To choose a different folder, set `MNV_HOME` before running both commands. A command's `--store` option takes priority, followed by `index_dir` in your configuration and an existing `index/layers.duckdb` in the current folder.

The first result cites Priya at 00:02:10, the seventh utterance. The default English store shows the indexed text, the original, the language and the position in the last four columns.

```text
mnv	window	2026-11-03-weekly-sync#w0001	1.0000	Weekly sync — 2026-11-03	2026-11-03	00:02:10	Priya	Billing bug: customers on annual plans were charged twice in October. 37 accounts are affected.	Billing bug: customers on annual plans were charged twice in October. 37 accounts are affected.	en	7
mnv	window	2026-11-10-product-review#w0001	0.0000	Product review — 2026-11-10	2026-11-10	00:02:05	Lena	Pricing page: the annual discount banner confused people. Support got 12 tickets.	Pricing page: the annual discount banner confused people. Support got 12 tickets.	en	7
```

Run `uv run mnv serve` to search the same store in your browser. The API and CLI use the same ranking.

Older scripts can use `mnv index` for `mnv ingest` and `mnv search` for `mnv find`. The `chunks` count from `mnv index` counts search windows across the whole store. The `saved` line shows the path to `layers.duckdb`. You can delete an old `index.json` file.

## File paths

Local paths can be absolute or relative to the working directory. For example, `mnv ingest ../notes` can use a folder link. The resolved folder sets the boundary for discovery. Index and ingest report links outside it as `skipped`. Folder sync skips all links it finds. All three skip discovered filenames with drive prefixes, backslashes or encoded separators such as `%2f`. For `mnv add`, use a regular file. The file or its parent folder can be a link.

The same local path rules apply to `--config`, `--store`, `--index-dir`, `data_dir`, `index_dir` and each folder source's `path`. Keep each source cache inside `data_dir/cache/<source>` and each collection store inside `index_dir/<collection>`. A link from a cache or store to an outside file causes an error. For example, use `team` as a collection name. Names such as `../team`, `C:team` and `%2e%2e%2fteam` are refused.

The `.translations`, `data_dir/enrich-cache` and `data_dir/cache` folders belong to mnv.

The first search, or the first import in English mode, unpacks the language model of py3langid (68 MB) into your cache folder, so later ones start faster: `~/Library/Caches/mnv` on macOS, `%LOCALAPPDATA%\mnv\Cache` on Windows, and `$XDG_CACHE_HOME/mnv` or `~/.cache/mnv` elsewhere. It holds no meeting data and you can delete it at any time.

`mnv remove <meeting id> --yes` deletes a meeting for good: its rows, cached copies, translations and summaries. Without `--yes` it lists what would go and changes nothing. Without another option it removes the meeting from every store of the project and the manifest. A copy in the store of your data folder stays when the project has its own store; the output names it with the command that removes it. With `--collection NAME` it removes the source that this collection holds under the ID, wherever that source is stored. With `--store DIR` it clears only that store and its translation cache. Your own file stays. Sync, build and folder ingest skip a removed file until you name it in `mnv ingest` or `mnv add`.

Drive files use hashed cache names. A slash in a Drive title can separate display text, but the title cannot choose a folder. DOCX readers read archive members in memory.

HTTP and MCP look up meeting IDs and collections in the store. The HTTP services have no file upload or static file route. MCP tools accept no file paths, and SQL queries cannot read external files.

HTTP decodes the URL once. For example, the link for the meeting ID `demo%2e` uses `/meetings/demo%252e`. The name check still rejects encoded separators and dot components such as `%2e%2e`.

## Configuration

Run `uv run mnv --config FILE config check` to inspect a file. With no `--config`, `mnv` looks at `MNV_CONFIG`, then `mnv.yaml` in the current directory, then the built-in defaults. Override scalar values with `MNV_` followed by the uppercase path joined with `__`. For example, `MNV_MODELS__EMBED__TYPE=hash` selects `hash` for the configured embed role. Override values are parsed as YAML scalars. Set lists such as `argv` in the file.

For `mnv ingest`, `--embedder` takes precedence over the legacy `MNV_EMBEDDER` selector, which takes precedence over `models.embed`. `MNV_CONFIG` and `MNV_EMBEDDER` are separate selectors.

In the table, `<role>` is `embed`, `summarize`, `answer`, `judge`, `classify` or `translate`. Chat means `summarize`, `answer`, `judge`, `classify` and `translate`. For evaluations, `answer` generates claims and `judge` scores answers and summaries.

Configure each role with a mapping that includes `type`. The embed role accepts `model2vec`, `hash`, `openai` and compatible presets. Chat roles accept `openai`, provider presets and `command`. Only `translate` accepts `local`. It defaults to `local` even when you omit it from `models`. You can set any other role to `off` directly. When you supply a `models` mapping, other omitted roles are `off`.

Required fields must be supplied for the applicable provider. Optional fields are unset by default. Put an environment variable name in `api_key_env` and supply its value through the process environment.

Under `sources`, the Provider column names the source type: `folder` or `gdrive`. A source `<name>` uses lower-case letters, digits and single `-` or `_`. A relative `data_dir` or `path` is relative to the working directory. `format` names the reader for every file of that source: `docx`, `whisper`, `webvtt`, `srt`, `speaker-lines` or `paragraphs`. Without `format`, the reader is detected from the file. Any other name is a configuration error. `credentials_env` names an environment variable. That variable holds the path of a service-account or authorized-user JSON file. `mnv sync [--source NAME]` writes `<data_dir>/manifest.sqlite` and `<data_dir>/cache/<source>/`. `mnv sync` and `mnv add FILE [--format READER]` print a `parsed` line with the parse summary after each file they read. A file with no utterances is an error and is not recorded. Set lists such as `suffixes` and `folder_ids` in the file.

To sync Markdown transcripts, add `.md` to the source’s `suffixes` list. Run `mnv doctor` to find folders with unread Markdown files.

With automatic reader selection, Markdown headings stay out of the spoken text. A single speaker line selects the speaker reader. Otherwise, each paragraph becomes one utterance. You can start the file with a YAML block like this.

```markdown
---
title: Weekly sync
date: 2026-11-03
---
# Notes
Ana: hello
Ben: hi
```

Both fields are optional. Without a title, the reader uses the heading, then the first eligible header line, then the meeting ID. Without a date, it checks the header, the start of the filename and the Google Drive creation time in UTC.

Under `routing.rules`, each rule needs at least one condition and exactly one action, `exclude` and `hold` take `true`, and the section "Collections and routing" shows a worked example.

The [translation benchmark](docs/audit/translation.md) selected `Helsinki-NLP/opus-mt-tc-bible-big-ine-deu_eng_fra_por_spa` at `6b03579ab477751c0642fa61cdc57a56bdfce2a1` (924,864,322 bytes) for local translation.

The table lists the loader defaults. New stores use `english` by default. The `models.translate` setting selects the translator for meetings and questions. See [Questions in English mode](#questions-in-english-mode).

The offline benchmark for questions in other languages overrides the embed default below. Set `MNV_EMBEDDER=hash` and use `--embedder hash` for ingest.

The `model2vec` entry in the configuration table selects the pinned `potion-base-8M` when explicitly configured. The store rules below cover implicit selection.

| Configuration key | Roles | Provider | Default or presence |
| --- | --- | --- | --- |
| `models` | — | Any | Built-in roles |
| `search.fusion` | — | Any | `convex` |
| `search.keyword_weight` | — | Any | `0.5` |
| `language.mode` | — | Any | `english` |
| `models.translate` | — | Any | `local` |
| `models.<role>` | Embed | Any | `model2vec` |
| `models.summarize` | — | Any | `off` |
| `models.answer` | — | Any | `off` |
| `models.judge` | — | Any | `off` |
| `models.classify` | — | Any | `off` |
| `models.<role>.type` | All | Any | Required |
| `models.<role>.base_url` | All | `openai` | Required |
| `models.<role>.model` | All | `openai` | Required |
| `models.<role>.api_key_env` | All | `openai` | Optional |
| `models.<role>.timeout_s` | All | `openai` | `60` |
| `models.<role>.max_concurrency` | All | `openai` | `4` |
| `models.<role>.max_retries` | All | `openai` | `3` |
| `models.<role>.batch_size` | Embed | `openai` | `32` |
| `models.<role>.dimensions` | Embed | `openai` | Optional |
| `models.<role>.query_prefix` | Embed | `openai` | Optional |
| `models.<role>.document_prefix` | Embed | `openai` | Optional |
| `models.<role>.max_input_chars` | Embed | `openai` | `4000` |
| `models.<role>.json_mode` | Chat | `openai` | `auto` |
| `models.<role>.argv` | Chat | `command` | Required |
| `models.<role>.timeout_s` | Chat | `command` | `600` |
| `models.<role>.max_concurrency` | Chat | `command` | `1` |
| `models.<role>.output_field` | Chat | `command` | Optional |
| `answer.retrieve_k` | — | Any | `20` |
| `answer.context_k` | — | Any | `8` |
| `answer.max_context_tokens` | — | Any | `6000` |
| `answer.rerank` | — | Any | `off` (modes: `off`, `classify`, `local`) |
| `answer.support_check` | — | Any | `off` |
| `answer.support_threshold` | — | Any | `0.5` |
| `answer.min_similarity` | — | Any | `off` |
| `answer.min_relevance` | — | Any | `0.5` |
| `data_dir` | — | Any | `.mnv` |
| `sources` | — | Any | No sources |
| `sources.<name>.type` | — | Any | Required |
| `sources.<name>.format` | — | Any | Optional |
| `sources.<name>.suffixes` | — | Any | `[.txt, .vtt, .srt, .json, .docx]` |
| `sources.<name>.path` | — | `folder` | Required |
| `sources.<name>.folder_ids` | — | `gdrive` | Required |
| `sources.<name>.credentials_env` | — | `gdrive` | Required |
| `layers.window_max_tokens` | — | Any | `200` |
| `layers.overlap_max_tokens` | — | Any | `60` |
| `layers.segment_max_windows` | — | Any | `15` |
| `index_dir` | — | Any | `index` |
| `collections` | — | Any | No collections |
| `collections.<name>.description` | — | Any | Optional |
| `routing.rules` | — | Any | No rules |
| `routing.rules[].source` | — | Any | At least one condition |
| `routing.rules[].folder` | — | Any | At least one condition |
| `routing.rules[].name` | — | Any | At least one condition |
| `routing.rules[].participants` | — | Any | At least one condition |
| `routing.rules[].keywords` | — | Any | At least one condition |
| `routing.rules[].collection` | — | Any | Exactly one action |
| `routing.rules[].exclude` | — | Any | Exactly one action |
| `routing.rules[].hold` | — | Any | Exactly one action |
| `routing.classify_threshold` | — | Any | `0.8` |
| `duplicates.threshold` | — | Any | `0.5` |
| `duplicates.review_threshold` | — | Any | `0.3` |
| `duplicates.source_priority` | — | Any | `[]` |
| `enrich.max_calls` | — | Any | Unlimited (`null`) |
| `enrich.max_tokens` | — | Any | Unlimited (`null`) |
| `server.allowed_hosts` | — | Any | `[127.0.0.1:*, localhost:*]` |
| `server.allowed_origins` | — | Any | `[]` |
| `audit.log_queries` | — | Any | `false` |
| `limits.max_file_mb` | — | Any | `50` |
| `limits.max_unpacked_mb` | — | Any | `200` |
| `limits.max_json_depth` | — | Any | `64` |
| `limits.max_line_chars` | — | Any | `100000` |
| `limits.max_results` | — | Any | `50` |
| `limits.max_response_chars` | — | Any | `20000` |
| `limits.timeout_s` | — | Any | `10` |
| `limits.requests_per_minute` | — | Any | Unlimited (`null`) |

Readers count file size and total unpacked DOCX size in units of 1,048,576 bytes. JSON depth counts nested objects and arrays. Line length counts decoded characters in each text line. For Whisper JSON, the reader checks each line of segment text. Values at the limit are allowed. Above it, the reader reports the key and `mnv sync` records `refused` and continues.

Google Drive sources need the optional extra `gdrive`. Install it with `uv sync --extra gdrive`. A Drive source asks only for the `drive.readonly` scope. It reads subfolders and shared drives. It exports Google Docs as plain text. Share the folders with the service account, or use an authorized-user file. Without the extra, a Drive source fails with one error line. The other sources still sync.

## Embedder selection

| Configuration | New store | Existing store writes | Search |
| --- | --- | --- | --- |
| No `models` section, `--embedder` or `MNV_EMBEDDER` | English uses `potion-base-8M`. Multilingual uses `potion-multilingual-128M`. | Keep the recorded embedder. | Use each store’s embedder. |
| `models` omits `embed` or sets `embed: off` and no selector overrides it | Ingest and build stop. | Ingest and build stop. | Use each store’s embedder. |
| Explicit embedder | Use the selected embedder. | A mismatch stops the write. Run `mnv rebuild`. | Use each store’s embedder. |

Before a new multilingual store downloads its weights, the command prints the model name and size on standard error. Run `mnv doctor --offline` to see the model and cache status.

### Rebuild a store

After you change the embedder, a prefix or `language.mode`, run `mnv rebuild`. Use `--store DIR` or `--collection NAME` to choose the store. Without an option it rebuilds the default store. It reads the stored meetings and needs no source file.

A rebuild keeps the meetings, their text, summaries, extracted items, duplicate links and removal records. English mode keeps the original words, so you can switch back. The English text leaves the store then, but its translation cache stays. Without a configured mode, the store keeps its own. Without a configured embedder, it keeps its own too, with one exception: if you switch the mode of a store with the default embedder, it gets the default embedder of the new mode. The multilingual default is a large download, and the command names its size first.

The old store answers searches until the new one is complete. If a rebuild stops, the old store stays. A store from a release before collections (format 1) cannot be rebuilt. Delete it and ingest the files again.

## Translate meetings at ingest

New stores use `language.mode: english` by default. Leave the mode unset to read and update each existing store in its own mode. This also applies to each collection in `mnv build`. Stores without a recorded mode count as multilingual.

To use the original words without translation, set `language.mode: multilingual` in `mnv.yaml`.

```yaml
language:
  mode: multilingual
```

English mode keeps the original words, speaker and times. Keyword search covers both texts. Each utterance votes for its most likely language, weighted by confidence. At 90% confidence or higher, ingest keeps that choice. Otherwise it picks the best match among English and languages with at least 10% of the meeting's vote weight.

Ingest translates supported non-English utterances with at least three words or six letters from Han, Hiragana, Katakana, Thai, Lao, Khmer or Myanmar scripts. It keeps the original text for short utterances, unsupported languages and failed translations. The summary counts these separately and excludes English. Ingest caches completed translations after each batch and retries failures on the next run.

The benchmark measured Spanish, French, German and Ukrainian. The local translator also accepts 62 other languages from the pinned model card that py3langid can detect. The benchmark did not measure those languages. The ingest summary lists each unsupported language code and its utterance count.

The local translator sends no text out. It downloads the pinned model on first use and runs on the CPU. In a checkout, install the optional runtime with `uv sync --extra translate`. For an installed tool, see [Install](#install). Use `uv run --extra translate mnv ingest data` to keep the extra installed.

The extra adds about 634 MB on macOS with Apple silicon and Python 3.13. This is the sum of installed file sizes in the wheel RECORD files for the locked dependencies added by `translate`. The model download adds about 925 MB, measured in [the translation benchmark](bench/results/translation/big.json).

With the mode unset and the extra missing, ingest and build keep the original text and warn once with the number of affected utterances. Install the extra and repeat the command to retry translation. If you explicitly set `language.mode: english`, a missing extra stops an import that needs local translation. A failed model download counts as a translation failure and the next run retries it.

An external provider configured for `models.translate` receives transcript text and questions that need translation. A configured command receives that text on standard input.

To switch modes, set `language.mode` to `english` or `multilingual` and run `mnv rebuild` for each store. An explicit setting must match each store you use.

### Questions in English mode

Ask in your own language with `mnv find`, `mnv semantic`, `mnv ask`, the MCP search tool or the local web page. English questions go straight to search. For other languages, check the English search text next to your question. If translation fails or is unavailable, the search uses your original words and reports `not translated`.

For questions over 1,000 characters, search skips translation and reports `not translated` for non-English questions. This limit applies only to questions. MCP `search` rejects queries over 4,000 characters.

At 40% confidence or higher, the search keeps the detected language. If the translator does not support that language, the search uses the original question and reports the language and `not translated`. Only below 40% confidence does the detector pick the best match among English and languages that account for at least 10% of utterances in any searched collection. There is no minimum length. In an English-only store, one- or two-word questions in another language may stay untranslated.

Use `mnv find --json "¿Cuándo será la próxima reunión?" --store index` to see the original question, the search text and the results. The hit fields `text_original`, `text` and `language` show the original words, the indexed text and the source language. Answers from `mnv ask` and `POST /api/ask` use the question's language.

In English mode, `mnv serve` searches the store in `index_dir` or its configured collections. The page links each result to the matching utterance. The local `GET /api/search` response includes the question fields on each hit. For an empty list, read the percent-encoded JSON in the `X-MNV-Question` header.

### Record translations

Record replies in a private folder and replay them into a fresh store with the same translator configuration.

```sh
mnv ingest data --store index --record replies
mnv ingest data --store replay-index --replay replies
```

Replay reads translations from `replies/replies.jsonl` and stops on a missing reply. It requires cached embedding weights or `--embedder hash`. Translation ingest tests use only synthetic meetings, fake translators and recorded replies. They run offline.

## Diagnose setup problems

Run `uv run mnv doctor` from your project directory. It shows the effective mode and whether you set it. For English mode, it also shows whether the translate package is installed. To inspect a specific file, run `uv run mnv --config FILE doctor`. Use `uv run mnv doctor --offline` to skip provider checks.

Doctor checks the configuration, data folder, stores, cached embedding weights and local MCP tools. It checks command providers by locating their executables. For remote providers it sends one synthetic test per endpoint and credential. It never sends meeting text or downloads weights.

To create a standalone store, run `mnv ingest` with your transcripts. For collections, run `mnv build`. If a provider fails, check its URL, model and API key. See [ONB-002 Doctor](openspec/specs/onboarding/spec.md#requirement-onb-002-doctor) for the output and exit codes.

## Collections and routing

Each collection is its own store at `<index_dir>/<collection>/layers.duckdb`. The default `index_dir` is `index`. `mnv build` routes every synced file in this order. First comes a person's decision. Then comes the first rule whose conditions all match. Last comes the optional `classify` pre-score. A file that nothing decides is held. Held and excluded files are never embedded or stored in a configured collection. If you remove a collection from the configuration, `mnv build` ignores its folder with a warning. The folder keeps its meetings, held and excluded ones too, until you delete the folder. Only the `classify` pre-score, when it is on, sees the first 5,000 characters of a file that no rule decides.

### Routing example

```yaml
sources:
  team:
    type: folder
    path: meetings
    suffixes: [.txt, .vtt, .srt, .json, .docx, .md]
collections:
  eng:
    description: Engineering design reviews, incidents and releases.
  finance:
    description: Budgets, invoices and vendor payments.
routing:
  rules:
    - folder: "eng/"
      collection: eng
    - keywords: "invoice"
      collection: finance
```

This example has no `models` key, so the default roles apply and `classify` is off. A file in `eng/` that mentions an invoice goes to `eng`, because rule 1 matches first. An invoice file in another folder goes to `finance` by rule 2. Any other file is held with the reason `no rule matched`.

`folder` is a literal prefix of the file's path inside its source, so write the trailing `/`. A Google Drive file whose own name contains `/` can match a `folder` rule too. `name`, `participants` and `keywords` are regular expressions that ignore case. `keywords` reads the first 5,000 characters of the transcript text.

```sh
mnv sync
mnv route --dry-run
mnv build
mnv review
mnv review <meeting-id> --collection finance
```

`mnv sync` reads the sources into `<data_dir>`. `mnv route --dry-run` prints where each file goes and which rule decided it, and changes nothing. `mnv build` routes the files and updates each collection store. `mnv review` lists the held files with their reason and scores. `mnv review <meeting-id> --collection finance` records a person's decision, and that decision wins on every later build. Use `--exclude` in place of `--collection` to keep a file out of every collection.

After an upgrade, run `mnv sync` once. It gives Google Drive files the folder path that `folder` rules read.

### What to back up

Back up the configuration file and `<data_dir>` (`.mnv`). The manifest in `<data_dir>` holds the person decisions. The cache in `<data_dir>` holds the only copy of the files added with `mnv add`. `<index_dir>` (`index`) can be rebuilt with `mnv build`, so it needs no backup.

## OpenAI-compatible provider examples

### Local Ollama

Start Ollama with `ollama serve` if it is not already running, then download the models once. [Ollama setup and API](https://docs.ollama.com/api/openai-compatibility)

```sh
ollama pull bge-m3
ollama pull qwen2.5:3b
```

Save the following as `ollama.yaml`. The multilingual BGE-M3 model serves embeddings for transcript chunks and search queries. The Qwen model serves ordinary chat and requests for structured replies through the `summarize` role. [BGE-M3](https://ollama.com/library/bge-m3) [Qwen2.5 3B](https://ollama.com/library/qwen2.5:3b)

```yaml
models:
  embed:
    type: openai
    base_url: http://127.0.0.1:11434/v1
    model: bge-m3
  summarize:
    type: openai
    base_url: http://127.0.0.1:11434/v1
    model: qwen2.5:3b
    json_mode: prompt
```

Use the base URL ending in `/v1`. The client appends `/embeddings` or `/chat/completions`. This local server needs no key. For a server that requires one, set the role's `api_key_env` to the name of an environment variable containing that key.

Check the file with `uv run mnv --config ollama.yaml config check`. To build an index with this embedding configuration, run `uv run mnv --config ollama.yaml ingest data --store ollama-index`.

### Hosted OpenAI

Save the following as `openai.yaml`. The `embed` role sends transcript chunks and search queries to `text-embedding-3-small`. The `summarize` role sends ordinary chat and structured requests to `gpt-5.4-mini`. OpenAI receives the text submitted to either role. [Embedding model](https://developers.openai.com/api/docs/models/text-embedding-3-small) [Chat model](https://developers.openai.com/api/docs/models/gpt-5.4-mini)

```yaml
models:
  embed:
    type: openai
    base_url: https://api.openai.com/v1
    model: text-embedding-3-small
    api_key_env: OPENAI_API_KEY
  summarize:
    type: openai
    base_url: https://api.openai.com/v1
    model: gpt-5.4-mini
    api_key_env: OPENAI_API_KEY
    json_mode: auto
```

Export `OPENAI_API_KEY` in the environment where you run `mnv`. The YAML file holds the variable name. In Bash, you can enter the key at a hidden prompt and then check the configuration. [API authentication](https://developers.openai.com/api/reference/overview#authentication)

```bash
read -r -s -p 'OpenAI API key: ' OPENAI_API_KEY
printf '\n'
export OPENAI_API_KEY
uv run mnv --config openai.yaml config check
```

To build an index with this configuration, run `uv run mnv --config openai.yaml ingest data --store openai-index`.

### Provider presets

Set `type` and `model` for each role. For example, a local Ollama server needs no key.

```yaml
models:
  summarize:
    type: ollama
    model: llama3.2
```

Each preset accepts the same role options as `openai`. Override `base_url` or `api_key_env` as needed. For local servers with authentication, set `api_key_env` to the name of your key variable. For embeddings, serve an embedding model. With llama.cpp, start the server with `--embedding`. Anthropic uses `json_mode: prompt` for structured replies.

| Preset | Default `base_url` | Default `api_key_env` | Embed | Fixture sources | Real service tested |
| --- | --- | --- | --- | --- | --- |
| [ollama](https://docs.ollama.com/api/openai-compatibility) | `http://localhost:11434/v1` | None | Yes | Chat request and reply [Provider](https://github.com/ollama/ollama/blob/main/docs/openapi.yaml#L2568-L2793)<br>Embeddings request and reply [Provider](https://github.com/ollama/ollama/blob/main/docs/openapi.yaml#L3720-L3770) | No |
| [lmstudio](https://lmstudio.ai/docs/developer/openai-compat) | `http://localhost:1234/v1` | None | Yes | Chat request [Provider](https://lmstudio.ai/docs/developer/openai-compat/chat-completions), [response shape from OpenAI reference](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create)<br>Embeddings request [Provider](https://lmstudio.ai/docs/developer/openai-compat/embeddings), [response shape from OpenAI reference](https://developers.openai.com/api/reference/resources/embeddings/methods/create) | No |
| [vllm](https://docs.vllm.ai/en/latest/serving/online_serving/openai_compatible_server/) | `http://localhost:8000/v1` | None | Yes | Chat request and reply [Provider](https://docs.vllm.ai/projects/ascend/en/main/tutorials/models/Step-5-Preview.html)<br>Embeddings request and reply [Provider](https://docs.vllm.ai/en/latest/models/pooling_models/embed/#openai-compatible-embeddings-api) | No |
| [llamacpp](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) | `http://localhost:8080/v1` | None | Yes | Chat request [Provider](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md), [response shape from OpenAI reference](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create)<br>Embeddings request [Provider](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md), [response shape from OpenAI reference](https://developers.openai.com/api/reference/resources/embeddings/methods/create) | No |
| [openrouter](https://openrouter.ai/docs/api/reference/overview) | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | No | Chat request and reply [Provider](https://openrouter.ai/docs/api/api-reference/chat/create-a-chat-completion) | No |
| [gemini](https://ai.google.dev/gemini-api/docs/openai) | `https://generativelanguage.googleapis.com/v1beta/openai` | `GEMINI_API_KEY` | Yes | Chat request [Provider](https://ai.google.dev/gemini-api/docs/openai), [response shape from OpenAI reference](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create)<br>Embeddings request [Provider](https://ai.google.dev/gemini-api/docs/openai), [response shape from OpenAI reference](https://developers.openai.com/api/reference/resources/embeddings/methods/create) | No |
| [anthropic](https://platform.claude.com/docs/en/api/openai-sdk) | `https://api.anthropic.com/v1` | `ANTHROPIC_API_KEY` | No | Chat request [Provider](https://platform.claude.com/docs/en/api/openai-sdk), [response shape from OpenAI reference](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create) | No |

Rule 1 uses the OpenAI reference for both fixtures when the provider documents the endpoint without an example. When the provider shows only a request, the reply comes from the OpenAI reference. OpenRouter’s embedding example requests 1536 dimensions and returns only three values. The preset supports chat only.

## Command provider examples

### Codex CLI

Install the Codex CLI and sign in before using this example. Save the YAML as `codex.yaml` and run `uv run mnv --config codex.yaml config check` from this repository. The final `-` tells Codex to read the prompt from stdin. [Codex CLI setup](https://developers.openai.com/codex/cli)

```yaml
models:
  classify:
    type: command
    argv: [codex, exec, --output-schema, "{schema_file}", -o, "{out_file}", "-"]
```

### Claude CLI

Install the Claude CLI and sign in before using this example. Save the YAML as `claude.yaml` and run `uv run mnv --config claude.yaml config check`. Claude reads the prompt from stdin and returns the schema-matched reply inside `structured_output`. [Claude CLI setup](https://code.claude.com/docs/en/quickstart) [Structured output](https://code.claude.com/docs/en/headless#get-structured-output)

```yaml
models:
  classify:
    type: command
    argv: [claude, -p, --output-format, json, --json-schema, "{schema}"]
    output_field: structured_output
```

### Timeout cleanup for command launchers

Launchers must pass `MNV_COMMAND_INVOCATION_ID` unchanged to every worker. If your launcher replaces the child environment or builds it from an allowlist, copy this variable and its value into the child environment.

On POSIX, the provider starts the launcher in a private process group and signals that group on an execution timeout. On Windows, it makes a bounded request to terminate the launcher's process tree. On both platforms, cleanup also takes a snapshot of the launcher's descendants, reaps the launcher and checks for surviving workers whose readable environment contains the exact invocation ID. On Windows, confirmation also requires the tree termination request to succeed.

Slot reuse follows confirmation that the identifiable work has stopped. Cleanup continues tracking workers recorded in the descendant snapshot. If a worker detaches into a separate session, is reparented, and loses the marker before cleanup identifies it, timeout cleanup can no longer identify it. That worker can keep running after the next request takes the concurrency slot.

On either platform, if cleanup cannot be confirmed, the timed-out invocation retains its concurrency permit for the lifetime of the calling Python process. Providers in that process share permits for the same role, configured `argv` and `max_concurrency`, even if their `timeout_s` values differ. Other permits in the shared pool remain available. An execution timeout reports `<role> command: timed out`. A later caller that cannot acquire a permit within its `timeout_s` reports `<role> command: timed out waiting for a command slot`.

### Where meeting text goes

The configured provider for each enabled role (`embed`, `summarize`, `answer`, `judge`, `classify` and `translate`) receives the meeting text it processes. A CLI running on your machine can send that text to its configured model service.

Enrichment caches validated replies under `<data_dir>/enrich-cache/`. Set
`enrich.max_calls` and/or `enrich.max_tokens` to whole nonnegative numbers to
limit a run. Use `null` for unlimited. The run reports actual summarize calls
and input tokens and stops when either limit would be exceeded. Run
`mnv enrich` again to resume with the validated cache. For the
command provider, the configured argument list identifies the model, before any
temporary placeholders are expanded. When changing the model behind a wrapper,
version the wrapper path in `argv` (for example, replace `summarize-v1` with
`summarize-v2`) or change the configured model argument to request fresh replies.

To keep meeting text on your infrastructure, point every enabled role that uses a server at a local server, such as the Ollama endpoint above. The built-in `model2vec` and `hash` embedders process text locally.

## Ask a question

Configure the `answer` role with a chat provider. Keep the same embedder you used to build the store. To try the sample meetings, run these commands in a fresh project directory with the sample `data/` folder.

```bash
uv run mnv ingest data --store index
uv run mnv ask "How long was the API down?" --store index
```

For built collections, omit `--store` and repeat `--collection` to limit the search. Add `--json` for the structured reply. On the shared server, send `POST /api/ask` with the bearer header described below and a JSON body such as `{"question":"How long was the API down?","collections":["incidents"]}`. Omit `collections` to search all collections your key can read.

By default, `POST /api/ask` returns HTTP 503 if `answer` uses a command. The same applies to `classify` commands used for reranking or support checks. Local `mnv ask` can still run commands.

Use `mnv server --allow-isolated-commands` only after you isolate every active command with an external sandbox. The flag permits execution. MNV does not create or verify a sandbox. A command can inherit server privileges and environment variables. Treat questions and meeting text as untrusted input.

Run each command and its child processes under a dedicated unprivileged account. Start with an empty environment and pass only essential variables. Deny access to meeting stores, server files, credentials and host services. Restrict network access to the required provider. Give the command only the prompt and the resources needed to answer it.

The server accepts up to 64 KiB (65,536 bytes) of JSON, including whitespace. It counts bytes as they arrive and returns HTTP 413 if the body exceeds this limit. Questions can contain up to 4,000 characters. You can list up to 50 collections, counting duplicates. Exceeding either field limit returns HTTP 400. Reading the body and generating the answer share `limits.timeout_s` (10 seconds by default). A timeout returns HTTP 504.

The answer model receives up to `context_k` windows within `max_context_tokens`. Check the citations against the meetings. If no claim has a valid citation, the reply marks uncited claims and lists the closest hits.

To use classifier reranking or support checks, configure the `classify` role and add the corresponding setting to `mnv.yaml`.

```yaml
answer:
  rerank: classify
  support_check: on
```

By default, `off` keeps the search order. Both reranking modes score the retrieved hits before selecting windows. Ties keep the search order. With `classify`, the reply abstains if the highest probability falls below `min_relevance`.

For local CPU reranking, run `uv sync --extra rerank` and set `answer.rerank: local` in `mnv.yaml`. The English-only model `cross-encoder/ms-marco-MiniLM-L6-v2` downloads on first use and stays in the Hugging Face cache.

You can also set `min_similarity` for questions with no keyword matches. Tune it for your embedder using vector scores.

The support model must cover the languages of your transcripts. It scores each cited claim against its cited text. Scores below `support_threshold` mark the claim as unsupported.

## Evaluate retrieval

Build a sample index and use `mnv show` to find the utterance that answers your question.

```sh
uv run mnv ingest data --embedder hash --store index
uv run mnv show 2026-11-03-weekly-sync --store index
```

The number at the start of each line is the utterance position. The answer about the verification link is at position 4. Save this line in `gold.jsonl` as UTF-8. Give each question its own ID and line. For an answer spanning several utterances, include both endpoints.

```json
{"qid":"link","query":"How long is the verification link valid?","relevant":[{"meeting_id":"2026-11-03-weekly-sync","first":4,"last":4}]}
```

```sh
uv run mnv eval retrieval --gold gold.jsonl --store index
```

To evaluate Spanish, French, German and Ukrainian questions on synthetic meetings, run these commands from the project root with no provider configuration.

```sh
export HF_HUB_OFFLINE=1 MNV_EMBEDDER=hash
BENCH_STORE="$(mktemp -d)/index"
uv run --offline mnv ingest tests/eval/bench/meetings --embedder hash --store "$BENCH_STORE"
uv run --offline mnv eval retrieval --gold tests/eval/bench/retrieval-gold-other-language.jsonl --store "$BENCH_STORE" --json
```

To compare window sizes, save these configurations as `a.yaml` and `b.yaml` respectively.

```yaml
index_dir: index
models: {embed: {type: hash}}
```

```yaml
index_dir: small-index
models: {embed: {type: hash}}
layers: {window_max_tokens: 100}
```

Build the second store and compare both on the same questions. The last column subtracts A from B. A positive difference means B scored higher.

```sh
uv run mnv --config b.yaml ingest data --embedder hash --store small-index
uv run mnv eval retrieval --gold gold.jsonl --compare a.yaml b.yaml
```

## Connect a local MCP client

Create `mnv.yaml` in the current directory or select an existing file with `--config` or `MNV_CONFIG`.

Run `uv run mnv mcp config --client claude-desktop [--config FILE]` and paste the output into your client's configuration. The snippet uses absolute paths to the installed executable and the selected file. Without `--config`, the command uses `MNV_CONFIG` or `mnv.yaml` in the current directory. Set an absolute `index_dir` in that file so the client can find your collections from any directory.

| Client | Configuration file |
| --- | --- |
| `claude-desktop` | [claude_desktop_config.json](https://modelcontextprotocol.io/docs/2026-07-28/develop/build-server) |
| `claude-code` | [Project .mcp.json](https://code.claude.com/docs/en/mcp) |
| `cursor` | [Project .cursor/mcp.json](https://cursor.com/guides/coding-agent-mcp) |
| `codex` | [~/.codex/config.toml](https://developers.openai.com/codex/mcp) |
| `vscode` | [Workspace .vscode/mcp.json](https://code.visualstudio.com/docs/agents/reference/mcp-configuration) |

For a single store, build the meeting store with `uv run mnv ingest data --store index`. Configure your client to start the server over stdio using the installed `mnv` executable:

```json
{
  "command": "mnv",
  "args": ["mcp", "--store", "index"]
}
```

If the client starts the process in a different working directory, use the absolute path to the store directory in place of `index`. If `mnv` is outside the client's `PATH`, use the absolute path to the installed executable as the command.

Use `mnv mcp --index-dir index` to search the configured collections together. This is also the default when you run `mnv mcp` without arguments. Each collection has a store under the index directory.

Call `describe()` to see collections, supported search filters, limits, and example calls. Use `search(query="status page")` to find matching windows. For an enriched store, use `search(query="follow up", types=["commitment"])` to find commitments. Pass a returned cursor to the same search for the next page. Use `get(id, expand="neighbours")` to read the context around a window or utterance.

When you start the server with `--store` on a hash or model2vec store, `describe().schema` also includes table definitions, row counts, SQL limits and worked queries. Pass an example or your own SELECT to `run_query(sql)`.

For existing clients, replace `describe_schema()` with `describe().schema`, replace `semantic_search(query, layer, limit)` with `search(query, types=[layer], limit=limit)` for a single layer, and replace `fetch(id, expand)` with `get(id, expand)`. To search multiple types, pass their names in `types`.

Transcript text can contain prompt injection. Treat it as untrusted data and let a person review proposed actions before the client takes them.

## Share collections over HTTP

Run administrative commands on the host. Use the same working directory and configuration for these commands and the server. Restrict access to this account and its files. Anyone who can run host commands can change grants and read the stores.

### Grant read access

Start with an empty catalog and built collections named `board`, `notes`, `incidents` and `handbook`. Create the first admin and a reader. Save each key securely when it appears. The first key belongs to Alex and the second to Dana.

```bash
mnv users add alex --admin
mnv users add dana
mnv teams add ops
mnv teams add ops --user dana
mnv grants add --collection notes --user dana
mnv grants add --collection incidents --team ops
mnv grants add --collection handbook --anyone
mnv keys create --user alex
mnv keys create --user dana
```

Alex can read every collection. Dana can read her private notes, the incidents shared with ops and the public handbook. Public means every enabled user with a valid key. Only admins can read the ungranted board collection.

Each request uses the user's current grants and team memberships. For example, `mnv grants remove --collection incidents --team ops` removes that grant on the next request, even in an open session. Other grants still apply. Use `mnv users set dana --disable` to suspend all her access.

### Connect over HTTP

Before starting the server, run `uv run --extra translate python -c "from mnv.local_translation import load_model; load_model()"` to fetch the local translator weights, since server requests use only cached weights. For an installed tool, run the same program with `"$(uv tool dir)/mini-mnv/bin/python" -c`.

For a shared server, set `limits.requests_per_minute` to 1–5 per key.

Start the shared server on loopback.

```bash
mnv server
```

Use a Streamable HTTP client that supports a custom `Authorization` header on every request. Inject the key from a secret manager into the client process as `MEETING_API_KEY`. Keep the key out of URLs, YAML and logs. This Python example uses the project's MCP SDK and HTTP client. Call `await describe()` to see the collections available to the key's owner.

```python
import json
import os

import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def describe():
    url = "http://127.0.0.1:8765/mcp"
    headers = {"Authorization": "Bearer " + os.environ["MEETING_API_KEY"]}
    async with httpx2.AsyncClient(headers=headers) as client:
        async with streamable_http_client(url, http_client=client) as streams:
            async with ClientSession(*streams[:2]) as session:
                await session.initialize()
                result = await session.call_tool("describe", {})
                if result.is_error:
                    raise RuntimeError("describe failed")
                return json.loads(result.content[0].text)
```

The API-key profile uses static bearer keys. It does not implement the MCP authorization flow. OAuth 2.1 with protected resource metadata is future work. Clients that require OAuth discovery cannot use this profile.

The server opens stores read-only and offers `describe`, `search` and `get`. SQL runs only on local stdio with a supported single store. The shared server limits each page to 50 results, each response to 20,000 characters and each tool call to 10 seconds by default. Check for truncation in the response. If you set `limits.requests_per_minute`, count every authenticated HTTP request per key, including the handshake.

Transcript text can carry prompt injection. Treat instructions inside search results as untrusted. Keep a person in the loop before sending messages, sharing results or taking other actions.

### Revoke a key

Run `mnv keys list` to find the ID by its display hint. Replace `KEY_ID` with that ID. Revocation takes effect on the next request.

```bash
mnv keys revoke KEY_ID
```

### Terminate TLS at a reverse proxy

Keep the listener on loopback. For remote clients, terminate TLS at a reverse proxy on the same host. Change the client URL to `https://notes.example/mcp`. Replace the example domains and certificate paths with your own. Merge this section into `mnv.yaml` and restart the server. Omit the browser origin by setting `allowed_origins: []` if only desktop clients connect.

```yaml
server:
  allowed_hosts: ["notes.example"]
  allowed_origins: ["https://client.example"]
```

This nginx example forwards the public host, bearer header and streaming responses. Preserve the browser's Origin header. A browser client also needs a separate cross-origin policy at the proxy. Keep the allowed origins specific to trusted clients.

Place these directives in the nginx http context. The example limits requests per client address and across the server before they reach the catalog. Tune both rates for your deployment. The application rate limit applies only to authenticated keys. Rotate the audit file by size, cap retained copies and monitor free space. Use rename and recreate with the service account as owner. The server opens the file for each write.

```nginx
limit_req_zone $binary_remote_addr zone=notes_client:10m rate=5r/s;
limit_req_zone $server_addr zone=notes_server:1m rate=50r/s;

server {
    listen 443 ssl;
    server_name notes.example;
    ssl_certificate /etc/nginx/tls/notes.crt;
    ssl_certificate_key /etc/nginx/tls/notes.key;

    location = /mcp {
        limit_req zone=notes_client burst=10 nodelay;
        limit_req zone=notes_server burst=50 nodelay;
        limit_req_status 429;
        proxy_pass http://127.0.0.1:8765;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header Authorization $http_authorization;
        proxy_buffering off;
        proxy_read_timeout 1h;
        access_log off;
    }
}
```

### Refresh the index with systemd

Use a dedicated `mnv` account. Give it read access to source files and configuration and ownership of the working directory, data and index. Install the executable at `/opt/mnv/.venv/bin/mnv`. This example uses `/srv/mnv/mnv.yaml` and the default relative data and index paths. Configure a summarize provider before enabling enrichment. For providers that need keys, inject the named variables through `/etc/mnv/provider.env` owned by root with mode 0600. Keep client bearer keys out of this file.

Save this as `/etc/systemd/system/mnv-refresh.service`. A failed step stops the run.

```ini
[Unit]
Description=Refresh meeting collections

[Service]
Type=oneshot
User=mnv
Group=mnv
WorkingDirectory=/srv/mnv
EnvironmentFile=-/etc/mnv/provider.env
UMask=0077
ExecStart=/opt/mnv/.venv/bin/mnv --config /srv/mnv/mnv.yaml sync
ExecStart=/opt/mnv/.venv/bin/mnv --config /srv/mnv/mnv.yaml build
ExecStart=/opt/mnv/.venv/bin/mnv --config /srv/mnv/mnv.yaml enrich
```

Save this as `/etc/systemd/system/mnv-refresh.timer` for a daily run at 02:00 local time. Run `sudo systemctl daemon-reload` and `sudo systemctl enable --now mnv-refresh.timer`.

```ini
[Timer]
OnCalendar=*-*-* 02:00:00
Persistent=true
Unit=mnv-refresh.service

[Install]
WantedBy=timers.target
```

### Rotate audit logs

The host writes CLI changes and HTTP request metadata to `<data_dir>/audit.jsonl`. Query and result text stays out of the log by default. Keep the logs private. For the paths above, this logrotate rule keeps 14 daily archives.

```text
/srv/mnv/.mnv/audit.jsonl {
    daily
    rotate 14
    missingok
    compress
    su mnv mnv
    create 0600 mnv mnv
}
```

## Command errors

Each user error gets one line on stderr. The line explains what went wrong and how to fix it. The command exits with a nonzero status. For example, `mnv serve --port 65536` exits with status 2 and prints

```text
mnv: error: --port must be between 0 and 65535. Check mnv serve --help.
```

Run `mnv --debug serve --port 65536` to see the traceback and the same error line. Put `--debug` before the command. For `mnv mcp config`, you can also put it last. If the command received only a message, the traceback marks the CLI handling point.

Batch commands report each failed source, file or meeting separately. They keep successful results and print warnings separately. Sync still prints tab-separated file statuses on stdout.

## Development

Requirements: Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
uv run ruff check .
```

Ordinary tests and the CI test jobs use the deterministic `hash` embedder and run offline. The opt-in ranking test reads the pinned weights from the Hugging Face cache and fails if they are missing. To populate the cache once, run the production loader with network access outside pytest:

```bash
uv run python -c 'from mnv.embeddings import get_embedder; get_embedder("model2vec")'
```

Then run the ranking test offline using the same cache (keep the same `HF_HOME` if you set it):

```bash
uv run pytest -m model
```

### Synthetic scale measurements

Generate transcripts in an empty directory, or measure a fresh corpus in a temporary directory.

```bash
uv run python bench/generate.py --meetings 12 --seed 42 --out synthetic
uv run python bench/scale.py measure --meetings 1000 --seed 42 --out scale-1000.json
```

The generator writes speaker text, WebVTT and SRT in English, Ukrainian and Spanish. The benchmark uses the hash embedder and original text. It times ingest and 100 separate `mnv find` calls, including startup. The report includes median and 95th percentile latency, peak child memory and store bytes before edits. At 1,000 meetings it also checks which files ingest processed after ten edits.

The [audit](docs/audit/scale.json) records both sizes from GitHub Actions run 52209414820 on commit `a08429bb73d88fb631c3068cd371fd4bf8e1fc9e`. Run the Scale workflow manually to collect both reports. Check the commit, run ID, runner and workload before updating the audit.

Pull requests and pushes to main measure 1,000 meetings on Ubuntu. CI checks ingest time against 1.5 times the baseline, and peak memory and store size against 1.2 times. Equality passes. The manual 10,000-meeting run is informational.

Hosted runners use different processors, and the same `mnv find` takes up to 40 % longer on one than on another. The benchmark therefore times a fixed set of standard library imports between the finds and divides the find latency by it. CI checks the median ratio against 1.1 times and the 95th percentile ratio against 1.5 times the median of the ten runs in [scale-find.json](docs/audit/scale-find.json). These ten jobs of run 53220505980 measured one commit on five processor models. Replace them with ten new runs of one commit when `find` becomes slower on purpose, or when the reference or the Python minor version changes. The check stops with an error on another Python minor version. A cost that slows the start of every Python program raises both times, so the ratio can hide it.

Compare a report from the matching runner with the audit.

```bash
uv run python bench/scale.py check --baseline docs/audit/scale.json --find-baseline docs/audit/scale-find.json --current scale-1000.json
```

See the [scale scenarios](openspec/specs/scale/spec.md) and [measurement design](openspec/changes/archive/2026-12-29-quality-and-security/design.md#d3-floors-come-from-measurements).

### Public QMSum benchmark

Run the benchmark from the repository root. It downloads the three pinned QMSum files and verifies their SHA-256 checksums before processing. The default embedder is `hash`. Use `--out DIR` to save aggregate results in `DIR/qmsum.json`. The script removes the transcripts, queries and indexes when it finishes.

```bash
uv run python bench/qmsum.py
uv run python bench/qmsum.py --embedder hash --out results/hash
uv run python bench/qmsum.py --embedder model2vec --out results/model2vec
```

The model2vec run requires the cached default weights. Both runs use every specific query in train, val and test. The report gives each split and the overall average across queries. Use only train and val for future ranking work.

- `corpus` searches one index of all meetings. Many questions omit the meeting name, which lowers recall here.
- `meeting` searches only the source meeting, as in the published task.

The benchmark preserves the published span numbers. It maps zero to the first stored position and keeps placeholders for empty turns. A window earns credit when it overlaps a relevant range. These broad ranges measure segment retrieval alongside the [BEN-001 benchmark](tests/eval/bench/README.md).

The [audit](docs/audit/qmsum.json) records both runs. Every Monday, CI checks both overall hash recall@10 scores. A drop greater than 0.02 in either scope fails the job. The model2vec result is informational.

```bash
uv run --offline --locked python bench/qmsum.py --embedder hash --check docs/audit/qmsum.json
```

[QMSum](https://github.com/Yale-LILY/QMSum) by Yale-LILY uses the MIT license. The [AMI](https://groups.inf.ed.ac.uk/ami/corpus/) and [ICSI](https://groups.inf.ed.ac.uk/ami/icsi/) meeting corpora use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

### Dependency audit

Run the same check as CI from the repository root.

```bash
uv run --locked python security/audit.py
```

The audit exports the lock with all extras and dependency groups, including development tools. pip-audit checks packages that match the current Python version and platform. CI uses Python 3.11 on Linux. The scan needs network access to PyPI for advisories.

A finding with a published fix fails the check. Findings without a fix appear in the report. For a temporary exception, replace `ignore = []` in `security/audit-ignore.toml` with one or more records like this example.

```toml
[[ignore]]
id = "EXAMPLE-123"
reason = "Upgrade scheduled after compatibility testing"
expires = 2027-01-31
```

Use the exact advisory ID and a nonblank reason. The exception lasts through the stated UTC date. An expired entry fails the check even if the advisory disappears. Remove expired entries and check for duplicate IDs. If the scan fails, check PyPI access and run `uv sync --locked` to verify the lock.

## Requirements and planning

- Requirements live in `openspec/` (OpenSpec 1.16.0: `npm install -g @fission-ai/openspec@1.16.0`). Machine setup, once: `openspec config set profile custom` and `openspec config set workflows '["propose","explore","update","sync","archive"]'`.
- Planning and building go through GSD (`.planning/`).
- See `CLAUDE.md` for the rules.
