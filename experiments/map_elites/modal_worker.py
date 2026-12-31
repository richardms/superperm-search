"""Modal definitions only. Importing this file does not submit any tasks."""

import sys, subprocess, hashlib, json, zlib, tempfile, time
from pathlib import Path

import modal

APP = modal.App("superperm-map-escape-dec29", include_source=False)
IMAGE = modal.Image.debian_slim(python_version="3.14").apt_install("g++")
ROOT = Path(__file__).resolve().parent

FILES = (
    "escape.cpp",
    "treefinish.cpp",
    "graph.txt",
    "perm.dat",
    "donor.in",
    "seeds.txt",
    "verify.py",
    "islands.py",
)
LIMITS = {"pilot": (1, 165), "search": (40, 3750)}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def payload():
    return {f: (ROOT / f).read_bytes() for f in FILES}


def manifest(data):
    return {k: digest(v) for k, v in data.items()}


def execute(task, data):
    # No local environment, tokens, project directories or ledger in data.
    started = time.monotonic()
    assert set(data) == set(FILES) and manifest(data) == task["files"]
    with tempfile.TemporaryDirectory() as tmp:
        for name, val in data.items():
            (Path(tmp) / name).write_bytes(val)
        for target in ["escape", "treefinish"]:
            subprocess.run(
                ["g++", "-O3", "-std=c++17", target + ".cpp", "-o", target],
                cwd=tmp,
                check=True,
                timeout=40,
            )
        cfg = task["config"]
        out = subprocess.check_output(
            [sys.executable, "-I", "-B", "islands.py", json.dumps(cfg)],
            cwd=tmp,
            timeout=cfg["seconds"] + 60,
        )
        receipt = json.loads(out)
        assert receipt["config"] == cfg
        compressed = zlib.compress(out, 4)
        assert len(compressed) < 12 * 1024 * 1024
        return dict(
            task=task, sha256=digest(compressed), raw=compressed, elapsed=time.monotonic() - started
        )


COMMON = dict(
    image=IMAGE, retries=0, scaledown_window=5, cpu=(8.0, 8.0), memory=(2048, 2048), serialized=True
)


@APP.function(**COMMON, timeout=165, max_containers=1)
def pilot(task: dict, data: dict):
    return execute(task, data)


@APP.function(**COMMON, timeout=3750, max_containers=40)
def search(task: dict, data: dict):
    return execute(task, data)
