# Packaging audit

The baseline uses uv sync. Each method installs mini-mnv 0.1.0 (MIT) from local source.
The timer starts before fetching dependencies and stops at the first verified search hit.
Download bytes count compressed wheel files. They exclude HTTP overhead, local source,
the bootstrapped tools and the Linux image. Installed bytes measure the local runtime.
PEX includes its archive and full cache. pipx counts the application environment.
The baseline includes development packages.
For uv sync, the script points the disposable lock file at the downloaded
wheels. It preserves the locked versions and hashes for offline installation.
Each run starts with a fresh home, cache, tool directory and search index.
These are single observations. Some downloads overlapped, so network contention
may affect the times. Linux ran in Docker on the macOS host.
Windows was unmeasured because no Windows runner was available.

| Method | Source | Version | License |
| --- | --- | --- | --- |
| uv sync | [astral-sh/uv](https://github.com/astral-sh/uv) | 0.13.8 | MIT OR Apache-2.0 |
| uv tool install | [astral-sh/uv](https://github.com/astral-sh/uv) | 0.13.8 | MIT OR Apache-2.0 |
| pipx install | [pypa/pipx](https://github.com/pypa/pipx) | 1.8.0 | MIT |
| PEX | [pex-tool/pex](https://github.com/pex-tool/pex) | 2.75.0 | Apache-2.0 |

## First result

| Method | Host | Download bytes | Installed bytes | Seconds | Record |
| --- | --- | ---: | ---: | ---: | --- |
| uv sync | macOS arm64 | 128801831 | 266211428 | 80.955 | [install-Darwin-current.json](../../bench/results/packaging/install-Darwin-current.json) |
| uv sync | Linux aarch64 | 143721882 | 318209030 | 108.549 | [install-Linux-current.json](../../bench/results/packaging/install-Linux-current.json) |
| uv tool install | macOS arm64 | 117546272 | 238305188 | 176.313 | [install-Darwin-uv_tool.json](../../bench/results/packaging/install-Darwin-uv_tool.json) |
| uv tool install | Linux aarch64 | 131775941 | 290120257 | 172.247 | [install-Linux-uv_tool.json](../../bench/results/packaging/install-Linux-uv_tool.json) |
| pipx install | macOS arm64 | 119324894 | 268515733 | 240.570 | [install-Darwin-pipx.json](../../bench/results/packaging/install-Darwin-pipx.json) |
| pipx install | Linux aarch64 | 133554563 | 320175108 | 231.520 | [install-Linux-pipx.json](../../bench/results/packaging/install-Linux-pipx.json) |
| PEX | macOS arm64 | 117546272 | 399469397 | 122.929 | [install-Darwin-pex.json](../../bench/results/packaging/install-Darwin-pex.json) |
| PEX | Linux aarch64 | 131775941 | 465808333 | 144.663 | [install-Linux-pex.json](../../bench/results/packaging/install-Linux-pex.json) |

## Retrieval on the synthetic set

The baseline runs in the checkout. The other results use the installed Python
on macOS. All runs use the hash embedder. The runner counts extra Python
packages imported by the adapter. Installer tools belong to the installation
measurement. The linked JSON files include individual query scores.

| Candidate | Scope | recall@5 | recall@10 | mrr@10 | ndcg@10 |
| --- | --- | ---: | ---: | ---: | ---: |
| current | overall | 0.466667 | 0.525000 | 0.391584 | 0.375361 |
| current | cross-language | 0.000000 | 0.055556 | 0.007459 | 0.018013 |
| current | multi | 0.775000 | 0.775000 | 0.733333 | 0.456210 |
| current | paraphrase | 0.174603 | 0.261905 | 0.080641 | 0.123161 |
| current | speaker | 0.920000 | 0.960000 | 0.770000 | 0.817661 |
| current | time | 0.157895 | 0.210526 | 0.065789 | 0.100938 |
| uv_tool | overall | 0.466667 | 0.525000 | 0.391584 | 0.375361 |
| uv_tool | cross-language | 0.000000 | 0.055556 | 0.007459 | 0.018013 |
| uv_tool | multi | 0.775000 | 0.775000 | 0.733333 | 0.456210 |
| uv_tool | paraphrase | 0.174603 | 0.261905 | 0.080641 | 0.123161 |
| uv_tool | speaker | 0.920000 | 0.960000 | 0.770000 | 0.817661 |
| uv_tool | time | 0.157895 | 0.210526 | 0.065789 | 0.100938 |
| pipx | overall | 0.466667 | 0.525000 | 0.391584 | 0.375361 |
| pipx | cross-language | 0.000000 | 0.055556 | 0.007459 | 0.018013 |
| pipx | multi | 0.775000 | 0.775000 | 0.733333 | 0.456210 |
| pipx | paraphrase | 0.174603 | 0.261905 | 0.080641 | 0.123161 |
| pipx | speaker | 0.920000 | 0.960000 | 0.770000 | 0.817661 |
| pipx | time | 0.157895 | 0.210526 | 0.065789 | 0.100938 |
| pex | overall | 0.466667 | 0.525000 | 0.391584 | 0.375361 |
| pex | cross-language | 0.000000 | 0.055556 | 0.007459 | 0.018013 |
| pex | multi | 0.775000 | 0.775000 | 0.733333 | 0.456210 |
| pex | paraphrase | 0.174603 | 0.261905 | 0.080641 | 0.123161 |
| pex | speaker | 0.920000 | 0.960000 | 0.770000 | 0.817661 |
| pex | time | 0.157895 | 0.210526 | 0.065789 | 0.100938 |

| Record | Build s | p50 ms | p95 ms | Peak RSS bytes | Index bytes | Extra bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [current.json](../../bench/results/packaging/current.json) | 0.958 | 17.447 | 27.890 | 137117696 | 3420160 | 0 |
| [uv_tool.json](../../bench/results/packaging/uv_tool.json) | 0.861 | 19.769 | 35.931 | 141869056 | 3420160 | 0 |
| [pipx.json](../../bench/results/packaging/pipx.json) | 3.213 | 27.430 | 149.143 | 130744320 | 3420160 | 0 |
| [pex.json](../../bench/results/packaging/pex.json) | 1.033 | 22.889 | 40.571 | 141705216 | 3420160 | 0 |

## Commands

### Retrieval

Run from the repository root. See [manifest.json](../../bench/results/packaging/manifest.json) for each command.

~~~sh
MNV_EMBEDDER=hash uv run python bench/run.py --area packaging --candidate current --set tests/eval/bench --json
uv run --no-project --python 3.12 --with uv==0.13.8 --with pip==25.3 --with pipx==1.8.0 --with pex==2.75.0 python bench/packaging.py uv_tool --benchmark
uv run --no-project --python 3.12 --with uv==0.13.8 --with pip==25.3 --with pipx==1.8.0 --with pex==2.75.0 python bench/packaging.py pipx --benchmark
uv run --no-project --python 3.12 --with uv==0.13.8 --with pip==25.3 --with pipx==1.8.0 --with pex==2.75.0 python bench/packaging.py pex --benchmark
~~~

### Installation

Run each method in a fresh environment. The script creates isolated directories
and records the commands it runs from the copied project. For macOS, use the
uv_tool command above without the benchmark flag. Replace uv_tool with the
desired candidate name. Use this wrapper for Linux.

~~~sh
docker run --rm --mount "type=bind,src=$PWD,dst=/audit,readonly" -w /audit python:3.12-slim sh -ec '
python -m pip install -q --disable-pip-version-check uv==0.13.8
uv run --no-project --python 3.12 --with uv==0.13.8 --with pip==25.3 --with pipx==1.8.0 --with pex==2.75.0 python bench/packaging.py uv_tool'
~~~

Replace uv_tool with current, pipx or pex to measure the other methods.

### Darwin / current

2026-12-26 · Python 3.12.16 · 0.13.8

Source revision a2b47caabedcc894f508d56b4cdc27d689a06955

Prerequisites — uv==0.13.8, pip==25.3, pipx==1.8.0, pex==2.75.0

~~~sh
uv export --frozen --no-emit-project --no-hashes --no-header --no-annotate --output-file requirements.txt
python -m pip download --no-cache-dir --only-binary=:all: --no-deps --dest ../wheels -r requirements.txt hatchling==1.28.0 pathspec trove-classifiers pluggy editables==0.5
uv sync --frozen --offline --no-index --find-links ../wheels
.venv/bin/mnv index input
.venv/bin/mnv search quartz --limit 1
~~~

### Linux / current

2026-12-26 · Python 3.12.16 · 0.13.8

Source revision a2b47caabedcc894f508d56b4cdc27d689a06955

Prerequisites — uv==0.13.8, pip==25.3, pipx==1.8.0, pex==2.75.0

~~~sh
uv export --frozen --no-emit-project --no-hashes --no-header --no-annotate --output-file requirements.txt
python -m pip download --no-cache-dir --only-binary=:all: --no-deps --dest ../wheels -r requirements.txt hatchling==1.28.0 pathspec trove-classifiers pluggy editables==0.5
uv sync --frozen --offline --no-index --find-links ../wheels
.venv/bin/mnv index input
.venv/bin/mnv search quartz --limit 1
~~~

### Darwin / uv_tool

2026-12-26 · Python 3.12.16 · 0.13.8

Source revision a2b47caabedcc894f508d56b4cdc27d689a06955

Prerequisites — uv==0.13.8, pip==25.3, pipx==1.8.0, pex==2.75.0

~~~sh
uv export --frozen --no-emit-project --no-hashes --no-header --no-annotate --output-file requirements.txt --no-dev
python -m pip download --no-cache-dir --only-binary=:all: --no-deps --dest ../wheels -r requirements.txt hatchling==1.28.0 pathspec trove-classifiers pluggy
uv tool install --offline --no-index --find-links ../wheels .
../bin/mnv index input
../bin/mnv search quartz --limit 1
~~~

### Linux / uv_tool

2026-12-26 · Python 3.12.16 · 0.13.8

Source revision a2b47caabedcc894f508d56b4cdc27d689a06955

Prerequisites — uv==0.13.8, pip==25.3, pipx==1.8.0, pex==2.75.0

~~~sh
uv export --frozen --no-emit-project --no-hashes --no-header --no-annotate --output-file requirements.txt --no-dev
python -m pip download --no-cache-dir --only-binary=:all: --no-deps --dest ../wheels -r requirements.txt hatchling==1.28.0 pathspec trove-classifiers pluggy
uv tool install --offline --no-index --find-links ../wheels .
../bin/mnv index input
../bin/mnv search quartz --limit 1
~~~

### Darwin / pipx

2026-12-26 · Python 3.12.16 · 1.8.0

Source revision a2b47caabedcc894f508d56b4cdc27d689a06955

Prerequisites — uv==0.13.8, pip==25.3, pipx==1.8.0, pex==2.75.0

~~~sh
uv export --frozen --no-emit-project --no-hashes --no-header --no-annotate --output-file requirements.txt --no-dev
python -m pip download --no-cache-dir --only-binary=:all: --no-deps --dest ../wheels -r requirements.txt hatchling==1.28.0 pathspec trove-classifiers pluggy pip==25.3
pipx install --python python .
../bin/mnv index input
../bin/mnv search quartz --limit 1
~~~

### Linux / pipx

2026-12-26 · Python 3.12.16 · 1.8.0

Source revision a2b47caabedcc894f508d56b4cdc27d689a06955

Prerequisites — uv==0.13.8, pip==25.3, pipx==1.8.0, pex==2.75.0

~~~sh
uv export --frozen --no-emit-project --no-hashes --no-header --no-annotate --output-file requirements.txt --no-dev
python -m pip download --no-cache-dir --only-binary=:all: --no-deps --dest ../wheels -r requirements.txt hatchling==1.28.0 pathspec trove-classifiers pluggy pip==25.3
pipx install --python python .
../bin/mnv index input
../bin/mnv search quartz --limit 1
~~~

### Darwin / pex

2026-12-26 · Python 3.12.16 · 2.75.0

Source revision a2b47caabedcc894f508d56b4cdc27d689a06955

Prerequisites — uv==0.13.8, pip==25.3, pipx==1.8.0, pex==2.75.0

~~~sh
uv export --frozen --no-emit-project --no-hashes --no-header --no-annotate --output-file requirements.txt --no-dev
python -m pip download --no-cache-dir --only-binary=:all: --no-deps --dest ../wheels -r requirements.txt hatchling==1.28.0 pathspec trove-classifiers pluggy
uv build --wheel --offline --no-index --find-links ../wheels
pex mini-mnv --no-index --find-links ../wheels --find-links dist --no-build --venv -c mnv -o mnv.pex
./mnv.pex index input
./mnv.pex search quartz --limit 1
~~~

### Linux / pex

2026-12-26 · Python 3.12.16 · 2.75.0

Source revision a2b47caabedcc894f508d56b4cdc27d689a06955

Prerequisites — uv==0.13.8, pip==25.3, pipx==1.8.0, pex==2.75.0

~~~sh
uv export --frozen --no-emit-project --no-hashes --no-header --no-annotate --output-file requirements.txt --no-dev
python -m pip download --no-cache-dir --only-binary=:all: --no-deps --dest ../wheels -r requirements.txt hatchling==1.28.0 pathspec trove-classifiers pluggy
uv build --wheel --offline --no-index --find-links ../wheels
pex mini-mnv --no-index --find-links ../wheels --find-links dist --no-build --venv -c mnv -o mnv.pex
./mnv.pex index input
./mnv.pex search quartz --limit 1
~~~
