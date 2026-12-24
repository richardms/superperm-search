"""The prefix space test of replay.cpp keeps every ending that passes the union test."""
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def fields(line):
    words = line.split()
    return {words[i]: int(words[i + 1]) for i in range(1, len(words) - 1, 2)}


@pytest.fixture(scope="module")
def replay(tmp_path_factory):
    compiler = shutil.which("c++") or shutil.which("g++")
    if compiler is None:
        pytest.skip("no C++ compiler")
    exe = tmp_path_factory.mktemp("replay") / "replay"
    source = ROOT / "docs" / "n7_restrictions" / "replay.cpp"
    subprocess.run([compiler, "-O2", "-std=c++17", str(source), "-o", str(exe)], check=True)
    return exe


def run(exe, *args):
    out = subprocess.run([str(exe), *args], check=True, capture_output=True, text=True).stdout
    return fields(out.strip().splitlines()[-1])


def test_prefix_test_keeps_the_union_passes(replay):
    plain = run(replay, "5904", "0", "28", "31")
    cut = run(replay, "5904", "0", "28", "31", "--cover")
    assert plain["prefixes"] == 2070556 and plain["union_passes"] == 96
    assert cut["union_passes"] == 96 and cut["endings"] == 96 and cut["leads"] == 0
    assert cut["prefixes"] < plain["prefixes"] and cut["prefix_cuts"] > 0


def test_parts_add_up(replay):
    parts = [run(replay, "5904", "0", "28", "31", "--cover", "--part", str(i), "2") for i in (0, 1)]
    assert sum(p["union_passes"] for p in parts) == 96
    assert sum(p["endings"] for p in parts) == 96
