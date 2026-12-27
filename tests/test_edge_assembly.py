"""Edge assembly crossover (issue 178): the program builds and finds 153 at five symbols, a seeded run keeps
its seeds' best, and the stored results hold."""
import gzip
import itertools
import json
import re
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


def exact_costs(out):
    done = Path(f"{out}.log").read_text().splitlines()[-1]
    assert done.startswith("done")
    m = re.search(r"initial_cost (\d+) final_cost (\d+) strict_improvements (\d+)$", done)
    assert m is not None
    start, end, strict = map(int, m.groups())
    assert start - end >= strict >= 0
    return start, end, strict


def test_five_symbols_reach_153(binary, tmp_path):
    out = tmp_path / "t5"
    subprocess.run([str(binary), "5", "1", "100", "30", "50", "60", str(out)], check=True)
    final = [x.split() for x in open(f"{out}.final.txt")]
    assert int(final[0][0]) == 153
    assert all(len(s) == int(L) and is_superpermutation(s, 5) for L, s in final)
    start, end, strict = exact_costs(out)
    assert start > end and strict > 0


@pytest.mark.parametrize("n, best", [(3, 9), (4, 33)])
def test_three_and_four_symbols_reach_the_optimum(binary, tmp_path, n, best):
    out = tmp_path / f"t{n}"
    subprocess.run([str(binary), str(n), "1", "50", "30", "50", "60", str(out)], check=True)
    final = [x.split() for x in open(f"{out}.final.txt")]
    assert int(final[0][0]) == best
    assert all(len(s) == int(L) and is_superpermutation(s, n) for L, s in final)


def test_children_are_harvested_without_the_local_search(binary, tmp_path):
    out = tmp_path / "h5"
    subprocess.run([str(binary), "5", "1", "100", "30", "50", "60", str(out), "-", "single", "12", "0", "160"],
                   check=True)
    harvest = [x.split() for x in open(f"{out}.harvest.txt")]
    # one line per different tour; two tours can give the same string
    assert harvest and all(len(s) == int(L) <= 160 and is_superpermutation(s, 5) for L, s in harvest)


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
    assert exact_costs(out) == (4 * 5905, 4 * 5905, 0)


def test_stored_runs():
    d = json.loads((DATA / "runs.json").read_text())
    runs = {r["name"]: r for r in d["runs"]}
    assert runs["n5_ls1"]["best_end"] == 153
    assert min(r["best_end"] for k, r in runs.items() if k.startswith("n6")) > 872
    for k in ("n7_known_seg", "n7_known_rand"):
        assert runs[k]["best_end"] == runs[k]["best_start"] == 5905 and runs[k]["seeds"] == 168
    assert runs["n7_weaker_seg"]["mean_end"] == runs["n7_weaker_seg"]["mean_start"]   # no parent was beaten
    assert runs["n7_greedy"]["best_end"] > 6000
    # exact counts of the three seeded runs, repeated in full: a rounded mean could hide one letter
    known = 85 * 5905 + 83 * 5906
    totals = {"n7_known_seg": known, "n7_known_rand": known,
              "n7_weaker_seg": 25 * (5907 + 5908 + 5912 + 5913)}
    assert d["exact_seeded_replays"].keys() == totals.keys()
    for name, start in totals.items():
        replay = d["exact_seeded_replays"][name]
        assert replay["generations"] == runs[name]["generations"]
        assert replay["initial_cost"] == replay["final_cost"] == start
        assert replay["strict_improvements"] == 0


def test_stored_new_strings():
    pytest.importorskip("ortools")                       # how_new reads the census through superperm.corpus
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
