"""Render the packaging audit from measured records."""

import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parent / "results/packaging"
TOOLS = {
    "current": ("uv sync", "astral-sh/uv", "0.13.8", "MIT OR Apache-2.0"),
    "uv_tool": ("uv tool install", "astral-sh/uv", "0.13.8", "MIT OR Apache-2.0"),
    "pipx": ("pipx install", "pypa/pipx", "1.8.0", "MIT"),
    "pex": ("PEX", "pex-tool/pex", "2.75.0", "Apache-2.0"),
}
METRICS = ("recall@5", "recall@10", "mrr@10", "ndcg@10")


def read(name):
    return json.loads((RESULTS / name).read_text())


def link(name):
    return f"[{name}](../../bench/results/packaging/{name})"


def render():
    lines = [
        "# Packaging audit",
        "",
        "The baseline uses uv sync. Each method installs mini-mnv 0.1.0 (MIT) from local source.",
        "The timer starts before fetching dependencies and stops at the first verified search hit.",
        "Download bytes count compressed wheel files. They exclude HTTP overhead, local source,",
        "the bootstrapped tools and the Linux image. Installed bytes measure the local runtime.",
        "PEX includes its archive and full cache. pipx counts the application environment.",
        "The baseline includes development packages.",
        "For uv sync, the script points the disposable lock file at the downloaded",
        "wheels. It preserves the locked versions and hashes for offline installation.",
        "Each run starts with a fresh home, cache, tool directory and search index.",
        "These are single observations. Some downloads overlapped, so network contention",
        "may affect the times. Linux ran in Docker on the macOS host.",
        "Windows was unmeasured because no Windows runner was available.",
        "",
        "| Method | Source | Version | License |",
        "| --- | --- | --- | --- |",
    ]
    for method, source, version, license_name in TOOLS.values():
        lines.append(f"| {method} | [{source}](https://github.com/{source}) | "
                     f"{version} | {license_name} |")
    lines.extend([
        "",
        "## First result",
        "",
        "| Method | Host | Download bytes | Installed bytes | Seconds | Record |",
        "| --- | --- | ---: | ---: | ---: | --- |",
    ])
    records = []
    for name, (method, *_) in TOOLS.items():
        for platform in ("Darwin", "Linux"):
            file = f"install-{platform}-{name}.json"
            row = read(file)
            records.append(row)
            host = "macOS" if platform == "Darwin" else platform
            lines.append(f"| {method} | {host} {row['architecture']} | "
                         f"{row['transfer_bytes']} | {row['installed_bytes']} | "
                         f"{row['elapsed_seconds']:.3f} | {link(file)} |")
    lines.extend([
        "",
        "## Retrieval on the synthetic set",
        "",
        "The baseline runs in the checkout. The other results use the installed Python",
        "on macOS. All runs use the hash embedder. The runner counts extra Python",
        "packages imported by the adapter. Installer tools belong to the installation",
        "measurement. The linked JSON files include individual query scores.",
        "",
        "| Candidate | Scope | recall@5 | recall@10 | mrr@10 | ndcg@10 |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ])
    costs = []
    for name in TOOLS:
        report = read(f"{name}.json")
        for scope, scores in {"overall": report["metrics"], **report["tags"]}.items():
            values = " | ".join(f"{scores[key]:.6f}" for key in METRICS)
            lines.append(f"| {name} | {scope} | {values} |")
        cost = report["costs"]
        costs.append(f"| {link(name + '.json')} | {cost['build_seconds']:.3f} | "
                     f"{cost['query_p50_ms']:.3f} | {cost['query_p95_ms']:.3f} | "
                     f"{cost['peak_rss_bytes']} | {cost['index_bytes']} | {cost['extra_bytes']} |")
    lines.extend([
        "",
        "| Record | Build s | p50 ms | p95 ms | Peak RSS bytes | Index bytes | Extra bytes |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        *costs,
        "",
        "## Commands",
        "",
        "### Retrieval",
        "",
        f"Run from the repository root. See {link('manifest.json')} for each command.",
        "",
        "~~~sh",
        *read("manifest.json").values(),
        "~~~",
        "",
        "### Installation",
        "",
        "Run each method in a fresh environment. The script creates isolated directories",
        "and records the commands it runs from the copied project. For macOS, use the",
        "uv_tool command above without the benchmark flag. Replace uv_tool with the",
        "desired candidate name. Use this wrapper for Linux.",
        "",
        "~~~sh",
        ('docker run --rm --mount "type=bind,src=$PWD,dst=/audit,readonly" '
         "-w /audit python:3.12-slim sh -ec '"),
        "python -m pip install -q --disable-pip-version-check uv==0.13.8",
        read("manifest.json")["uv_tool"].replace("uv_tool --benchmark", "uv_tool") + "'",
        "~~~",
        "",
        "Replace uv_tool with current, pipx or pex to measure the other methods.",
    ])
    for row in records:
        lines.extend([
            "",
            f"### {row['platform']} / {row['candidate']}",
            "",
            f"{row['date']} · Python {row['python']} · {row['installer_version']}",
            "",
            f"Source revision {row['revision']}",
            "",
            f"Prerequisites — {', '.join(row['prerequisites'])}",
            "",
            "~~~sh",
            *row["commands"],
            "~~~",
        ])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(render(), end="")
