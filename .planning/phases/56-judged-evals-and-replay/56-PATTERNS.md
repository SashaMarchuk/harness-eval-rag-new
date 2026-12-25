# Phase 56 — Judged evaluations and replay

Mapped 2026-12-26. The table groups related files by their closest tracked analog.

## File Classification

| File or module | Role | Flow | Analog | Match |
| --- | --- | --- | --- | --- |
| `src/mnv/cli.py` | Controller | Request-response | `src/mnv/cli.py:748-758` | Exact |
| `src/mnv/retrieval_eval.py` | Service | Batch | `src/mnv/retrieval_eval.py:173-281` | Exact |
| Answer scoring | Service | Batch | `src/mnv/answer.py:73-111` | Flow |
| Summary and extraction scoring | Service | Batch | `src/mnv/enrich_store.py:38-45,150-190` | Flow |
| `src/mnv/role_chat.py` and replay adapter | Provider | Request-response | `src/mnv/provider_json.py:157-175` | Role |
| `tests/eval/{answer,summary,extraction}-gold.jsonl` | Test data | File I/O | `tests/eval/retrieval-gold.jsonl` | Exact |
| Replay records | Test data | File I/O | `src/mnv/retrieval_eval.py:42-57` | Flow |
| Stage, replay and CI tests | Test | Batch | `tests/test_retrieval_gate.py:17-54` | Role |
| `README.md` | Configuration reference | Static | `README.md:76-83` and `src/mnv/config.py:316-324` | Exact |

## Pattern Assignments

### Command and reports

Use the existing stage dispatch in `src/mnv/cli.py:748-758`. The runner in `src/mnv/retrieval_eval.py:173-211` builds a report before choosing a renderer. Its aggregation loop at lines 98–100 separates absent values from numeric zero.

```python
values = [row[name] for row in rows if row[name] is not None]
metrics[name] = mean(values) if values else None
excluded[name] = len(rows) - len(values)
```

Check the metric names across the batch before adopting the first-row iteration at line 97.

### Answer evidence

The pipeline keeps the original objects in `context`. In `src/mnv/answer.py:77-82`, the prompt uses the same keys as citation resolution.

```python
passages = {key: hit.text for key, hit in context.items()}
```

```python
ids = dict.fromkeys(claim["citations"])
cited = bool(ids) and all(key in context for key in ids)
```

Use this mapping before `_citation` projects the result. The `closest_hits` branch at line 110 serves a different purpose.

### Stored enrichment

Follow the parameter binding in `src/mnv/enrich_store.py:42-45`.

```python
rows = conn.execute(
    "SELECT position, speaker, text, segment_id, window_ids, start_seconds FROM utterances "
    "WHERE meeting_id = ? ORDER BY position", [meeting_id],
).fetchall()
```

The write path at lines 155–175 locates `meeting_notes`. The item schema at lines 184–190 names the range columns `first_utterance` and `last_utterance`.

### Structured chat

The provider selection at `src/mnv/role_chat.py:25-44` checks the role before constructing a client. The validation loop at `src/mnv/provider_json.py:158-160` exposes the actual request for each attempt.

```python
request_messages = messages
for attempt in range(2):
    content = request(request_messages, schema)
```

The correction at lines 170–173 changes the messages. Use the current request when looking up a reply.

### Offline tests

Reuse the temporary store setup at `tests/test_retrieval_gate.py:17-19` and the CLI capture pattern at lines 51–52.

```python
assert main(["eval", "retrieval", "--gold", str(GOLD), "--store", str(index), "--json"]) == 0
report = json.loads(capsys.readouterr().out)
```

## Shared Patterns

The JSON lines reader in `src/mnv/retrieval_eval.py:44-49` catches decoding errors at the line boundary. Use its numbered diagnostic without including the input.

```python
except (ValueError, RecursionError):
    raise EvalError(f"invalid gold line {number}") from None
```

The configuration digest at lines 114–122 filters credential fields before serialization. Reuse its stable encoding pattern for a separate lookup tuple.

## No Analog Found

The existing runner has no chat replay store. Use the request boundary and file patterns above with the phase research.
