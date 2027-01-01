"""The options of experiments/open_pairs, its programs on small cases, and the recorded totals."""
import gzip
import hashlib
import importlib.util
import os
import re
import shutil
import subprocess
import sys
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
    out = tmp_path / "parts"            # not "finish": the program itself has that name here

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


def test_group_checker_options_and_child_rebuild_without_compiler(tmp_path):
    """Pure-Python coverage for the two checker paths that do not need g++ or AVX-512."""
    spec = importlib.util.spec_from_file_location("group_checker", HERE / "check_groups.py")
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    options = tmp_path / "options"
    options.write_text("\n \t\n41:222 3 -\n\n")
    assert checker.expected_loop_counts("41:222", options) == {0, 1}

    checker.MAIN = checker.main_classes(SMALL_MAIN.split()[1])
    checker.SUP = [frozenset(checker.NUM[p] for p in x) for x in checker.s.supports()]
    fit = [a for a in range(504) if len(checker.SUP[a] & checker.MAIN) < 2]
    all_sets = list(checker.sets_of_seven(fit, [checker.MAIN]))
    assert len(all_sets) == 528
    sets = all_sets[0]
    parent = checker.Node(0, 1, [sets], None)
    expected = checker.Node(1, 1, [sets], None)
    loop = next(i for i, (a, b) in enumerate(zip(parent.loop, expected.loop)) if a and b)
    parent.loop[loop] = False
    child = checker.Node(1, 1, [sets], parent)
    assert child.loop[loop]

    # A synthetic hand-off to SEARCHED for each B tests coverage, not companion outcomes.
    main, cert = tmp_path / "main", tmp_path / "cert"
    main.write_text(SMALL_MAIN + "\n")
    supports = ["SUPPORT " + " ".join(map(str, sorted(s))) for s in checker.SUP]
    entries = " ".join(str(a) for group in all_sets for a in group)

    def replay(counts, only_b=None):
        nodes = [f"NODE {i} 0 {b} {entries}\nSEARCHED {len(all_sets)}" for i, b in enumerate(counts)]
        cert.write_text("\n".join([*supports, *nodes, "END"]) + "\n")
        checker.check(main, cert, options, only_b)

    replay([0, 1])
    replay([0], only_b=0)
    with pytest.raises(ValueError, match="expected loop counts"):
        replay([0])
    with pytest.raises(ValueError, match="expected loop counts"):
        replay([0, 1, 2])


def table(name):
    lines = gzip.open(ROOT / "data" / "open_pairs" / name, "rt").read().splitlines()
    head = lines[0].split("\t")
    return [dict(zip(head, x.split("\t"))) for x in lines[1:]]


def test_every_part_is_there_and_the_long_pairs_are_empty():
    parts = defaultdict(list)
    for x in table("parts.tsv.gz"):
        parts[x["run"]].append(x)
    want = {"short": range(256), "middle": range(256), "long88": range(8192), "part5788": range(8000),
            "long81": [n for n in range(8192) if n != 5788],
            "extra": [n for n in range(2048) if n != 1735], "part1735": range(8000)}
    assert set(parts) == set(want)
    for run, numbers in want.items():
        assert [int(x["part"]) for x in parts[run]] == list(numbers)
    prefixes = {run: sum(int(x["prefixes"]) for x in v) for run, v in parts.items()}
    assert prefixes == {"short": 377_630_788, "middle": 2_472_629_576, "long81": 231_819_299_933,
                        "long88": 152_140_441_705, "part5788": 60_183_339_760,
                        "extra": 346_550_684_410, "part1735": 135_086_604_429}
    assert all(not x["ends_and_mains"] for run in ("long81", "long88", "part5788") for x in parts[run])
    assert all(word.endswith("/0") for run in ("extra", "part1735") for x in parts[run]
               for word in x["ends_and_mains"].split())


def test_every_listed_main_from_43_rows_was_tested():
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
    assert tested == {k: v for k, v in mains.items() if int(k.split(":")[0]) >= 42}
    assert sum(tested.values()) == 2_460_729


def fnv(h, data):
    for b in data:
        h = (h ^ b) * 1099511628211 & (1 << 64) - 1
    return h


def test_the_ordered_lists_are_those_of_the_finish_test():
    """The number in the first line of every result file is a hash of the settings and of the mains in order."""
    chain = (HERE / "chain.txt").read_text().split()
    chain = (chain + ["0"] * 600)[:600]
    options = sorted(x.split()[:2] for x in (HERE / "options.txt").read_text().splitlines())
    settings = " ".join([*chain, *(w for o in options for w in o), "5000000 0 0 2 5000"])
    recorded = {x["pair"]: x for x in table("mains.tsv.gz")}
    for name, pair, chunk, run in (("m42_ordered", "42:228", 4, 0x6d346e32dc376124),
                                   ("m43_ordered", "43:233", 20, 0xb27aa29bb10d2160),
                                   ("m44_ordered", "44:238", 20, 0x4142de919cf98a22)):
        text = gzip.open(ROOT / "data" / "open_pairs" / f"{name}.txt.gz", "rb").read()
        lines = text.decode().splitlines()
        assert len(lines) == int(recorded[pair]["mains"]) and all(x.startswith(pair + " ") for x in lines)
        assert hashlib.sha256("".join(x + "\n" for x in sorted(lines)).encode()).hexdigest() == recorded[pair]["sha256_of_sorted_lines"]
        assert fnv(fnv(14695981039346656037, f"finish 6 chunk {chunk} {settings}".encode()), text) == run


GROUP_RUNS = {"37:201": (2, 2, 0xf0a74e416e634f35), "38:206": (2, 16, 0x3c6a0219212f0207), "39:212": (2, 16, 0x8e871417e3284b8b),
              "40:217": (2, 16, 0x4f9ecaaa9397f411), "41:222": (1, 16, 0xd3b9a7b32a543c49)}      # version, mains for each file, run


def test_every_main_of_37_to_41_rows_was_tested():
    recorded = {x["pair"]: x for x in table("mains.tsv.gz")}
    chain = ((HERE / "chain.txt").read_text().split() + ["0"] * 600)[:600]
    options = sorted(x.split()[:2] for x in (HERE / "options.txt").read_text().splitlines())
    files = defaultdict(list)
    for x in table("groups.tsv.gz"):
        files[x["pair"]].append(x)
    assert set(files) == set(GROUP_RUNS) == {k for k in recorded if 37 <= int(k.split(":")[0]) <= 41}
    for pair, (version, chunk, run) in GROUP_RUNS.items():
        text = gzip.open(ROOT / "data" / "open_pairs" / f"m{pair[:2]}_ordered.txt.gz", "rb").read()
        lines = text.decode().splitlines()
        assert len(lines) == int(recorded[pair]["mains"]) and all(x.startswith(pair + " ") for x in lines)
        assert hashlib.sha256("".join(x + "\n" for x in sorted(lines)).encode()).hexdigest() == recorded[pair]["sha256_of_sorted_lines"]
        settings = " ".join([f"finish_groups {version} chunk {chunk}", *chain, *(w for o in options for w in o), f"5000000 300000 {3000 if version == 1 else 8000} 0 0 -1"])
        assert fnv(fnv(14695981039346656037, settings.encode()), text) == run
        assert [int(x["file"]) for x in files[pair]] == list(range(-(-len(lines) // chunk)))
        for n, x in enumerate(files[pair]):
            assert int(x["chunk"]) == chunk and int(x["mains"]) == len(lines[n * chunk:(n + 1) * chunk])
            assert x["leads"] == x["open"] == "0" and sum(map(int, x["by_loops"].split(","))) == int(x["searches"])


SMALL_MAIN = "41:222 66664[312]466646664466646663[132]564666466646646666"


@needs_build
def test_groups_find_what_is_planted(tmp_path):
    plant = build(tmp_path, "plant_groups")
    for loops in (0, 2):
        r = subprocess.run([str(plant), "25", "3", "8", "16", str(loops), "60"], cwd=HERE, capture_output=True, text=True)
        assert r.returncode == 0 and "LOST" not in r.stdout
        found, long, lost = map(int, re.search(r"found (\d+), too long (\d+), lost (\d+);", r.stdout).groups())
        assert found + long == 25 and found >= 20 and lost == 0


@needs_build
def test_groups_hold_every_set_and_the_weights_are_right(tmp_path):
    """The number of sets equals that of finish.cpp, and check_groups.py, from the definitions, agrees with every step."""
    (tmp_path / "main.txt").write_text(SMALL_MAIN + "\n")
    counts = {}
    for name in ("finish", "finish_groups"):
        prog = build(tmp_path, name)
        out = tmp_path / f"out_{name}"
        env = {**os.environ, "SETS": "1", "BOTH": "1", "CERT": str(tmp_path / "cert")}
        subprocess.run([str(prog), str(tmp_path / "main.txt"), "1", str(out), "1"], cwd=HERE, env=env, check=True, capture_output=True)
        r = subprocess.run([sys.executable, str(HERE / "check_parts.py"), "finish", str(out), str(tmp_path / "main.txt"), "1"])
        assert r.returncode == 0
        counts[name] = int(re.search(r"mains 1 sets (\d+)", (out / "f0.txt").read_text())[1])
    assert counts["finish"] == counts["finish_groups"] == 528

    def check(cert):
        (tmp_path / "part").write_text("\n".join(cert))
        return subprocess.run([sys.executable, str(HERE / "check_groups.py"), str(tmp_path / "main.txt"), str(tmp_path / "part")],
                              capture_output=True, text=True)
    lines = (tmp_path / "cert").read_text().split("\n")
    good = check(lines)
    assert good.returncode == 0 and "41:222: 528 sets for 1 numbers of loops, all accounted for" in good.stdout
    last = max(i for i, x in enumerate(lines) if x.startswith("SWEEP"))
    assert check(lines[:last] + lines[last + 1:]).returncode != 0


    # Deliberately use a custom option mask for a two-loop-count certificate.
    # Removing all group records for one B used to be accepted as full coverage.
    options = tmp_path / "options"
    options.write_text("41:222 3 -\n")
    subprocess.run([str(prog), str(tmp_path / "main.txt"), "1", str(tmp_path / "out_two_b"),
                    "1", str(options)], cwd=HERE, env=env, check=True, capture_output=True)
    lines = (tmp_path / "cert").read_text().splitlines()
    partial, b = [], None
    for line in lines:
        if line.startswith("NODE "):
            b = int(line.split()[3])
        if b in (None, 0) or line == "END":
            partial.append(line)
    def check_options(cert, *args):
        (tmp_path / "part").write_text("\n".join(cert) + "\n")
        return subprocess.run([sys.executable, str(HERE / "check_groups.py"), str(tmp_path / "main.txt"),
                               str(tmp_path / "part"), "--options", str(options), *args],
                              capture_output=True, text=True)
    assert check_options(lines).returncode == 0
    bad = check_options(partial)
    assert bad.returncode != 0 and "expected loop counts [0, 1], saw [0]" in bad.stderr
    assert check_options(partial, "--only-b", "0").returncode == 0
    assert check_options(partial, "--only-b", "1").returncode != 0

    # A child rebuilds loop eligibility from its own components even if
    # the parent dropped an otherwise legal loop in an earlier weight sweep.
    spec = importlib.util.spec_from_file_location("group_checker", HERE / "check_groups.py")
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    checker.MAIN = checker.main_classes(SMALL_MAIN.split()[1])
    checker.SUP = [frozenset(map(int, line.split()[1:])) for line in lines if line.startswith("SUPPORT ")]
    fields = next(line.split()[4:] for line in lines if line.startswith("NODE ") and line.split()[3] == "1")
    sets = [tuple(map(int, fields[i:i + 7])) for i in range(0, len(fields), 7)]
    parent = checker.Node(0, 1, sets, None)
    subset = [y for y in sets if y[0] == sets[0][0]]
    expected = checker.Node(1, 1, subset, None)
    loop = next(i for i, (a, b) in enumerate(zip(parent.loop, expected.loop)) if a and b)
    parent.loop[loop] = False
    child = checker.Node(1, 1, subset, parent)
    assert child.loop[loop]
