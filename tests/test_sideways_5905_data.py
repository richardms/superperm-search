"""Data of issue 327 (docs/sideways_5905.md): price walks at the true length with sideways steps, from two published
strings of 5,905 and from twelve of the record side's new strings of 5,906 (`data/record_glue`).

`walks.jsonl.xz` holds every walk, one line each: its start and every string it took, by place in main's data (or by
number in `new_strings.txt.xz`) with the renaming that gives the walk's own string, and every region asked as
[1-cycle, region seed, answer to "a shorter string?", answer to "another string of the same length?" (none when the
first answer was not "none"), seconds, seconds of the second question, solver, solver of the second, nodes, budget,
joins, joins of the second].  `sideways_summary.json` holds the counts.  M is read by pure loops: a 2-cycle that
takes all six of its two-letter steps, in the order of first visits, is a pure loop, and M = 720 - 5 x pure loops.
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
DATA = ROOT / "data" / "sideways_5905"
for sub in ("price_walk", "region_walk", "region_control"):
    sys.path.insert(0, str(ROOT / "experiments" / sub))

import lagrange_sweep as LS  # noqa: E402
import price_walk as PW  # noqa: E402
import region as R  # noqa: E402
import region_novel as N  # noqa: E402
import region_relink as RL  # noqa: E402
import stored_strings as SS  # noqa: E402

SUMMARY = json.loads((DATA / "sideways_summary.json").read_text())
WALKS = [json.loads(x) for x in lzma.open(DATA / "walks.jsonl.xz", "rt")]
NEW = lzma.open(DATA / "new_strings.txt.xz", "rt").read().split()
NB = R.neighbours(7)
CYCLES = sorted(NB)
WORD = re.compile(r"(?<![0-9])[1-7]{5906}(?![0-9])")
BY_NAME = {w["walk"]: w for w in WALKS}
RECORD_M = [325, 330, 335, 340, 345, 355, 365, 370, 380, 390, 400, 415]


@functools.lru_cache(maxsize=None)
def words_of(f, n):
    """The words of exactly n digits 1 to 7 in the texts of a data file, in order."""
    pat = re.compile(r"(?<![0-9])[1-7]{%d}(?![0-9])" % n)
    return tuple(w for t in SS.texts(ROOT / f) for w in pat.findall(t))


def renamed(base, how):
    """The string `how` = [map, rev] makes of a word: reversed if rev, symbol c renamed map[c - 1]."""
    m, rev = how
    t = base[::-1] if rev else base
    return t.translate(str.maketrans("1234567", m))


def string_of(ref):
    if "new" in ref:
        return renamed(NEW[ref["new"]], ref["as"])
    f, n, k = ref["class_at"]
    assert not f.startswith("data/corpus/") and DATA not in (ROOT / f).parents
    return renamed(words_of(f, n)[k], ref["as"])


@functools.lru_cache(maxsize=None)
def settled(s):
    """The settled route of a string, which must give the string back (the walks take settled strings only)."""
    route = PW.settle(s)
    assert R.string_of(route) == s
    return route


def pure_loops(w):
    """2-cycles that take all six of their two-letter steps, in the order of first visits of the permutations."""
    first, seen = [], set()
    for i in range(len(w) - 6):
        p = w[i:i + 7]
        if len(set(p)) == 7 and p not in seen:
            seen.add(p)
            first.append((i, p))
    steps = collections.Counter()
    for (i, p), (j, q) in zip(first, first[1:]):
        if j - i == 2 and q[5] == p[1] and q[6] == p[0]:
            rest = p[1:]
            k = rest.index(min(rest))
            steps[p[0] + rest[k:] + rest[:k]] += 1
    return sum(1 for v in steps.values() if v == 6)


def outside_kept(route: list, free: set, s: str) -> bool:
    """Every piece of the route outside the region is in the new string letter for letter."""
    return all(R.string_of(piece) in s for piece in R.pieces(route, free) if R.one_cycle(piece[0]) not in free)


@functools.lru_cache(maxsize=None)
def stored_5906():
    """The classes of 5,906 letters in every other file of data/ (`SS.texts(p, DATA)`: lines of data/corpus gathered
    from data/sideways_5905 do not count)."""
    out = set()
    for p in sorted((ROOT / "data").rglob("*")):
        if p.is_file() and DATA not in p.parents:
            for t in SS.texts(p, DATA):
                out.update(w for w in WORD.findall(t) if len(set(w)) == 7)
    return frozenset(N.canon(w) for w in out if N.is_superpermutation(w, 7))


@functools.lru_cache(maxsize=None)
def published():
    return frozenset(N.canon(s) for s in RL.published())


def steps_of(w):
    """(index of the region, string before the step, string taken) for every step the walk took."""
    out, cur = [], string_of(w["start"])
    for i, ref in w["taken"]:
        s = string_of(ref)
        out.append((i, cur, s))
        cur = s
    return out


def test_the_new_strings_are_new_superpermutations_of_5906():
    assert NEW == sorted(set(NEW)) and len(NEW) == SUMMARY["new"] == 18
    for w in NEW:
        assert len(w) == 5906 and N.canon(w) == w and N.is_superpermutation(w, 7)
    assert not set(NEW) & stored_5906()


def test_the_new_strings_by_m():
    got = collections.Counter()
    for w in NEW:
        x = pure_loops(w)
        assert pure_loops(w[::-1]) == x
        got[720 - 5 * x] += 1
    assert {str(k): v for k, v in sorted(got.items())} == SUMMARY["new_M"] == {
        "400": 3, "405": 7, "410": 4, "415": 2, "420": 2}


def test_every_walk_draws_its_regions_from_its_seed():
    for w in WALKS:
        rng = random.Random(w["seed"])
        for r in w["regions"]:
            assert (r[0], r[1]) == (rng.choice(CYCLES), rng.randrange(10 ** 9)), w["walk"]


def test_the_answers_fit_together_and_name_the_steps_taken():
    for w in WALKS:
        assert w["steps_asked"] == len(w["regions"]) and (w["card"], w["seconds"]) == ("kmtotalizer", 120.0)
        for r in w["regions"]:
            assert r[2] in ("found", "none", "side", "time")
            if r[2] in ("found", "time"):
                assert r[3] is None and r[5] is None
            else:
                assert r[3] in ("found", "none", "time") and (r[2] == "side") == (r[3] == "found")
        assert [t[0] for t in w["taken"]] == [i for i, r in enumerate(w["regions"]) if r[2] in ("side", "found")]


def test_every_walk_starts_where_it_says():
    assert [w["walk"] for w in WALKS] == ["published_0", "published_49"] + [f"record_M{m}" for m in RECORD_M]
    for w in WALKS:
        s0 = string_of(w["start"])
        route = settled(s0)
        assert len(s0) == w["start_L"] and PW.counts(route)["X"] == w["start_X"], w["walk"]
        if w["group"] == "published":
            k = int(w["walk"].split("_")[1])
            assert len(s0) == 5905 and N.canon(s0) == N.canon(RL.published()[k]) and w["size"] in (80, 120)
        else:
            assert w["group"] == "record_side" and len(s0) == 5906 and w["size"] == 80
            assert w["start"]["class_at"][0].startswith("data/record_glue/")
            assert 720 - 5 * pure_loops(s0) == int(w["walk"].split("_M")[1])


def test_every_string_taken_is_shorter_or_another_of_the_same_length():
    used = set()
    for w in WALKS:
        met = {string_of(w["start"])}
        for i, before, s in steps_of(w):
            down = w["regions"][i][2] == "found"
            assert len(s) == len(before) - down and N.is_superpermutation(s, 7) and s not in met, (w["walk"], i)
            settled(s)
            met.add(s)
        for i, ref in w["taken"]:
            s = string_of(ref)
            if len(s) == 5905:
                assert N.canon(s) in published() and "class_at" in ref
            if "new" in ref:
                used.add(ref["new"])
            else:
                assert N.canon(s) not in set(NEW)
    assert used == set(range(len(NEW)))


def test_each_step_changes_the_string_only_inside_its_region():
    for w in WALKS:
        for i, before, s in steps_of(w):
            r = w["regions"][i]
            free = LS.region_of(r[0], w["size"], NB, r[1])
            assert outside_kept(settled(before), free, s), (w["walk"], i)


def test_the_summary_counts_the_walks():
    status = collections.Counter(f"{r[2]}/{r[3]}" for w in WALKS for r in w["regions"])
    assert SUMMARY["walks"] == len(WALKS) == 14 and SUMMARY["regions"] == 2400
    assert SUMMARY["status"] == dict(sorted(status.items())) == {
        "found/None": 3, "none/none": 2033, "none/time": 16, "side/found": 345, "time/None": 3}
    for name, g in SUMMARY["groups"].items():
        ws = [w for w in WALKS if w["group"] == name]
        st = collections.Counter(f"{r[2]}/{r[3]}" for w in ws for r in w["regions"])
        assert (g["walks"], g["regions"], g["taken"], g["status"]) == (
            len(ws), sum(len(w["regions"]) for w in ws), sum(len(w["taken"]) for w in ws), dict(sorted(st.items())))
    distinct = collections.defaultdict(set)
    for w in WALKS:
        took = collections.Counter()
        for i, before, s in steps_of(w):
            took[str(len(s))] += 1
            distinct[len(s)].add(N.canon(s))
        want = SUMMARY["per_walk"][w["walk"]]
        assert want["taken"] == dict(sorted(took.items()))
        assert want["down_at_step"] == [i + 1 for i, r in enumerate(w["regions"]) if r[2] == "found"]
    assert len(distinct[5905]) == SUMMARY["distinct_5905"] == SUMMARY["distinct_5905_published"] == 52
    assert distinct[5905] <= published()
    assert len(distinct[5906]) == SUMMARY["distinct_5906"] == 260
    assert len(distinct[5906] - set(NEW)) == SUMMARY["distinct_5906_stored"] == 242
    assert sum(SUMMARY["distinct_5906_stored_by_file"].values()) == 242
    assert [SUMMARY["per_walk"][f"record_M{m}"]["down_at_step"] for m in (390, 400, 415)] == [[47], [55], [21]]
    stood = set()
    for w in WALKS:
        cur, taken = string_of(w["start"]), dict((i, ref) for i, ref in w["taken"])
        for i in range(len(w["regions"])):
            stood.add(cur)
            if i in taken:
                cur = string_of(taken[i])
    around = collections.Counter(len(c) for c in {N.canon(s) for s in stood})
    assert (around[5905], around[5906]) == (SUMMARY["around_5905"], SUMMARY["around_5906"]) == (52, 271)


def string_before(w, i):
    """The walk's string when it asked region i."""
    cur = string_of(w["start"])
    for j, ref in w["taken"]:
        if j >= i:
            break
        cur = string_of(ref)
    return cur


def test_two_quick_regions_of_published_strings_hold_no_5904():
    w = BY_NAME["published_49"]
    quick = sorted((r[4], i) for i, r in enumerate(w["regions"]) if r[2] == "none" and r[3] == "none")[:2]
    assert len(quick) == 2
    for _, i in quick:
        s = string_before(w, i)
        assert len(s) == 5905 and N.canon(s) in published()
        r = w["regions"][i]
        free = LS.region_of(r[0], w["size"], NB, r[1])
        status, new, _ = PW.resolve(settled(s), free, 1, 0, 300.0, card="kmtotalizer")
        assert status == "none" and new is None
