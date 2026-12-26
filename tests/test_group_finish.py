"""Issue 95: finishes with a prescribed symmetry group (the problem on the orbits of the group)."""
import collections
import gzip
import json
import lzma
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "group_finish"))
DATA = ROOT / "data" / "group_finish"

import orbits  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.routes import build_string  # noqa: E402

CORPUS = "66666[4321]66666[4321]66666[4321]66666"
TWO = "66666[4321]66666"


def name(nm):
    return f"{nm[0]}{'r' if nm[1] else ''}"


@pytest.fixture(scope="module")
def corpus_group():
    rows, names = orbits.group(CORPUS)
    return rows, [name(nm) for nm in names], orbits.loop_maps(rows)


def pick(rows, names, wanted):
    return [rows[names.index(w)] for w in ["1234567", *wanted]]


def lines(fn):
    op = lzma.open if fn.endswith(".xz") else gzip.open if fn.endswith(".gz") else open
    return [json.loads(x) for x in op(DATA / fn, "rt")]


def test_the_maps_of_the_corpus_main_path(corpus_group):
    rows, names, _ = corpus_group
    assert len(rows) == 48 and sum(n.endswith("r") for n in names) == 24
    subs, mult = orbits.subgroups(rows)
    reps = orbits.conjugacy_classes(subs, mult, 48)
    assert len(subs) == 120 and len(reps) == 54 and sum(size for _, size in reps) == 120
    assert collections.Counter(len(K) for K, _ in reps) == {1: 1, 2: 7, 3: 1, 4: 11, 6: 7, 8: 7, 12: 11, 16: 1,
                                                            24: 7, 48: 1}
    kind = orbits.class_representative(subs, mult, 48)
    assert set(kind) == set(subs) and set(kind.values()) == {K for K, _ in reps}


def test_six_maps_exactly_24_finishes_and_none_with_eight(corpus_group):
    pytest.importorskip("numba")
    rows, names, lmaps = corpus_group
    six = pick(rows, names, ["1234675", "1234756", "1432567r", "1432675r", "1432756r"])
    r = orbits.invariant_finishes(CORPUS, six)
    assert r["result"] == "complete" and len(r["finishes"]) == 24 and len(set(r["strings"])) == 24
    for loops, w in zip(r["finishes"], r["strings"]):
        assert len(w) == 5907 and is_superpermutation(w, 7)
        assert len(orbits.own_group(loops, lmaps)) == 6
    eight = pick(rows, names, ["1234576", "1432567r", "1432576r", "3214567r", "3214576r", "3412567", "3412576"])
    r = orbits.invariant_finishes(CORPUS, eight)
    assert r["result"] == "complete" and r["finishes"] == []


def test_a_map_that_keeps_a_1_cycle_in_place_is_refused(corpus_group):
    rows, names, _ = corpus_group
    hm, *_, why = orbits.quotient(CORPUS, pick(rows, names, ["2143576r"]))
    assert hm is None and why == "a map keeps a 1-cycle in place"
    r5, n5 = orbits.group("66666")
    n5 = [name(nm) for nm in n5]
    five = pick(r5, n5, ["2345167", "3451267", "4512367", "5123467"])
    assert orbits.quotient("66666", five)[-1] == "138 loops are not a multiple of 5"


def test_two_whole_3_cycles_with_four_maps():
    pytest.importorskip("numba")
    rows, names = orbits.group(TWO)
    names = [name(nm) for nm in names]
    assert len(rows) == 8
    r = orbits.invariant_finishes(TWO, pick(rows, names, ["1432567r", "5234167", "5432167r"]))
    assert r["result"] == "complete" and len(r["finishes"]) == 6
    assert all(len(w) == 5907 and is_superpermutation(w, 7) for w in r["strings"])


def test_stored_verdicts():
    C = lines("classes.jsonl")
    assert len(C) == 66 and len({c["id"] for c in C}) == 66
    assert collections.Counter(c["result"] for c in C) == {
        "complete": 38, "a map keeps a 1-cycle in place": 25, "138 loops are not a multiple of 10": 2,
        "138 loops are not a multiple of 5": 1}
    assert {(c["route"], c["order"], c["conjugates"], c["finishes"]) for c in C if c["finishes"]} == {
        (CORPUS, 3, 1, 2320), (CORPUS, 6, 2, 24), (CORPUS, 4, 6, 2), (CORPUS, 4, 1, 1608), (CORPUS, 4, 6, 762),
        (CORPUS, 4, 3, 172), (CORPUS, 4, 1, 372), (CORPUS, 4, 3, 548), (TWO, 4, 1, 6), (TWO, 4, 1, 182),
        ("6664666[4312]6664666[4312]6664666", 3, 1, 14)}
    corpus = [c for c in C if c["route"] == CORPUS]
    assert len(corpus) == 46 and len(corpus[0]["spellings"]) == 3
    assert sum(c["result"] == "complete" for c in corpus) == 31
    assert not any(c["finishes"] for c in corpus if c["order"] >= 8)


def test_every_listed_finish_is_kept_by_its_group(corpus_group):
    rows, names, lmaps = corpus_group
    counts = {c["id"]: c["finishes"] for c in lines("classes.jsonl")}
    F = lines("finishes.jsonl.xz")
    assert {r["id"]: len(r["finishes"]) for r in F} == {k: v for k, v in counts.items() if v}
    three = [r for r in F if r["route"] == CORPUS and len(r["maps"]) == 3][0]
    assert len({tuple(f) for f in three["finishes"]}) == 2320
    own = collections.Counter(len(orbits.own_group(f, lmaps)) for f in three["finishes"])
    assert own == {3: 2272, 6: 48}                     # 48 = the 24 finishes of each of the two groups of six
    for r in F:
        if r["route"] != CORPUS:
            continue
        K = [names.index(m) for m in r["maps"]]
        for f in r["finishes"][::37]:
            assert set(K) <= set(orbits.own_group(f, lmaps))


def test_different_finishes_and_their_strings(corpus_group):
    rows, names, lmaps = corpus_group
    D = lines("different_finishes.jsonl.gz")
    W = [x.strip() for x in lzma.open(DATA / "strings_5907.txt.xz", "rt")]
    assert len(D) == len(W) == 1022 and len(set(W)) == 1022
    assert all(len(w) == 5907 and is_superpermutation(w, 7) for w in W)
    assert collections.Counter(d["route"] for d in D) == {
        CORPUS: 921, TWO: 94, "6664666[4312]6664666[4312]6664666": 7}
    assert collections.Counter(d["group_order"] for d in D) == {2: 46, 3: 149, 4: 821, 6: 6}
    assert sum(d["images"] for d in D) == 12350
    assert sum(d["known_before"] is None for d in D) == 1014
    assert collections.Counter(d["known_before"] for d in D if d["known_before"]) == {
        "many_orders_corpus_path.jsonl.gz": 5, "a stored string, read as a finish of this main path": 2,
        "the structure of a stored string (issue 48 symmetric chains)": 1}
    for d, w in list(zip(D, W))[::41]:
        assert build_string(d["route"], d["loops"], 7, 0) == w
        if d["route"] == CORPUS:
            assert tuple(d["loops"]) == orbits.first_image(d["loops"], lmaps)
            own = orbits.own_group(d["loops"], lmaps)
            assert [names[i] for i in own] == d["maps"] and d["images"] == 48 // len(own)
    # the twofold ones: 18 of the 46 have a symmetry that does not reverse the string
    two = [d for d in D if d["group_order"] == 2]
    assert sum(d["reversing"] == 0 for d in two) == 18
    new = [min(d["apart_stored"], d["apart_mirror_searches"]) for d in D if d["known_before"] is None]
    assert min(new) == 2 and sorted(new)[len(new) // 2] == 62 and sum(a > 40 for a in new) == 962


def test_runs_with_two_maps():
    pytest.importorskip("numba")
    R = lines("two_maps.jsonl.gz")
    assert len(R) == 1160
    tally = collections.Counter((r["map"], r["result"]) for r in R)
    assert tally == {("1234576", "dead"): 400, ("1234576", "open"): 37, ("1234576", "works"): 3,
                     ("1432576r", "open"): 130, ("1432576r", "works"): 70, ("2143567r", "dead"): 80,
                     ("2143567r", "open"): 120, ("3412567", "dead"): 11, ("3412567", "open"): 174,
                     ("3412567", "works"): 15, ("3412576", "open"): 107, ("3412576", "works"): 13}
    quick = min((r for r in R if r["result"] == "works" and r["map"] == "3412576"), key=lambda r: r["steps"])
    rows, names = orbits.group(CORPUS)
    names = [name(nm) for nm in names]
    again = orbits.first_finish(CORPUS, pick(rows, names, ["3412576"]), tuple(s - 1 for s in quick["barred"]),
                                quick["cap"], quick["seed"])
    assert again["result"] == "works" and again["loops"] == quick["loops"] and again["steps"] == quick["steps"]
    assert is_superpermutation(again["string"], 7) and len(again["string"]) == 5907


def test_no_walk_of_whole_3_cycles_visits_the_larger_set():
    import larger_sets
    four = larger_sets.walks(4)
    assert [len(r["main_paths"]) for r in four if r["symbols"] == [1, 2, 3, 4]] == [8]
    three = larger_sets.walks(3)
    assert len(three) == 10 and all(r["complete"] and not r["main_paths"] and r["one_cycles"] == 360 for r in three)
