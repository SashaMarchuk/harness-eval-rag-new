"""Evaluate ranked search results against stable utterance positions."""

import hashlib
import json
import math
import re
from contextlib import closing
from dataclasses import asdict, replace
from pathlib import Path
from statistics import mean
from sys import float_info

import duckdb

from mnv.config import Config, ConfigError, load_config, redact_diagnostic
from mnv.diagnostics import Diagnostic
from mnv.eval import EvalError
from mnv.find import DEFAULT_TYPE, UNBUILT_TYPES, Filters, open_find_store, resolve_stores, search
from mnv.openai_embeddings import input_limit, prepare_input
from mnv.role_chat import replay
from mnv.semantic import check_store_embedder, read_stored_embedder
from mnv.store import StoreError, store_file


def _nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def valid_range(item):
    if not isinstance(item, dict) or not _nonempty(item.get("meeting_id")):
        return False
    first, last = item.get("first"), item.get("last")
    grade = item.get("grade", 1)
    return (
        type(first) is int and type(last) is int and 1 <= first <= last
        and type(grade) in (int, float) and 0 <= grade <= float_info.max
    )


def _reject_constant(value):
    raise ValueError(Diagnostic("nonstandard JSON number"))


def valid_query_row(row):
    return (
        _nonempty(row.get("qid")) and _nonempty(row.get("query"))
        and isinstance(row.get("relevant"), list)
        and all(valid_range(item) for item in row["relevant"])
    )


def read_gold(path, validator=valid_query_row):
    rows = []
    with path.open("rb") as stream:
        for number, line in enumerate(stream, 1):
            try:
                row = json.loads(line.decode("utf-8"), parse_constant=_reject_constant)
                # JSON escapes can introduce unpaired surrogates into valid UTF-8.
                json.dumps(row, ensure_ascii=False).encode("utf-8")
            except (ValueError, RecursionError):
                raise EvalError(Diagnostic("invalid gold line {}", number)) from None
            if not isinstance(row, dict) or not validator(row):
                raise EvalError(Diagnostic("invalid gold line {}", number))
            rows.append(row)
    return rows


def _discounted(grades, cutoff, scale):
    return sum((grade / scale) / math.log2(rank + 1) for rank, grade in enumerate(grades[:cutoff], 1))


def score(relevant, hits, cutoffs):
    credited = set()
    gains = []
    counts = []
    reciprocal = 0.0
    for rank, (meeting, first, last) in enumerate(hits, 1):
        gain = 0
        for index, item in enumerate(relevant):
            if index in credited or meeting != item["meeting_id"]:
                continue
            if first <= item["last"] and item["first"] <= last:
                credited.add(index)
                gain = max(gain, item.get("grade", 1))
                if not reciprocal and rank <= 10:
                    reciprocal = 1 / rank
        gains.append(gain)
        counts.append(len(credited))

    ideal = sorted((item.get("grade", 1) for item in relevant), reverse=True)
    # Scaling both sums by the largest grade preserves their ratio and avoids overflow.
    scale = ideal[0] if ideal else 0
    metrics = {"mrr@10": reciprocal if relevant else None}
    for k in cutoffs:
        count = counts[min(k, len(counts)) - 1] if counts else 0
        metrics[f"recall@{k}"] = count / len(relevant) if relevant else None
        metrics[f"ndcg@{k}"] = (
            _discounted(gains, k, scale) / _discounted(ideal, k, scale) if scale else None
        )
    return metrics


def aggregate(rows, cutoffs=(5, 10)):
    metrics, excluded = {}, {}
    names = dict.fromkeys(name for row in rows for name in row)
    for name in names if rows else score([], [], cutoffs):
        values = [row[name] for row in rows if row.get(name) is not None]
        metrics[name] = mean(values) if values else None
        excluded[name] = len(rows) - len(values)
    return metrics, excluded


def _encode(value):
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, re.Pattern):
        return value.pattern
    if isinstance(value, frozenset):
        return sorted(value)
    raise TypeError(type(value).__name__)


def config_hash(config: Config):
    settings = asdict(config)
    del settings["credential_names"], settings["diagnostic_credential_names"]
    for section in ("models", "sources"):
        for entry in settings[section].values():
            options = entry["options"]
            entry["options"] = {key: value for key, value in options.items() if not key.endswith("_env")}
    canonical = json.dumps(settings, sort_keys=True, separators=(",", ":"), default=_encode)
    return hashlib.sha256(canonical.encode()).hexdigest()


def _positions(conn, types):
    positions = {}
    # A segment can contain pieces of a long turn owned by an earlier segment.
    for kind, key in (("window", "window_id"), ("segment", "segment_id")):
        if kind not in types:
            continue
        for item, first, last in conn.execute(f"""
            SELECT w.{key}, min(a.position), max(b.position) FROM windows w
            JOIN utterances a ON a.meeting_id = w.meeting_id AND a.utterance_id = w.first_utterance
            JOIN utterances b ON b.meeting_id = w.meeting_id AND b.utterance_id = w.last_utterance
            GROUP BY w.{key}
        """).fetchall():
            positions[kind, item] = (first, last)
    for kind, key in (("utterance", "utterance_id"), ("meeting", "meeting_id")):
        if kind in types:
            for item, first, last in conn.execute(
                f"SELECT {key}, min(position), max(position) FROM utterances GROUP BY {key}"
            ).fetchall():
                positions[kind, item] = (first, last)
    if set(types).intersection(UNBUILT_TYPES) and conn.execute(
        "SELECT 1 FROM information_schema.tables WHERE table_schema='main' AND table_name='items'"
    ).fetchone():
        for kind, item, first, last in conn.execute(
            "SELECT type, item_id, first_utterance, last_utterance FROM items"
        ).fetchall():
            positions[kind, item] = (first, last)
    return positions


def _prepare(config, args, filters):
    store = args.store
    if not config.collections and not args.collection and store is None:
        store = config.index_dir
    stores = resolve_stores(config, store=store, collections=args.collection)
    positions = {}
    probes = 0
    for ref in stores:
        if args.dry_run and not args.compare and not store_file(ref.store_dir).is_file():
            probes += config.models["embed"].provider == "openai"
            continue
        with closing(open_find_store(ref)) as conn:
            check_store_embedder(conn, role=config.models["embed"])
            probes += read_stored_embedder(conn)[1] == "openai"
            if not args.dry_run and args.stage in ("retrieval", "answer"):
                positions[ref.collection] = _positions(conn, filters.types)
    return stores, positions, probes


def submitted_queries(role, queries):
    prefix = role.options.get("query_prefix", "")
    limit = input_limit(role)
    return sum(bool(prepare_input(prefix + query, limit)) for query in queries)


def _evaluate(config, prepared, gold, filters, args, secrets, stage):
    stores, positions, probes = prepared
    if args.store is not None:
        config = replace(config, index_dir=stores[0].store_dir, collections={})
    elif args.collection:
        config = replace(config, collections={ref.collection: config.collections[ref.collection] for ref in stores})
    report = {"stage": args.stage, "config_hash": config_hash(config), "n": len(gold)}
    if args.stage in ("retrieval", "answer"):
        report["translate_provider"] = redact_diagnostic(config.models["translate"].provider or "unset", secrets)
    if args.dry_run:
        counts = stage.calls(gold, config, stores) if stage is not None else {}
        if args.stage not in ("retrieval", "answer"):
            return {**report, "calls": counts}
        if args.stage == "answer":
            counts["judge_correctness"] = sum("reference_answer" in row for row in gold)
        calls = len(gold) * len(stores)
        if probes:
            calls += probes * submitted_queries(config.models["embed"], (row["query"] for row in gold))
        return {**report, "calls": {**counts, "embed": calls}}
    rows = []
    label = "qid" if args.stage in ("retrieval", "answer") else "meeting_id"
    for row in gold:
        if stage is None:
            ranked, _ = search(
                stores, row["query"], filters, max(10, *args.k), role=config.models["embed"], config=config
            )
            hits = [
                (hit.meeting_id, *positions[hit.collection][hit.item_type, hit.item_id])
                for hit in ranked
            ]
            metrics = score(row["relevant"], hits, args.k)
        else:
            metrics = stage.score_row(row, config, stores, positions)
        rows.append({label: redact_diagnostic(row[label], secrets), "metrics": metrics})
    metrics, excluded = aggregate([row["metrics"] for row in rows], args.k)
    if stage is not None and not rows:
        metrics, excluded = {}, {}
    return {**report, "metrics": metrics, "excluded": excluded, "rows": rows}


def _display(value):
    return "undefined" if value is None else f"{value:.2f}"


def _text(report):
    lines = [f"{report['stage']}: {report['n']} rows", f"config_hash: {report['config_hash']}"]
    if "translate_provider" in report:
        lines.append(f"translate_provider: {report['translate_provider']}")
    if "calls" in report:
        for role, count in report["calls"].items():
            suffix = " calls" if isinstance(count, int) else ""
            lines.append(f"{role}: {count}{suffix}")
    else:
        for name, value in report["metrics"].items():
            lines.append(f"{name}: {_display(value)} (excluded: {report['excluded'][name]})")
    return "\n".join(lines)


def _compare_configs(paths, secrets):
    configs = []
    errors = []
    # Either configuration can protect values in the other path or the gold path.
    for side, path in zip(("A", "B"), paths, strict=True):
        try:
            config = load_config(path, require_index_dir=True, diagnostic_secrets=secrets)
        except ConfigError as exc:
            errors.append((side, path, exc))
            continue
        configs.append(config)
    if errors:
        side, path, error = errors[0]
        label = redact_diagnostic(str(path), secrets)
        raise EvalError(Diagnostic("{} ({}): {}", Diagnostic(side), label, error)) from error
    return configs


def _compare(args, configs, gold, filters, secrets, stage):
    prepared = []
    for path, config in zip(args.compare, configs, strict=True):
        try:
            prepared.append(_prepare(config, args, filters))
        except (ConfigError, StoreError, duckdb.Error, OSError) as exc:
            raise EvalError(Diagnostic("{}: {}", path, exc)) from exc
    a, b = (
        _evaluate(config, stores, gold, filters, args, secrets, stage)
        for config, stores in zip(configs, prepared, strict=True)
    )
    result = {"a": a, "b": b}
    labels = [redact_diagnostic(str(path), secrets) for path in args.compare]
    if args.dry_run:
        return json.dumps(result) if args.json else "\n".join(
            f"{path}\n{_text(report)}" for path, report in zip(labels, (a, b), strict=True)
        )
    difference = {}
    for name in dict.fromkeys([*a["metrics"], *b["metrics"]]):
        left = a["metrics"].get(name)
        right = b["metrics"].get(name)
        difference[name] = right - left if left is not None and right is not None else None
    if args.json:
        return json.dumps({**result, "difference": difference})
    lines = [f"{args.stage}: {len(gold)} rows", f"metric | {labels[0]} | {labels[1]} | B minus A"]
    if "translate_provider" in a:
        lines.append(f"translate_provider | {a['translate_provider']} | {b['translate_provider']} |")
    for name, delta in difference.items():
        values = [_display(report["metrics"].get(name)) for report in (a, b)]
        excluded = [str(report["excluded"].get(name, len(gold))) for report in (a, b)]
        lines.append(f"{name} | {' | '.join(values)} | {_display(delta)} (excluded: {' / '.join(excluded)})")
    return "\n".join(lines)


def run(args, config, secrets):
    if not args.gold:
        raise EvalError(Diagnostic("{} needs --gold FILE", args.stage))
    if args.limit is not None and args.limit < 1:
        raise EvalError(Diagnostic("--limit must be positive"))
    if args.store and args.collection:
        raise EvalError(Diagnostic("choose --store or --collection"))
    if args.compare:
        if args.store or args.config:
            raise EvalError(Diagnostic("--compare uses each configuration's own index_dir"))
        configs = _compare_configs(args.compare, secrets)
    stage = None
    if args.stage == "answer":
        from mnv import answer_eval as stage
    elif args.stage == "extraction":
        from mnv import extraction_eval as stage
    elif args.stage == "summary":
        from mnv import summary_eval as stage
    gold = read_gold(args.gold, stage.valid_row if stage else valid_query_row)[:args.limit]
    types = args.type if args.stage == "retrieval" else None
    filters = Filters(types=tuple(types or [DEFAULT_TYPE]))
    with replay(args.replay, args.record):
        if args.compare:
            return _compare(args, configs, gold, filters, secrets, stage)
        assert config is not None
        prepared = _prepare(config, args, filters)
        report = _evaluate(config, prepared, gold, filters, args, secrets, stage)
    return json.dumps(report) if args.json else _text(report)
