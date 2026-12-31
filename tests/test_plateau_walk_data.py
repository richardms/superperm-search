"""Data of issue 324 (docs/plateau_walk.md): price walks with sideways steps across the plateau of 5,906 at the top of
the Pantone side, and re-solves one letter shorter around the heavy joins of the strings at its top.

`walks.jsonl.xz` holds every walk, one line each: its start by place in main's data (or the walk whose last string it
starts from), every region asked and every string taken (new ones by number in `new_strings.txt.xz`, stored ones by
place, each with the renaming that gives the walk's own string).  `heavy_joins.jsonl.xz` holds the regions around the
heavy joins and `plateau_summary.json` the counts.
"""
from __future__ import annotations

import collections
import functools
import json
import lzma
import random
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "plateau_walk"
for sub in ("price_walk", "region_walk", "region_control", "gather_corpus", "plateau_walk"):
    sys.path.insert(0, str(ROOT / "experiments" / sub))

import gather as G  # noqa: E402
import heavy_joins as HJ  # noqa: E402
import lagrange_sweep as LS  # noqa: E402
import price_walk as PW  # noqa: E402
import region as R  # noqa: E402
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402

SUMMARY = json.loads((DATA / "plateau_summary.json").read_text())
WALKS = [json.loads(x) for x in lzma.open(DATA / "walks.jsonl.xz", "rt")]
HEAVY = {s["set"]: s for s in map(json.loads, lzma.open(DATA / "heavy_joins.jsonl.xz", "rt"))}
NEW = lzma.open(DATA / "new_strings.txt.xz", "rt").read().split()
NEW_SET = frozenset(NEW)
NB = R.neighbours(7)
CYCLES = sorted(NB)
TOKEN = re.compile(r"\d|\[\d+\]")
WORD = re.compile(r"(?<![0-9])[1-7]{5906}(?![0-9])")
BY_NAME = {w["walk"]: w for w in WALKS}


@functools.lru_cache(maxsize=None)
def words_of(f):
    """The words of 5,906 digits 1 to 7 in the texts of a data file, in order."""
    return tuple(w for t in SS.texts(ROOT / f) for w in WORD.findall(t))


def renamed(base, how):
    """The string `how` = [map, rev] makes of a word: reversed if rev, symbol c renamed map[c - 1]."""
    m, rev = how
    t = base[::-1] if rev else base
    return t.translate(str.maketrans("1234567", m))


def taken_string(ref):
    if "new" in ref:
        return renamed(NEW[ref["new"]], ref["as"])
    f, n, k = ref["class_at"]
    assert n == 5906 and not f.startswith("data/corpus/") and DATA not in (ROOT / f).parents
    return renamed(words_of(f)[k], ref["as"])


def start_string(w):
    if "after" in w["start"]:
        prev = BY_NAME[w["start"]["after"]]
        assert WALKS.index(prev) < WALKS.index(w)
        return taken_string(prev["taken"][-1][1])
    return taken_string(w["start"])


@functools.lru_cache(maxsize=None)
def census(s):
    best = None
    for t in (s, s[::-1]):
        got = G.main_path_of(t)
        if got:
            m = sum(int(x) for x in TOKEN.findall(got[0]) if not x.startswith("["))
            if best is None or m < best:
                best = m
    return best


@functools.lru_cache(maxsize=None)
def stored_5906():
    """The classes of 5,906 letters in every other file of data/ (`SS.texts(p, DATA)`: lines of data/corpus gathered
    from data/plateau_walk do not count)."""
    out = set()
    for p in sorted((ROOT / "data").rglob("*")):
        if p.is_file() and DATA not in p.parents:
            for t in SS.texts(p, DATA):
                out.update(w for w in WORD.findall(t) if len(set(w)) == 7)
    return frozenset(N.canon(w) for w in out if N.is_superpermutation(w, 7))


def test_the_new_strings_are_new_superpermutations_of_5906():
    assert NEW == sorted(set(NEW)) and len(NEW) == SUMMARY["new"] == 2346
    for w in NEW:
        assert len(w) == 5906 and N.canon(w) == w and N.is_superpermutation(w, 7)
    assert not NEW_SET & stored_5906()


def test_the_census_reads_the_new_strings_as_the_summary_says():
    got = collections.Counter(census(w) for w in NEW)
    assert {str(k): v for k, v in sorted(got.items())} == SUMMARY["new_census_M"]
    assert min(got) == 660 and max(got) == 715 and got[715] == 30


def test_every_walk_draws_its_regions_from_its_seed():
    for w in WALKS:
        rng = random.Random(w["seed"])
        for r in w["regions"]:
            assert (r[0], r[1]) == (rng.choice(CYCLES), rng.randrange(10 ** 9)), w["walk"]


def test_sideways_steps_come_only_after_a_none_and_are_the_strings_taken():
    for w in WALKS:
        assert w["steps_asked"] == len(w["regions"]) and (w["card"], w["seconds"]) == ("kmtotalizer", 120.0)
        for r in w["regions"]:
            assert r[2] in ("none", "side") and r[3] in ("found", "none", "time")
            assert (r[2] == "side") == (r[3] == "found")
        assert [t[0] for t in w["taken"]] == [i for i, r in enumerate(w["regions"]) if r[2] == "side"]


def test_every_string_taken_is_a_superpermutation_of_5906_within_the_window():
    used = set()
    for w in WALKS:
        met = {start_string(w)}
        for i, ref in w["taken"]:
            s = taken_string(ref)
            assert len(s) == 5906 and N.is_superpermutation(s, 7) and s not in met, (w["walk"], i)
            met.add(s)
            if "new" in ref:
                used.add(ref["new"])
            else:
                assert N.canon(s) not in NEW_SET
    assert used == set(range(len(NEW)))


def test_every_walk_starts_where_it_says():
    for w in WALKS:
        s0 = start_string(w)
        route = PW.settle(s0)
        assert R.string_of(route) == s0 and len(s0) == 5906
        x = PW.counts(route)["X"]
        assert x == w["start_X"] and (w["loops"] is None or x <= w["loops"]), w["walk"]
    groups = collections.defaultdict(list)
    for w in WALKS:
        groups[w["group"]].append(w)
    tops = [census(start_string(w)) for w in groups["m715_r40"] + groups["m715_r60"]]
    assert tops == [715] * 4 and sorted({census(start_string(w)) for w in groups["m710"]}) == [710]
    assert sorted(census(start_string(w)) for w in groups["lower"]) == list(range(650, 710, 5))
    assert [w["start"]["after"] for w in groups["lower2"]] == [w["walk"] for w in groups["lower"]]
    egan = {N.canon(w) for w in words_of("data/known/egan_7_5906_all83.txt")}
    assert N.canon(start_string(groups["egan"][0])) in egan


def outside_kept(route: list, free: set, s: str) -> bool:
    """Every piece of the route outside the region is in the new string letter for letter."""
    return all(R.string_of(piece) in s for piece in R.pieces(route, free) if R.one_cycle(piece[0]) not in free)


@pytest.mark.parametrize("name", ["walkA", "walkW3", "w710_0", "w710_27", "wlow_0", "wlow2_11"])
def test_each_sideways_step_keeps_the_rest_of_the_string_and_the_window(name):
    """Walk by walk, for a sample of walks: each string taken is settled, has 5,906 letters and loops within the window,
    and differs from the walk's string before it only inside the step's region."""
    w = BY_NAME[name]
    cur = PW.settle(start_string(w))
    for i, ref in w["taken"]:
        s = taken_string(ref)
        route = PW.settle(s)
        c = PW.counts(route)
        assert R.string_of(route) == s and c["L"] == 5906 and (w["loops"] is None or c["X"] <= w["loops"])
        r = w["regions"][i]
        free = LS.region_of(r[0], w["size"], NB, r[1])
        assert outside_kept(cur, free, s), (name, i)
        cur = route


def test_the_summary_counts_the_walks():
    groups = {}
    first = {}
    for w in WALKS:
        g = groups.setdefault(w["group"], dict(walks=0, regions=0, status=collections.Counter(), side=0, taken=set(),
                                               new=0, new_M=collections.Counter()))
        g["walks"] += 1
        g["regions"] += len(w["regions"])
        g["status"].update(r[2] for r in w["regions"])
        g["side"] += len(w["taken"])
        for i, ref in w["taken"]:
            key = ("new", ref["new"]) if "new" in ref else ("stored", tuple(ref["class_at"]))
            g["taken"].add(key)
            if "new" in ref and ref["new"] not in first:
                first[ref["new"]] = w["group"]
                g["new"] += 1
                g["new_M"][census(NEW[ref["new"]])] += 1
    assert list(groups) == list(SUMMARY["groups"])
    for name, g in groups.items():
        want = SUMMARY["groups"][name]
        assert (g["walks"], g["regions"], g["side"], len(g["taken"]), g["new"]) == (
            want["walks"], want["regions"], want["side"], want["taken"], want["new"]), name
        assert dict(g["status"]) == want["status"]
        assert {str(k): v for k, v in sorted(g["new_M"].items())} == want["new_M"]
    assert SUMMARY["walks"] == len(WALKS) == 57 and SUMMARY["regions"] == 18852
    assert SUMMARY["status"] == {"none": 14814, "side": 4038}
    distinct = {("new", r["new"]) if "new" in r else ("stored", tuple(r["class_at"]))
                for w in WALKS for _, r in w["taken"]}
    assert SUMMARY["distinct_taken"] == len(distinct) == 2861


def heavy_string(x):
    f, n, k = x["class_at"]
    assert n == 5906 and not f.startswith("data/corpus/")
    return renamed(words_of(f)[k], x["as"])


def test_the_heavy_joins_and_their_regions():
    """Each set's strings: census M 715 (2) or 710 (28), 18 heavy joins each (16 of three letters, 2 of four); every row
    names a heavy join (or a pair, one of four letters) of its string, with the region size the tool grows there."""
    counts = {}
    for name, (n, m, joins) in {"m715": (2, 715, 138), "m710": (28, 710, 137), "m715_pairs": (2, 715, 138)}.items():
        st = HEAVY[name]
        strings = [heavy_string(x) for x in st["strings"]]
        assert len(strings) == n
        routes = []
        for s in strings:
            assert len(s) == 5906 and N.is_superpermutation(s, 7) and census(s) == m
            route = R.route_of(s, 7)
            js = HJ.joins_of(route)
            heavy = [j for j in js if not j[2]]
            assert len(js) == joins and sorted(j[1] for j in heavy) == [3] * 16 + [4] * 2
            routes.append((route, {j[0]: j for j in heavy}))
        for r in st["rows"]:
            route, heavy = routes[r["index"]]
            steps = r["steps"] if "steps" in r else [r["step"]]
            assert all(t in heavy for t in steps) and r["status"] in ("none", "time")
            if "steps" in r:
                assert r["weights"] == [heavy[t][1] for t in steps] and 4 in r["weights"]
            else:
                assert r["weight"] == heavy[steps[0]][1] and r["ordinary"] is False
            assert len(HJ.region_around(route, steps, r["size"], r["seed"], r["index"], NB)) == r["free"]
        c = collections.Counter((r["size"], r["status"]) for r in st["rows"])
        counts[name] = dict(strings=n, regions=len(st["rows"]),
                            by_size_status={f"{a}:{b}": v for (a, b), v in sorted(c.items())})
    assert counts == SUMMARY["heavy_joins"]


def test_two_regions_around_heavy_joins_hold_no_shorter_string():
    st = HEAVY["m715"]
    rows = [r for r in st["rows"] if r["size"] == 20 and r["status"] == "none"][:2]
    for r in rows:
        s = heavy_string(st["strings"][r["index"]])
        route = R.route_of(s, 7)
        free = HJ.region_around(route, [r["step"]], 20, r["seed"], r["index"], NB)
        status, t, _ = HJ.solve(route, free, 300.0)
        assert status == "none" and t is None
