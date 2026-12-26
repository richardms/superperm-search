"""Edge assembly crossover (issue 178): the program builds and finds 153 at five symbols, a seeded run keeps
its seeds' best, and the stored results hold."""
import gzip
import itertools
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "experiments" / "edge_assembly"
DATA = ROOT / "data" / "edge_assembly"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))


@pytest.fixture(scope="module")
def binary(tmp_path_factory):
    compiler = shutil.which("c++")
    if compiler is None:
        pytest.skip("no C++ compiler")
    exe = tmp_path_factory.mktemp("bin") / "eax"
    subprocess.run([compiler, "-O2", "-std=c++17", str(HERE / "eax.cpp"), "-o", str(exe)], check=True)
    return exe


def is_superpermutation(s, n):
    return all("".join(p) in s for p in itertools.permutations("123456789"[:n]))


def test_five_symbols_reach_153(binary, tmp_path):
    out = tmp_path / "t5"
    subprocess.run([str(binary), "5", "1", "100", "30", "50", "60", str(out)], check=True)
    final = [x.split() for x in open(f"{out}.final.txt")]
    assert int(final[0][0]) == 153
    assert all(len(s) == int(L) and is_superpermutation(s, 5) for L, s in final)
    assert open(f"{out}.log").read().splitlines()[-1].startswith("done")


def test_a_seeded_run_at_seven_symbols(binary, tmp_path):
    from seeds import known_seeds
    seeds = tmp_path / "seeds.txt"
    seeds.write_text("\n".join(known_seeds()[:4]) + "\n")
    out = tmp_path / "s7"
    subprocess.run([str(binary), "7", "1", "4", "5", "2", "60", str(out), str(seeds), "seg", "12", "1", "5907"],
                   check=True)
    assert "seeds=4" in open(f"{out}.log").readline()
    final = [x.split() for x in open(f"{out}.final.txt")]
    assert int(final[0][0]) == 5905 and all(is_superpermutation(s, 7) for _, s in final[:1])
    harvest = [x.split() for x in open(f"{out}.harvest.txt")]
    assert all(len(s) == int(L) <= 5907 for L, s in harvest)


def test_stored_runs():
    d = json.loads((DATA / "runs.json").read_text())
    runs = {r["name"]: r for r in d["runs"]}
    assert runs["n5_ls1"]["best_end"] == 153
    assert min(r["best_end"] for k, r in runs.items() if k.startswith("n6")) > 872
    for k in ("n7_known_seg", "n7_known_rand"):
        assert runs[k]["best_end"] == runs[k]["best_start"] == 5905 and runs[k]["seeds"] == 168
    assert runs["n7_weaker_seg"]["mean_end"] == runs["n7_weaker_seg"]["mean_start"]   # no parent was beaten
    assert runs["n7_greedy"]["best_end"] > 6000


def test_stored_new_strings():
    from how_new import how_new, stored
    rows = [x.split() for x in gzip.open(DATA / "new_strings.txt.gz", "rt")]
    strings = [s for *_, s in rows]
    assert all(len(s) == int(L) and is_superpermutation(s, 7) for L, _, _, s in rows)
    # new when found; the corpus is left out here because strings may be added to it later
    by, new = how_new(strings, stored(corpus=False))
    assert len(new) == len(strings) == sum(by.values())                     # all different, none in the census
    d = json.loads((DATA / "runs.json").read_text())
    assert {int(k): v for k, v in d["new"].items()} == dict(by)


def test_stored_ab_cycles():
    from abcycles import summary
    assert summary() == json.loads((DATA / "abcycles.json").read_text())
