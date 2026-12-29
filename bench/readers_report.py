"""Render the reader audit from the committed comparison and retrieval runs."""

import json

from readers import RESULTS, fixtures
from run import METRICS


def read(name):
    return json.loads((RESULTS / name).read_text())


def link(name):
    return f"[{name}](../../bench/results/readers/{name})"


def render():
    manifest = read("manifest.json")
    comparison = read("comparison.json")
    timing = read("timings.json")
    lines = [
        "# Readers audit",
        "",
        "The current reader matched four of five synthetic exports. It rounded the first",
        "Teams start down from 0.250 seconds to zero. The other readers matched all",
        "their supported files. Each file contains two cues with millisecond timestamps.",
        "Start times are whole seconds, rounded down, by rule SRC-011.",
        "",
        "We used the published export formats. The synthetic cues use voice tags for Teams",
        "and name prefixes for Zoom, Webex and Otter. Fireflies omits speaker labels.",
        "The expected rows list speaker, start and end in seconds, then text.",
        "",
        (f"See the [expected rows](../../tests/fixtures/exports/expected.json), "
         f"{link('comparison.json')} and {link('timings.json')}."),
        "",
        "| Export | Format source | Bytes | current ns | webvtt ns | pysrt ns | srt ns |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, data in sorted(fixtures().items()):
        times = " | ".join(
            str(timing["elapsed_ns"][key].get(name, "—")) for key in manifest["candidates"]
        )
        lines.append(f"| [{name}](../../tests/fixtures/exports/{name}) | "
                     f"[{data['tool']}]({data['source']}) | {timing['bytes'][name]} | {times} |")
    lines.extend([
        "",
        "Each reader processes each supported file once. Timing covers parsing and field",
        "comparison. The current reader loads before timing starts. Each alternative",
        "imports its parser library during the first timed call.",
        "The webvtt adapter skips SRT. The pysrt and srt adapters skip WebVTT.",
        "A dash marks an unsupported format. Retrieval used the current reader for",
        "those formats and for plain text, Word and JSON when unsupported.",
        "",
        "| Reader | Source | Version | License | WebVTT | SRT | Total | Fallback files |",
        "| --- | --- | --- | --- | --- | --- | --- | ---: |",
    ])
    for name, info in manifest["candidates"].items():
        formats = comparison[name]["formats"]
        counts = []
        for kind in ("vtt", "srt"):
            row = formats.get(kind)
            counts.append(f"{row['passed']}/{row['attempted']}" if row else "—")
        files = comparison[name]["files"]
        passed = sum(row["passed"] for row in files.values())
        lines.append(f"| {name} | [Source]({info['source']}) | {info['version']} | "
                     f"{info['license']} | {' | '.join(counts)} | "
                     f"{passed}/{len(files)} ({passed / len(files):.0%}) | {info['fallbacks']} |")
    lines.extend([
        "",
        "## Retrieval on the synthetic set",
        "",
        "All four runs used the hash embedder and all 240 questions. No weights were",
        "downloaded. The runner counts extra bytes for the named parser distribution.",
        "",
        "| Reader | Scope | recall@5 | recall@10 | mrr@10 | ndcg@10 |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ])
    costs = []
    for name, info in manifest["candidates"].items():
        report = read(info["result"])
        for scope, scores in {"overall": report["metrics"], **report["tags"]}.items():
            values = " | ".join(f"{scores[key]:.6f}" for key in METRICS)
            lines.append(f"| {name} | {scope} | {values} |")
        cost = report["costs"]
        costs.append(f"| {link(info['result'])} | {cost['build_seconds']:.3f} | "
                     f"{cost['query_p50_ms']:.3f} | {cost['query_p95_ms']:.3f} | "
                     f"{cost['peak_rss_bytes']} | {cost['index_bytes']} | {cost['extra_bytes']} |")
    lines.extend([
        "",
        "| Record | Build s | p50 ms | p95 ms | Peak RSS bytes | Index bytes | Extra bytes |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        *costs,
        "",
        f"## Commands from the repository root ({link('manifest.json')})",
        "",
        "```sh",
        manifest["measurement"],
        manifest["replay"],
        *(info["command"] for info in manifest["candidates"].values()),
        "```",
    ])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(render(), end="")
