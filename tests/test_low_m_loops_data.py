"""Data of issue 328 (docs/low_m_loops.md): one loop more or one fewer at the same length on the low-M side, from the
stored strings of 5,906 at M 100 to 190 (Egan's kind) and from a few of 5,907 at the left end.

`sweeps.jsonl.xz` holds every sweep (`loop_wall.py sweep`), one line each: its start by place in main's data (or by
number in `new_strings.txt.xz`), the settings, and every region with its answer and the string found.
`walks.jsonl.xz` holds every walk (`loop_wall.py shed`) the same way, `sideways_tests.jsonl.xz` three short price
walks with sideways steps, and `low_m_summary.json` the counts.  M is read by pure loops: a 2-cycle that takes all
six of its two-letter steps, in the order of first visits, is a pure loop, and M = 720 - 5 x pure loops.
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

import numpy as np
import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "low_m_loops"
for sub in ("price_walk", "region_walk", "region_control"):
    sys.path.insert(0, str(ROOT / "experiments" / sub))

import lagrange_sweep as LS  # noqa: E402
import loop_wall as LW  # noqa: E402
import price_walk as PW  # noqa: E402
import region as R  # noqa: E402
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402

SUMMARY = json.loads((DATA / "low_m_summary.json").read_text())
SWEEPS = [json.loads(x) for x in lzma.open(DATA / "sweeps.jsonl.xz", "rt")]
WALKS = [json.loads(x) for x in lzma.open(DATA / "walks.jsonl.xz", "rt")]
SIDE = [json.loads(x) for x in lzma.open(DATA / "sideways_tests.jsonl.xz", "rt")]
NEW = lzma.open(DATA / "new_strings.txt.xz", "rt").read().split()
NEW_SET = frozenset(NEW)
NB = R.neighbours(7)
CYCLES = sorted(NB)
RUN = re.compile(r"(?<![0-9])[1-7]{5905,5914}(?![0-9])")
BY_NAME = {w["walk"]: w for w in WALKS}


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


@functools.lru_cache(maxsize=None)
def string_of_ref(ref_json):
    ref = json.loads(ref_json)
    if "new" in ref:
        return renamed(NEW[ref["new"]], ref["as"])
    f, n, k = ref["class_at"]
    assert not f.startswith("data/corpus/") and DATA not in (ROOT / f).parents
    return renamed(words_of(f, n)[k], ref["as"])


def string_of(ref):
    return string_of_ref(json.dumps(ref, sort_keys=True))


@functools.lru_cache(maxsize=None)
def settled(s):
    """The settled route of a string, which must give the string back (the tools take settled strings only)."""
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


def invariant(w):
    """A fingerprint that renaming and reversal keep: the length and the gaps between the windows of seven different
    letters, in order (the smaller of the two readings)."""
    a = np.frombuffer(w.encode(), dtype=np.uint8).astype(np.int64) - 49
    win = np.lib.stride_tricks.sliding_window_view(a, 7)
    mask = np.zeros(len(win), dtype=np.int64)
    for i in range(7):
        mask |= 1 << win[:, i]
    g = np.diff(np.nonzero(mask == 127)[0]).astype(np.uint8).tobytes()
    return len(w), min(g, g[::-1])


def outside_kept(route: list, free: set, s: str) -> bool:
    """Every piece of the route outside the region is in the new string letter for letter."""
    return all(R.string_of(piece) in s for piece in R.pieces(route, free) if R.one_cycle(piece[0]) not in free)


def test_the_new_strings_are_new_superpermutations():
    assert NEW == sorted(set(NEW)) and len(NEW) == SUMMARY["new"]
    for w in NEW:
        assert N.canon(w) == w and N.is_superpermutation(w, 7)
    want = {invariant(w) for w in NEW}
    lengths = {len(w) for w in NEW}
    hits = 0
    for p in sorted((ROOT / "data").rglob("*")):
        if p.is_file() and DATA not in p.parents:
            for t in SS.texts(p, DATA):
                for w in RUN.findall(t):
                    if len(w) in lengths and invariant(w) in want:
                        hits += 1
                        assert N.canon(w) not in NEW_SET, p
    assert hits < 100


def test_the_new_strings_by_length_and_M():
    """M by pure loops; a string whose reversal reads another M is counted under LOW/HIGH."""
    got = collections.Counter()
    for w in NEW:
        x, y = pure_loops(w), pure_loops(w[::-1])
        got[f"{len(w)}:{720 - 5 * x}" if x == y else f"{len(w)}:{720 - 5 * max(x, y)}/{720 - 5 * min(x, y)}"] += 1
    assert dict(got) == SUMMARY["new_by_length_and_M"]
    assert dict(collections.Counter(len(w) for w in NEW)) == {int(k): v for k, v in SUMMARY["new_by_length"].items()}


def test_every_sweep_asks_the_regions_it_says():
    """Each sweep asks the regions grown from every `every`-th 1-cycle in order (a stopped one the first of them),
    for a string of at most `target` letters with loops in its window: outside the start's loops, or around them for
    a sweep that asks for a shorter string."""
    for sw in SWEEPS:
        s0 = string_of(sw["start"])
        c0 = PW.counts(settled(s0))
        assert (c0["L"], c0["X"]) == (sw["start_L"], sw["start_X"]), sw["sweep"]
        assert sw["target"] == 5906 or (sw["group"], sw["target"]) == ("m165", 5908), sw["sweep"]
        lo, hi = sw["fewest_loops"], sw["loops"]
        outside = (hi is not None and c0["X"] > hi) or (lo is not None and c0["X"] < lo)
        assert outside or (sw["target"] < c0["L"] and lo == hi == c0["X"]), sw["sweep"]
        cycles = [r[0] for r in sw["regions"]]
        assert cycles == CYCLES[::sw["every"]] or (sw["stopped"] and cycles == CYCLES[::sw["every"]][:len(cycles)])
        assert sw["size"] in (40, 60, 80) and (sw["seconds"], sw["seed"], sw["card"]) == (120.0, 1, "kmtotalizer")
        assert sw["size"] == 80 or sw["group"] == "m165"
        for r in sw["regions"]:
            assert r[1] in ("found", "none", "time") and (r[1] == "found") == (r[7] is not None)


def test_every_string_a_sweep_found_lies_in_its_region_and_window():
    for sw in SWEEPS:
        route = settled(string_of(sw["start"]))
        lo, hi = sw["fewest_loops"], sw["loops"]
        for r in sw["regions"]:
            if r[7] is None:
                continue
            s = string_of(r[7])
            c = PW.counts(settled(s))
            assert N.is_superpermutation(s, 7) and c["L"] <= sw["target"], (sw["sweep"], r[0])
            assert (lo is None or c["X"] >= lo) and (hi is None or c["X"] <= hi), (sw["sweep"], r[0])
            assert outside_kept(route, LS.region_of(r[0], sw["size"], NB, sw["seed"]), s), (sw["sweep"], r[0])


@pytest.mark.parametrize("name", [w["walk"] for w in WALKS])
def test_each_walk_steps_as_loop_wall_does(name):
    """Replays the walk's order of regions from its seed and checks every string it took."""
    w = BY_NAME[name]
    cur = settled(string_of(w["start"]))
    assert {k: PW.counts(cur)[k] for k in w["start_counts"]} == w["start_counts"]
    rng = random.Random(w["seed"])
    rows = iter(w["regions"])
    nrows = len(w["regions"])
    used = 0
    step = 0
    while used < nrows:
        step += 1
        order = list(CYCLES[::w["every"]])
        rng.shuffle(order)
        c = PW.counts(cur)
        taken = None
        for s in range(w["slack"] + 1):
            for cyc in order:
                if used == nrows:
                    assert w["stopped"], name
                    return
                r = next(rows)
                used += 1
                assert r[:4] == [step, "shed", s, cyc], (name, used)
                if r[10] is not None:
                    taken = (r, s)
                    break
                assert r[4] in ("none", "time"), (name, used)
            if taken:
                break
        if taken is None:
            assert used == nrows, name
            return
        r, s = taken
        t = string_of(r[10])
        new = settled(t)
        cn = PW.counts(new)
        assert r[4] == "found" and N.is_superpermutation(t, 7) and cn["L"] <= c["L"] + s, (name, step)
        assert (cn["X"] >= c["X"] + 1) if w["gain"] else (cn["X"] <= c["X"] - 1), (name, step)
        assert outside_kept(cur, LS.region_of(r[3], w["size"], NB, w["seed"]), t), (name, step)
        cur = new
        if w["down"]:
            for cyc in order:
                if used == nrows:
                    assert w["stopped"], name
                    return
                r = next(rows)
                used += 1
                assert r[:4] == [step, "down", 0, cyc], (name, used)
                if r[10] is None:
                    assert r[4] in ("none", "time"), (name, used)
                    continue
                t = string_of(r[10])
                new = settled(t)
                c, cn = PW.counts(cur), PW.counts(new)
                assert r[4] == "found" and N.is_superpermutation(t, 7) and cn["L"] < c["L"], (name, step)
                assert (cn["X"] >= c["X"]) if w["gain"] else (cn["X"] <= c["X"]), (name, step)
                assert outside_kept(cur, LS.region_of(cyc, w["size"], NB, w["seed"]), t), (name, step)
                cur = new
    assert w["stopped"] or step == w["steps_asked"], name


def test_the_sideways_tests_found_nothing():
    for sw in SIDE:
        s0 = string_of(sw["start"])
        assert PW.counts(settled(s0))["X"] == sw["start_X"]
        rng = random.Random(sw["seed"])
        for r in sw["regions"]:
            assert (r[0], r[1]) == (rng.choice(CYCLES), rng.randrange(10 ** 9)) and r[2:4] == ["none", "none"]


def test_every_new_string_was_met_and_every_ref_points_where_it_says():
    used = set()
    refs = [sw["start"] for sw in SWEEPS + WALKS + SIDE]
    refs += [r[7] for sw in SWEEPS for r in sw["regions"] if r[7] is not None]
    refs += [r[10] for w in WALKS for r in w["regions"] if r[10] is not None]
    for ref in refs:
        s = string_of(ref)
        if "new" in ref:
            used.add(ref["new"])
        else:
            assert N.canon(s) not in NEW_SET and len(s) == ref["class_at"][1]
    assert used == set(range(len(NEW)))


def test_the_summary_counts_the_runs():
    groups = {}
    for sw in SWEEPS:
        g = groups.setdefault(sw["group"], dict(sweeps=0, regions=0, status=collections.Counter()))
        g["sweeps"] += 1
        g["regions"] += len(sw["regions"])
        g["status"].update(r[1] for r in sw["regions"])
    for g in groups.values():
        g["status"] = dict(sorted(g["status"].items()))
    assert groups == SUMMARY["sweep_groups"]
    assert (SUMMARY["sweeps"], SUMMARY["sweep_regions"]) == (len(SWEEPS), sum(len(s["regions"]) for s in SWEEPS))
    ws = {}
    for w in WALKS:
        status = dict(sorted(collections.Counter(r[4] for r in w["regions"]).items()))
        ws[w["walk"]] = dict(regions=len(w["regions"]), status=status,
                             taken=sum(1 for r in w["regions"] if r[10] is not None),
                             steps=max((r[0] for r in w["regions"]), default=0), stopped=w["stopped"])
    assert ws == SUMMARY["walk_summary"]
    assert (SUMMARY["walks"], SUMMARY["walk_regions"]) == (len(WALKS), sum(len(w["regions"]) for w in WALKS))
    assert (SUMMARY["sideways_tests"], SUMMARY["sideways_regions"]) == (len(SIDE), sum(len(s["regions"]) for s in SIDE))
    refs = [sw["start"] for sw in SWEEPS + WALKS + SIDE]
    refs += [r[7] for sw in SWEEPS for r in sw["regions"] if r[7] is not None]
    refs += [r[10] for w in WALKS for r in w["regions"] if r[10] is not None]
    assert len({N.canon(string_of(ref)) for ref in refs}) == SUMMARY["distinct_strings"]


def test_two_regions_of_a_sweep_hold_no_such_string():
    """Two of the quickest "none" regions asked again (300 s each)."""
    rows = sorted((r[2], i, j) for i, sw in enumerate(SWEEPS) for j, r in enumerate(sw["regions"]) if r[1] == "none")
    for _, i, j in rows[:2]:
        sw = SWEEPS[i]
        route = settled(string_of(sw["start"]))
        free = LS.region_of(sw["regions"][j][0], sw["size"], NB, sw["seed"])
        status, _, _ = LW.one(route, free, sw["target"], 300.0, sw["fewest_loops"], sw["loops"], sw["card"])
        assert status == "none", (sw["sweep"], j)
