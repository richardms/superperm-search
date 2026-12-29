"""The options of experiments/open_pairs, its programs on small cases, and the recorded totals."""
import json
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path

import pytest

from docs.n7_restrictions import check_current as current
from docs.n7_restrictions import long_companions

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "experiments" / "open_pairs"
FLAGS = ("-O2 -march=native -std=c++20 -pthread -fassociative-math -fno-signed-zeros "
         "-fno-trapping-math -fno-math-errno").split()
AVX = "avx512f" in (Path("/proc/cpuinfo").read_text() if Path("/proc/cpuinfo").exists() else "")
needs_build = pytest.mark.skipif(not (shutil.which("g++") and AVX), reason="needs g++ and AVX-512")


def test_options_are_the_open_ones():
    record, _, _, remaining, reported = current.reconcile()
    sizes = set(long_companions.read_sizes())
    loops = defaultdict(set)
    for o in remaining:
        if o.x or o in reported or (o.y == 0 and (o.t, o.h) in sizes):
            continue
        marks = (int(record[o]["J"]) + 43 * o.r) // 8
        loops[f"{o.r}:{marks}"].add((o.B, o.y))
    want = {k: (sum({1 << b for b, y in v if y == 0}), any(y for _, y in v)) for k, v in loops.items()}
    have = {}
    for line in (HERE / "options.txt").read_text().splitlines():
        pair, mask, four = line.split()
        have[pair] = (int(mask), four == "four")
    assert len(have) == 87
    assert have == want


def build(tmp_path, name, *more):
    out = tmp_path / name
    subprocess.run(["g++", *FLAGS, *more, str(HERE / f"{name}.cpp"), "-o", str(out)], check=True)
    return out


@needs_build
def test_planted_companions_are_found(tmp_path):
    plant = build(tmp_path, "plant")
    for loops in (0, 2, 8):
        r = subprocess.run([str(plant), "4", "10", "15", "5", "20000000", str(loops)], cwd=HERE,
                           capture_output=True, text=True, check=True)
        assert "rings 15 found 15 capped 0 wrong 0" in r.stdout


@needs_build
def test_damaged_and_foreign_files_stop_the_run(tmp_path):
    prog = build(tmp_path, "open_pairs")
    out = tmp_path / "out"

    def run(targets="56:302,64:345"):
        return subprocess.run([str(prog), targets, "1", str(out), "200000", "0", "2"], cwd=HERE,
                              capture_output=True).returncode
    assert run() == 0 and run() == 0
    assert run("56:302") != 0
    part = out / "p1.txt"
    whole = part.read_bytes()
    part.write_bytes(whole[:-3])
    assert run() != 0
    part.write_bytes(bytes(len(whole)))
    assert run() != 0
