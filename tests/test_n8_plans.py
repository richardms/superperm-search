"""The n = 8 plans and the annealer on whole strings (docs/n8_plans.md)."""
import collections
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("numba")
pytest.importorskip("ortools")                 # price3 takes its list of openings from price2, which imports OR-Tools

ROOT = Path(__file__).resolve().parents[1]
PLANS = ROOT / "experiments" / "n8_plans"
LOGS = ROOT / "experiments" / "tour_anneal" / "results"
for folder in (PLANS, LOGS.parent):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

import sworm  # noqa: E402
import tour  # noqa: E402
import worm  # noqa: E402
from cut import fills, load, walks  # noqa: E402
from pm import Q, balanced, canon, slices, trails  # noqa: E402
from price3 import price3  # noqa: E402

RECORD, ECHOLS = load(PLANS / "pack_sel.json"), load(PLANS / "echols_sel.json")


def windows(s, n):
    return len({s[i:i + n] for i in range(len(s) - n + 1) if len(set(s[i:i + n])) == n})


def log(name):
    with gzip.open(LOGS / "overnight" / name, "rt") as f:
        return [json.loads(line) for line in f]


def test_the_two_stored_plans():
    """Cost, number of closed trails, and the estimate of the letters that join them."""
    for plan, cost, count, estimate in ((RECORD, 64, 16, 27), (ECHOLS, 92, 2, 1)):
        at, val, _ = worm.arrays(plan)
        assert balanced(plan) and Q(plan) == worm.cost(at, val) == cost
        assert len(trails(slices(plan)[1])[0]) == count
        mark = np.zeros(worm.NP, np.int64)
        assert worm.joins_n(at, val, worm.SL, worm.HEAD, np.zeros(worm.NP, np.int32), mark, 1) == estimate


def test_a_plan_becomes_a_complete_string():
    result, s = price3(ECHOLS, 20, 1)
    assert windows(s, 8) == 40320 and len(s) == result["len"] == 46085 + 92 + result["cost"]


def test_the_move_closes_the_plan_again():
    """Every finished move leaves a plan: each row lands on the start of a row, and each loop has at most one.
    Most moves lead back to the old plan, so only the others are looked at."""
    at, val, pre = worm.arrays(RECORD)
    closed, new = 0, []
    for _ in range(20000):
        a, v, p = at.copy(), val.copy(), pre.copy()
        if worm.worm(a, v, p, worm.LP, worm.G, 1.5, 40):
            closed += 1
            if (a != at).any() or (v != val).any():
                new.append(worm.sel_of(a, v))
    assert closed > 1000 and new
    assert all(balanced(plan) and len(plan) == 120 and all(0 <= v <= 6 for _, v in plan.values()) for plan in new)


def test_a_symmetric_search_keeps_the_symmetry():
    """The record's plan is unchanged under a group of order 4, and the search on such plans returns such plans."""
    groups = sworm.load_classes(str(PLANS / "groups.json"))
    moved = lambda h, plan: {canon(tuple(h[c] for c in x)): (tuple(h[c] for c in x), v) for x, v in plan.values() if v}
    rows = lambda plan: {k: x for k, x in plan.items() if x[1]}
    keep = [h for h in sworm.P6 if moved(h, RECORD) == rows(RECORD)]
    assert len(keep) == 4
    g = next(i for i, h in enumerate(groups) if len(h) == 4)
    orb, lp, step, count = sworm.quotient(groups[g])
    at, val = np.full(count, -1, np.int32), np.zeros(count, np.int32)
    pre = np.full(len(step), -1, np.int32)
    sworm.sanneal(at, val, pre, lp, step, orb, worm.LP, worm.SL, worm.HEAD, worm.NP, 1.2, 1.5, 0.4, 20000, 1, 960)
    full_at, full_val = np.full(120, -1, np.int32), np.zeros(120, np.int32)
    sworm.expand(at, val, orb, worm.LP, full_at, full_val)
    plan = worm.sel_of(full_at, full_val)
    assert balanced(plan) and rows(plan) and all(moved(h, plan) == rows(plan) for h in groups[g])


def test_a_cut_has_one_refill():
    row = walks(RECORD)[0]
    unused = {k for k, (_, v) in RECORD.items() if v == 0}
    for start, m in ((0, 4), (3, 6), (9, 8)):
        cut = [row[(start + k) % len(row)] for k in range(m)]
        free = unused | {canon(x) for x, _ in cut}
        after = row[(start + m) % len(row)][0]
        assert fills(cut[0][0], after, free, m, sum(6 - v for _, v in cut)) == [tuple(cut)]


def anneal(n, spec, steps, weight, hot, cold, seed):
    d = tour.setup(n, tour.group(n, spec))
    k = d["k"]
    start = np.zeros(len(d["reps"]), np.int64)
    s = tour.anneal(d["succ"], d["volt"], d["mul"], d["order"], k, d["W"], weight, weight, hot * k ** .5, cold * k ** .5,
                    steps, seed, start, 30)[1]
    return d, s


def test_the_annealer_finds_the_shortest_string_at_five_symbols():
    strings = [tour.join(*anneal(5, "1", 300_000, 1.6, .8, .2, seed)) for seed in range(6)]
    assert min(len(s) for s in strings) == 153
    assert all(windows(s, 5) == 120 for s in strings)


def test_a_symmetric_state_is_a_set_of_tours_and_joins_to_a_string():
    strings = []
    for seed in range(4):
        d, s = anneal(6, "3", 200_000, 1.6, 1.5, .4, seed)
        assert d["k"] == 3 and len(set(d["succ"][np.arange(len(s)), s].tolist())) == len(s)
        strings.append(tour.join(d, s))        # None if more than eight tours are left
    assert any(strings) and all(windows(x, 6) == 720 for x in strings if x)


def test_the_stored_logs_say_what_the_note_says():
    for name, runs, joins, shortest in (("n8_plans.jsonl.gz", 8891, 76, 46174), ("n8_plans2.jsonl.gz", 19849, 96, 46174)):
        kinds = collections.defaultdict(list)
        for r in log(name):
            kinds[r["kind"]].append(r)
        assert len(kinds["run"]) == runs and len(kinds["plan"]) == joins
        assert min(r["len"] for r in kinds["plan"]) == shortest and all(r["ok"] for r in kinds["plan"])
    strings = [r["string"] for r in log("n7_tours.jsonl.gz") if r["string"]]
    assert collections.Counter(map(len, strings)) == {5908: 35, 5909: 6, 5910: 6}
    assert all(windows(s, 7) == 5040 for s in strings)
