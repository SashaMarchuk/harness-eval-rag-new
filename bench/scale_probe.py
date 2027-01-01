"""Temporary: collect raw find and reference timings on the hosted runners."""

import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import scale
from generate import generate

IMPORTS = (
    "import asyncio, email.message, http.client, http.server, urllib.request, json, "
    "logging.config, dataclasses, inspect, typing, sqlite3, ssl, decimal, fractions, "
    "xml.etree.ElementTree, zipfile, tarfile, unittest.mock, multiprocessing.pool, "
    "concurrent.futures, argparse, ctypes, datetime, statistics, uuid, pydoc, doctest"
)
LZMA = (
    "import lzma, random; r = random.Random(1); "
    "w = [bytes(r.randrange(97, 123) for _ in range(6)) for _ in range(5000)]; "
    "d = lzma.compress(b' '.join(r.choice(w) for _ in range(60000)), preset=0); "
    "[lzma.decompress(d) for _ in range(10)]"
)
LOOP = (
    "import re; t = ' '.join(f'word{i % 977} text{i % 31}' for i in range(60000)); c = {}\n"
    "for w in re.findall(r'\\w+', t): c[w] = c.get(w, 0) + 1\n"
    "s = sorted((n * len(w), w) for w, n in c.items()); x = [f'{a}:{b}'.casefold() for a, b in s * 60]"
)
REFERENCES = {
    "start": [sys.executable, "-c", "pass"],
    "imports": [sys.executable, "-c", IMPORTS],
    "classes": [sys.executable, "-c", (
        "import dataclasses\n"
        "for i in range(250): dataclasses.make_dataclass(f'C{i}', [(f'f{n}', int) for n in range(8)])"
    )],
    "lzma": [sys.executable, "-c", LZMA],
    "loop": [sys.executable, "-c", LOOP],
    "numpy": [sys.executable, "-c", "import numpy"],
}


def timed(command, cwd, env):
    start = time.perf_counter()
    process = subprocess.Popen(command, cwd=cwd, env=env, stdout=subprocess.DEVNULL)
    _, status, usage = os.wait4(process.pid, 0)
    wall = time.perf_counter() - start
    process.returncode = status
    if status:
        raise RuntimeError(command)
    return round(wall, 5), round(usage.ru_utime + usage.ru_stime, 5)


def main():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        scale.configure(root)
        start = time.perf_counter()
        scale.ingest(root, generate(root / "data", 1000, 42))
        ingest = time.perf_counter() - start
        env = {"PATH": os.environ["PATH"], "HOME": str(root), "HF_HUB_OFFLINE": "1",
               "TRANSFORMERS_OFFLINE": "1", "PYTHONUTF8": "1"}
        rows = {name: [] for name in ("find", *REFERENCES)}
        mnv = str(Path(sys.executable).with_name("mnv"))
        for number in range(1, 101):
            find = [mnv, "find", f"Project{number:05d}", "--store", "index"]
            rows["find"].append(timed(find, root, env))
            for name, command in REFERENCES.items():
                rows[name].append(timed(command, root, env))
    meta = scale.metadata()
    print("PROBE", json.dumps({"cpu": meta["cpu"], "ingest": ingest, "rows": rows}))
    for name, values in rows.items():
        print(name, *(round(statistics.median(column), 4) for column in zip(*values, strict=True)))


if __name__ == "__main__":
    main()
