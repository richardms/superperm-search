"""Many random orders of the mirror search, islands, other four-letter joins (issues 70 and 86)."""
import collections
import gzip
import json
import lzma
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
for folder in ("mirror_finish", "structure_census", "cross_finish"):
    sys.path.insert(0, str(ROOT / "experiments" / folder))

from cross import MainPath  # noqa: E402
from finish import finish, renamed  # noqa: E402
from flips import close_flips, flips_of  # noqa: E402
from structure import classes, shared, walked  # noqa: E402
from superperm.corpus import canonical  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import build_string, lay, mirror  # noqa: E402

DATA = ROOT / "data" / "mirror_finish"
CORPUS_PATH = "66666[4321]66666[4321]66666[4321]66666"
PAIRS = {(1, 3), (2, 4), (2, 5), (2, 6), (2, 7), (4, 5), (4, 6), (4, 7), (5, 6), (5, 7), (6, 7)}


def load(name):
    rows = [json.loads(x) for x in gzip.open(DATA / f"many_orders_{name}.jsonl.gz", "rt")]
    strings = lzma.open(DATA / f"strings_many_orders_{name}.txt.xz", "rt").read().split()
    assert len(rows) == len(strings)
    return rows, strings


def mirror_image_of_itself(w: str) -> bool:
    return renamed(w) == renamed(w[::-1])


@pytest.mark.parametrize("name", ["corpus_path", "other_paths"])
def test_every_string_is_checked_and_built_from_its_loops(name):
    hop = [t[0] + 1 for t in tables(7).tc_names]            # the symbol that hops in each loop
    rows, strings = load(name)
    assert len({r["sha"] for r in rows}) == len(rows) == len({canonical(w) for w in strings})
    for r, w in zip(rows, strings):
        assert len(w) == r["length"] == 5907 and is_superpermutation(w, 7)
        assert build_string(r["route"], r["loops"], 7, 0) == w
        assert r["route"] == mirror(r["route"]) and lay(r["route"], 7).score == 5
        assert mirror_image_of_itself(w)
        assert len(r["never_hop"]) == 2 and not {hop[q] for q in r["loops"]} & set(r["never_hop"])


def test_the_corpus_path_gives_structures_far_apart():
    rows, strings = load("corpus_path")
    assert {r["route"] for r in rows} == {CORPUS_PATH} and len(rows) >= 306
    assert sum(r["known_before"] for r in rows) == 1                # one was found by the other-joins run
    assert {tuple(r["never_hop"]) for r in rows} == PAIRS           # every pair of barred symbols finishes
    assert all(r["walked"] == 140 for r in rows)
    far = sorted(r["apart_stored"] for r in rows)                   # far from everything stored before
    assert far[0] == 41 and far[1] == 50
    assert not any(r["known_before"] for r in rows[:99]) and min(r["apart_stored"] for r in rows[:99]) == 51
    assert len({r["structure"] for r in rows}) >= 260 and len({r["group75"] for r in rows}) >= 123
    assert sum(r["flips"] == 0 for r in rows) >= 122
    assert all(r["flips"] == 0 for r in rows if r["never_hop"] == [1, 3])       # these are all rigid
    # measured again on the first 30
    X = np.array([walked(w) for w in strings[:30]])
    size = X.sum(axis=1)
    S = shared(X)
    D = np.maximum(size[:, None], size[None, :]) - S
    assert (size == 140).all()
    near = (D + 999 * np.eye(30, dtype=D.dtype)).min(axis=1)
    assert all(near[i] >= r["apart_in_run"] for i, r in enumerate(rows[:30]))    # more strings: only nearer
    assert np.median(D[np.triu_indices(30, 1)]) >= 70
    assert len(set(classes(S, size, part=0.75).tolist())) >= 25


def test_a_stored_order_finds_its_string_again():
    rows, strings = load("corpus_path")
    i = min(range(len(rows)), key=lambda k: rows[k]["steps"])
    r = rows[i]
    (got,) = finish(r["route"], 3_000_000, r["seed"], [tuple(z - 1 for z in r["never_hop"])])
    assert got["result"] == "works" and got["nodes"] == r["steps"] and got["string"] == strings[i]


def test_islands():
    rows, _ = load("corpus_path")
    seeds = {r["sha"]: r for r in rows}
    recs = [json.loads(x) for x in lzma.open(DATA / "islands_corpus_path.jsonl.xz", "rt")]
    assert {rec["seed"] for rec in recs} <= set(seeds)
    P = MainPath(CORPUS_PATH)
    for rec in recs:
        seed = seeds[rec["seed"]]
        assert rec["route"] == CORPUS_PATH and rec["finishes"][0] == sorted(seed["loops"])
        assert len(rec["finishes"]) == rec["size"] and (rec["size"] == 1) == (seed["flips"] == 0)
        assert len({tuple(f) for f in rec["finishes"]}) == rec["size"]
        assert rec["complete"] == (rec["size"] < 4000)
    assert sum(rec["size"] == 1 for rec in recs) >= 42 and sum(rec["size"] for rec in recs) >= 39_000
    # Only the first 99 seeds belong to the initial snapshot. Some capped walks overlap.
    from mirror import setup
    sq = setup(CORPUS_PATH)[0]["sq"].tolist()
    initial = {r["sha"] for r in rows[:99]}
    finishes, strings = set(), set()
    snapshot = [rec for rec in recs if rec["seed"] in initial]
    assert len(snapshot) == len({rec["seed"] for rec in snapshot}) == 99
    for rec in snapshot:
        local = set()
        for f in rec["finishes"]:
            loops = tuple(sorted(f))
            finishes.add(loops)
            # Fixed path and normalised start. Reversal takes each loop to its mirror.
            local.add(min(loops, tuple(sorted(sq[q] for q in f))))
        assert len(local) == rec["strings"]
        strings.update(local)
    assert sum(rec["size"] for rec in snapshot) == 39314
    assert sum(rec["strings"] for rec in snapshot) == 21865
    assert (len(finishes), len(strings)) == (38891, 21585)
    # one island in full: 81 finishes, 45 different strings, closed under flips from any member
    small = next(rec for rec in recs if rec["size"] == 81)
    built = [build_string(CORPUS_PATH, f, 7, 0) for f in small["finishes"]]
    assert all(len(w) == 5907 and is_superpermutation(w, 7) for w in built)
    assert len({canonical(w) for w in built}) == small["strings"] == 45
    assert sum(mirror_image_of_itself(w) for w in built) == 9          # the rest are ordinary strings
    again = close_flips(P, [small["finishes"][40]])
    assert {tuple(sorted(f)) for f in again} == {tuple(f) for f in small["finishes"]}
    # a flip changes four loops
    T = P.tree(small["finishes"][0])
    out, into = flips_of(P, T)[0]
    assert len(out) == len(into) == 4


def test_other_main_paths_give_few_strings():
    rows, _ = load("other_paths")
    per_path = collections.Counter(r["route"] for r in rows)
    assert CORPUS_PATH not in per_path
    spellings = {t for t in per_path if t.replace("[4312]", "[4321]") == CORPUS_PATH}
    assert len(spellings) == 3
    assert max(n for t, n in per_path.items() if t not in spellings) <= 6
    assert sum(n <= 2 for n in per_path.values()) >= 28
    assert sum(not r["known_before"] for r in rows) >= 40


def test_other_four_letter_joins():
    s = [json.loads(x) for x in open(DATA / "strings_other_joins.jsonl")]
    assert len(s) == 16 and len({r["route"] for r in s}) == 10 and not any(r["known_before"] for r in s)
    for r in s:
        w = r["string"]
        assert len(w) == 5907 and is_superpermutation(w, 7) and build_string(r["route"], r["loops"], 7, 0) == w
        assert r["mirror"] and mirror_image_of_itself(w) and "[4" in r["route"]
    assert min(r["apart"] for r in s) == 54 and max(r["apart"] for r in s) == 78
    assert CORPUS_PATH in {r["route"] for r in s}                      # the corpus's own main path finishes
    v = [json.loads(x) for x in gzip.open(DATA / "verdicts_other_joins.jsonl.gz", "rt")]
    assert collections.Counter(r["result"] for r in v) == {"dead": 2692, "open": 464, "works": 16}
    paths = [json.loads(x)["route"] for x in gzip.open(DATA / "paths_value5_other_joins.jsonl.gz", "rt")]
    assert len(paths) == 632 and set(paths) == {r["route"] for r in v}
    assert all(lay(t, 7).score == 5 and mirror(t) == t for t in paths[::25])


def test_one_whole_3cycle_finishes():
    rows, strings = load("one_3cycle")
    assert len(rows) >= 3 and {r["route"] for r in rows} == {"66666"} and not any(r["known_before"] for r in rows)
    assert len(lay("66666", 7).rows) == 5 and len(lay("66666", 7).cycles) == 30
    for r, w in zip(rows, strings):
        assert len(w) == 5907 and is_superpermutation(w, 7) and build_string("66666", r["loops"], 7, 0) == w
        assert len(r["loops"]) == 138 and mirror_image_of_itself(w)
        assert r["walked"] == 143 and r["apart_stored"] >= 69
    assert (rows[0]["never_hop"], rows[0]["seed"], rows[0]["steps"]) == ([2, 3], 46, 263_363)
    (got,) = finish("66666", 3_000_000, 46, [(1, 2)])
    assert got["result"] == "works" and got["string"] == strings[0]


def test_three_whole_3cycles_finish():
    one, three = "66666", "66666[4321]66666[4321]66666"
    v = [json.loads(x) for x in open(DATA / "verdicts_one_and_three_3cycles.jsonl")]
    assert all(r["limit"] == 3_000_000 for r in v)
    assert collections.Counter((r["route"], r["result"]) for r in v) == {
        (one, "open"): 200, (three, "open"): 159, (three, "works"): 1}
    rows, strings = load("three_3cycles")
    assert len(rows) >= 1 and {r["route"] for r in rows} == {three} and not any(r["known_before"] for r in rows)
    r, w = rows[0], strings[0]
    assert (r["never_hop"], r["seed"], r["steps"]) == ([5, 6], 39, 1_447_016)
    assert len(w) == 5907 and is_superpermutation(w, 7) and build_string(three, r["loops"], 7, 0) == w
    assert len(lay(three, 7).rows) == 15 and len(r["loops"]) == 126 and mirror_image_of_itself(w)
    assert r["apart_stored"] == 69


def test_later_passes_final_counts():
    def cases(name):
        out = {}
        for r in map(json.loads, gzip.open(DATA / name, "rt")):
            key = r["route"], tuple(sorted(r["never_hop"]))
            assert key not in out
            out[key] = r
        return out

    first, later = cases("verdicts.jsonl.gz"), cases("verdicts_later_passes.jsonl.gz")
    change = collections.Counter()
    for key, r in later.items():
        old = first[key]
        assert old["result"] in ("open", r["result"])             # nothing decided came out differently
        change[old["value"], len(key[1]), old["result"], r["result"]] += 1
    assert change == {
        (10, 0, "open", "dead"): 91, (10, 0, "open", "works"): 2, (10, 0, "open", "open"): 46,
        (10, 1, "open", "dead"): 4, (10, 1, "dead", "dead"): 5,
        (10, 2, "dead", "dead"): 29, (10, 2, "works", "works"): 1,
        (5, 2, "open", "dead"): 1131, (5, 2, "open", "works"): 46, (5, 2, "open", "open"): 357,
        (5, 2, "dead", "dead"): 1017}
    still = collections.Counter((r["value"], len(key[1])) for key, r in first.items()
                                if later.get(key, r)["result"] == "open" and r["value"] in (5, 10))
    assert still == {(10, 0): 46, (10, 1): 8, (5, 2): 1703}
    s = [json.loads(x) for x in open(DATA / "strings_later_passes.jsonl")]
    earlier = {json.loads(x)["string"] for x in open(DATA / "strings_second_pass.jsonl")}
    assert earlier <= {r["string"] for r in s}                     # the second-pass file is included
    for r in s:
        w = r["string"]
        assert len(w) == r["length"] and is_superpermutation(w, 7) and build_string(r["route"], r["loops"], 7, 0) == w
    s7 = [r for r in s if r["length"] == 5907]
    assert len(s7) == 46 and len({r["route"] for r in s7}) == 34 and not any(r["known_before"] for r in s7)
    assert sum(r["apart"] >= 50 for r in s7) == 36 and sum(r["apart"] == 0 for r in s7) == 9
    assert collections.Counter(r["length"] for r in s) == {5906: 7, 5907: 46}
