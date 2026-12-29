"""The options of experiments/open_pairs, its programs on small cases, and the recorded totals."""
import gzip
import shutil
import subprocess
from collections import Counter, defaultdict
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
    roots = (out / "roots.txt").read_bytes()
    assert run("56:302") != 0
    assert (out / "roots.txt").read_bytes() == roots
    part = out / "p1.txt"
    whole = part.read_bytes()
    part.write_bytes((out / "p0.txt").read_bytes())
    assert run() != 0
    part.write_bytes(whole)
    assert run() == 0
    part.write_bytes(whole[:-3])
    assert run() != 0
    part.write_bytes(bytes(len(whole)))
    assert run() != 0


@needs_build
def test_weighted_look_not_allowed_during_root_generation(tmp_path):
    prog = build(tmp_path, "open_pairs", "-DROOTS=14")
    import os
    def run(**kwargs):
        env = dict(os.environ, SPLIT="0/5", LF="9", LK="10", **kwargs)
        return subprocess.run([str(prog), "15:84", "1", str(tmp_path / "out"), "1", "0", "1"],
                              cwd=HERE, env=env, capture_output=True)
    bad = run(PLAIN="0")
    assert bad.returncode != 0 and b"LF must exceed ROOTS" in bad.stderr
    assert not (tmp_path / "out").exists()
    assert run(PLAIN="1").returncode == 0


@needs_build
def test_duplicate_finish_chunk_stops_run(tmp_path):
    prog = build(tmp_path, "finish")
    listing = tmp_path / "mains.txt"
    archive = ROOT / "docs" / "n7_restrictions" / "short_companions_mains.txt"
    words = [x.split()[3] for x in archive.read_text().splitlines() if x.split()[1] == "73:394"][:2]
    assert len(words) == 2
    listing.write_text("".join(f"73:394 {w}\n" for w in words))
    out = tmp_path / "finish"

    def run():
        return subprocess.run([str(prog), str(listing), "1", str(out), "1"], cwd=HERE,
                              capture_output=True).returncode

    assert run() == 0 and run() == 0
    part = out / "f1.txt"
    whole = part.read_bytes()
    part.write_bytes((out / "f0.txt").read_bytes())
    assert run() != 0
    part.write_bytes(whole)
    assert run() == 0


def table(name):
    lines = gzip.open(ROOT / "data" / "open_pairs" / name, "rt").read().splitlines()
    head = lines[0].split("\t")
    return [dict(zip(head, x.split("\t"))) for x in lines[1:]]


def test_every_part_is_there_and_the_long_pairs_are_empty():
    parts = defaultdict(list)
    for x in table("parts.tsv.gz"):
        parts[x["run"]].append(x)
    want = {"short": range(256), "middle": range(256), "long88": range(8192), "part5788": range(8000),
            "long81": [n for n in range(8192) if n != 5788]}
    assert set(parts) == set(want)
    for run, numbers in want.items():
        assert [int(x["part"]) for x in parts[run]] == list(numbers)
    prefixes = {run: sum(int(x["prefixes"]) for x in v) for run, v in parts.items()}
    assert prefixes == {"short": 377_630_788, "middle": 2_472_629_576, "long81": 231_819_299_933,
                        "long88": 152_140_441_705, "part5788": 60_183_339_760}
    assert all(not x["ends_and_mains"] for run in ("long81", "long88", "part5788") for x in parts[run])


def test_every_listed_main_from_45_rows_was_tested():
    listed = Counter()
    for x in table("parts.tsv.gz"):
        for word in x["ends_and_mains"].split():
            pair, count = word.split("=")
            listed[pair] += int(count.split("/")[1])
    mains = {x["pair"]: int(x["mains"]) for x in table("mains.tsv.gz")}
    assert {k: v for k, v in listed.items() if v} == mains
    tested = Counter()
    for x in table("finish.tsv.gz"):
        tested[x["pair"]] += int(x["mains"])
        assert x["leads"] == x["open"] == "0"
    assert tested == {k: v for k, v in mains.items() if int(k.split(":")[0]) >= 45}
    assert sum(tested.values()) == 2_307_463
