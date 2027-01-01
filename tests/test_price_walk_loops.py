"""Tests of the caps on the loops of the price walk (issue 257: `price_walk.py --loops [LO:]HI`,
`resolve(..., loops=HI, fewest=LO)`)."""
from __future__ import annotations

import collections
import itertools
import json
import random
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "price_walk"))
sys.path.insert(0, str(ROOT / "experiments" / "region_walk"))
sys.path.insert(0, str(ROOT / "experiments" / "region_control"))

import price_walk as PW  # noqa: E402
import region as R  # noqa: E402
import region_novel as N  # noqa: E402


def every_order(route, free, maxw=4):
    """Every order of the region's nodes with joins of at most maxw letters between them: the route it makes and the
    settled route of the string it spells (exhaustive: for regions of a few nodes only)."""
    nodes = R.pieces(route, free)
    n = len(route[0])
    out = []
    for order in itertools.permutations(range(len(nodes))):
        if all(R.weight(nodes[a][-1], nodes[b][0]) <= maxw for a, b in zip(order, order[1:])):
            tour = [p for i in order for p in nodes[i]]
            out.append((tour, PW.settle(R.string_of(tour), n)))
    return out


def test_loops_agree_with_every_order_at_four_symbols():
    """At four symbols every order of a small region's nodes can be tried: with `loops`, `resolve` finds a route
    exactly when one of them costs less at the changed price and has at most that many loops both as it is and
    settled, and a route it finds is settled, costs less and keeps the loops."""
    nb = R.neighbours(4)
    checked = collections.Counter()
    for seed in range(1, 31):
        rng = random.Random(seed)
        route = R.route_of(R.greedy(4, rng), 4)
        if seed % 2:  # a worse route: a block of it shuffled, so that the regions hold shorter routes
            i = rng.randrange(len(route) - 6)
            block = route[i:i + 6]
            rng.shuffle(block)
            route = route[:i] + block + route[i + 6:]
        for _ in range(4):
            free = R.region_around(rng.choice(sorted(nb)), rng.choice([1, 2]), nb, rng)
            if len(R.pieces(route, free)) > 7:
                continue
            orders = every_order(route, free)
            for d, mu in ((1, 0), (1, -1), (3, -2), (2, 1)):
                below = PW.cost_of(route, d, mu)
                xs = [max(PW.counts(t)["X"], PW.counts(x)["X"]) for t, x in orders
                      if PW.cost_of(t, d, mu) < below and PW.cost_of(x, d, mu) < below]
                for loops in [None] + ([min(xs), min(xs) - 1] if xs else [PW.counts(route)["X"]]):
                    status, new, info = PW.resolve(route, free, d, mu, 60, loops=loops)
                    want = any(loops is None or v <= loops for v in xs)
                    assert status == ("found" if want else "none"), (seed, sorted(free), d, mu, loops, info)
                    if new is not None:
                        assert sorted(new) == sorted(route) and new == PW.settle(R.string_of(new), 4)
                        assert PW.cost_of(new, d, mu) < PW.cost_of(route, d, mu)
                        assert loops is None or PW.counts(new)["X"] <= loops
                    checked[(status, loops is not None, info.get("by"))] += 1
                lows = [min(PW.counts(t)["X"], PW.counts(x)["X"]) for t, x in orders
                        if PW.cost_of(t, d, mu) < below and PW.cost_of(x, d, mu) < below]
                for fewest in ([max(lows), max(lows) + 1] if lows else [PW.counts(route)["X"]]):
                    status, new, info = PW.resolve(route, free, d, mu, 60, fewest=fewest)
                    want = any(v >= fewest for v in lows)
                    assert status == ("found" if want else "none"), (seed, sorted(free), d, mu, fewest, info)
                    if new is not None:
                        assert PW.cost_of(new, d, mu) < PW.cost_of(route, d, mu) and PW.counts(new)["X"] >= fewest
                    checked[(status, "fewest", info.get("by"))] += 1
    # both answers with each cap on the loops, and their clauses at work in SAT
    assert checked[("found", True, "sat")] >= 5 and checked[("none", True, "sat")] >= 5, checked
    assert checked[("found", "fewest", "sat")] >= 5 and checked[("none", "fewest", "sat")] >= 5, checked


def test_loops_and_cap_together():
    """Both caps at once, at the true length: a route is found exactly when an order of the region's nodes keeps
    both (as it is and settled), and a route found keeps both."""
    nb = R.neighbours(4)
    seen = collections.Counter()
    for seed in range(1, 31):
        rng = random.Random(100 + seed)
        route = R.route_of(R.greedy(4, rng), 4)
        i = rng.randrange(len(route) - 6)
        block = route[i:i + 6]
        rng.shuffle(block)
        route = route[:i] + block + route[i + 6:]
        for _ in range(4):
            free = R.region_around(rng.choice(sorted(nb)), rng.choice([1, 2]), nb, rng)
            if len(R.pieces(route, free)) > 7:
                continue
            below = PW.cost_of(route, 1, 0)
            ok = []
            for t, x in every_order(route, free):
                if PW.cost_of(t, 1, 0) < below and PW.cost_of(x, 1, 0) < below:
                    ct, cx = PW.counts(t), PW.counts(x)
                    ok.append((max(ct["X"], cx["X"]), max(ct["Y"], cx["Y"])))
            xs = sorted({v for v, _ in ok})[:2] or [PW.counts(route)["X"]]
            ys = sorted({y for _, y in ok})[:2] or [PW.counts(route)["Y"]]
            for loops, cap in itertools.product(xs, ys):
                status, new, info = PW.resolve(route, free, 1, 0, 60, cap=cap, loops=loops)
                want = any(v <= loops and y <= cap for v, y in ok)
                assert status == ("found" if want else "none"), (seed, sorted(free), loops, cap, info)
                if new is not None:
                    c = PW.counts(new)
                    assert c["X"] <= loops and c["Y"] <= cap
                seen[status] += 1
    assert seen["found"] >= 3 and seen["none"] >= 3, seen


def test_walk_with_loops_keeps_them(tmp_path):
    """Short walks at seven symbols from a published string of 5,905, with D 3, MU -2 (a loop given up pays up to two
    letters more) and `loops` 'start', and with a window of loops: the first line holds the caps and every string
    taken keeps them; a start outside the caps is refused."""
    for loops, hi, lo in (("start", 64, None), ("60:start", 64, 60)):
        out = tmp_path / "w.jsonl"
        PW.walk("published:0", 3, -2, 30, 30, 3, 5, str(out), card="kmtotalizer", loops=loops)
        rows = [json.loads(x) for x in out.read_text().splitlines()]
        head = rows[0]
        assert head["loops"] == hi and head.get("fewest_loops") == lo and head["X"] == 64 and head["L"] == 5905
        for r in rows[1:]:
            assert r["status"] in ("found", "none", "time")
            if r["status"] == "found":
                assert (lo or 0) <= r["X"] <= hi
                assert PW.counts(PW.settle(r["string"]))["X"] == r["X"]
    for loops in ("10", "65:70"):
        with pytest.raises(ValueError):
            PW.walk("published:0", 1, 0, 30, 30, 1, 5, str(tmp_path / "x.jsonl"), loops=loops)


def test_loop_wall_agrees_with_every_order_at_four_symbols():
    """`loop_wall.one` (issue 257): a string of at most TARGET letters whose loops lie in a window that leaves the
    start's own out is found exactly when an order of the region's nodes gives one, as it is and settled; a window
    that holds the start's own loops is refused."""
    import loop_wall as LW

    nb = R.neighbours(4)
    seen = collections.Counter()
    for seed in range(1, 31):
        rng = random.Random(200 + seed)
        route = R.route_of(R.greedy(4, rng), 4)
        if seed % 2:
            i = rng.randrange(len(route) - 6)
            block = route[i:i + 6]
            rng.shuffle(block)
            route = route[:i] + block + route[i + 6:]
        x0, l0 = PW.counts(route)["X"], PW.cost_of(route, 1, 0)
        for _ in range(4):
            free = R.region_around(rng.choice(sorted(nb)), rng.choice([1, 2]), nb, rng)
            if len(R.pieces(route, free)) > 7:
                continue
            orders = [(t, x, PW.counts(t)["X"], PW.counts(x)["X"]) for t, x in every_order(route, free)]
            for lo, hi in ((None, x0 - 1), (x0 + 1, None)):
                def inside(v):
                    return (lo is None or v >= lo) and (hi is None or v <= hi)
                for target in (l0 - 1, l0, l0 + 1, l0 + 3):
                    want = any(PW.cost_of(t, 1, 0) <= target and PW.cost_of(x, 1, 0) <= target and inside(vt)
                               and inside(vx) for t, x, vt, vx in orders)
                    status, new, info = LW.one(route, free, target, 60, lo, hi)
                    assert status == ("found" if want else "none"), (seed, sorted(free), lo, hi, target, info)
                    if new is not None:
                        assert sorted(new) == sorted(route) and PW.cost_of(new, 1, 0) <= target
                        assert inside(PW.counts(new)["X"])
                    seen[(status, lo is None)] += 1
    assert min(seen[("found", True)], seen[("found", False)], seen[("none", True)], seen[("none", False)]) >= 3, seen
    with pytest.raises(ValueError):
        LW.one(route, free, l0, 60, None, x0)
    assert LW.window("60") == (None, 60) and LW.window("24:60") == (24, 60) and LW.window("24:") == (24, None)


def test_loop_wall_takes_a_start_inside_its_window_when_the_target_is_shorter():
    """`loop_wall.one` (issue 261): a start whose own loops lie inside the window may ask for a shorter string, which
    is found exactly when an order of the region's nodes gives one with its loops in the window; at the start's own
    length or more that window is still refused."""
    import loop_wall as LW

    nb = R.neighbours(4)
    seen = collections.Counter()
    for seed in range(1, 41):
        rng = random.Random(300 + seed)
        route = R.route_of(R.greedy(4, rng), 4)
        if seed % 2:
            i = rng.randrange(len(route) - 6)
            block = route[i:i + 6]
            rng.shuffle(block)
            route = route[:i] + block + route[i + 6:]
        x0, l0 = PW.counts(route)["X"], PW.cost_of(route, 1, 0)
        for _ in range(4):
            free = R.region_around(rng.choice(sorted(nb)), rng.choice([1, 2]), nb, rng)
            if len(R.pieces(route, free)) > 7:
                continue
            orders = [(t, x, PW.counts(t)["X"], PW.counts(x)["X"]) for t, x in every_order(route, free)]
            for lo, hi in ((x0, x0), (None, x0), (x0, None), (None, None)):
                def inside(v):
                    return (lo is None or v >= lo) and (hi is None or v <= hi)
                for target in (l0 - 1, l0 - 2):
                    want = any(PW.cost_of(t, 1, 0) <= target and PW.cost_of(x, 1, 0) <= target and inside(vt)
                               and inside(vx) for t, x, vt, vx in orders)
                    status, new, info = LW.one(route, free, target, 60, lo, hi)
                    assert status == ("found" if want else "none"), (seed, sorted(free), lo, hi, target, info)
                    if new is not None:
                        assert sorted(new) == sorted(route) and PW.cost_of(new, 1, 0) <= target
                        assert inside(PW.counts(new)["X"])
                    seen[status] += 1
                with pytest.raises(ValueError):
                    LW.one(route, free, l0, 60, lo, hi)
    assert min(seen["found"], seen["none"]) >= 3, seen


def shed_walk(tmp_path, gain):
    """`loop_wall.py shed` from a published string of 5,905: each step taken has at least one loop fewer (with
    `--gain`, more) and at most the slack in letters more; the pass at the true length after it keeps the loops (at
    most, with `--gain` at least, the new string's) and only shortens."""
    import loop_wall as LW

    out = tmp_path / "shed.jsonl"
    LW.main(["shed", "published:0", "60", "30", str(out), "--slack", "2", "--steps", "2", "--every", "80", "--down",
             "--card", "kmtotalizer"] + (["--gain"] if gain else []))
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    head = rows[0]
    assert head["mode"] == "shed" and head["X"] == 64 and head["L"] == 5905 and head["slack"] == 2
    assert head["gain"] == gain
    cur = (head["L"], head["X"])
    taken = 0
    for r in rows[1:]:
        assert r["phase"] in ("shed", "down") and r["status"] in ("found", "none", "time")
        if r["status"] == "found":
            c = PW.counts(PW.settle(r["string"]))
            assert (c["L"], c["X"]) == (r["L"], r["X"]) and N.is_superpermutation(r["string"], 7)
            if r["phase"] == "shed":
                assert (r["X"] > cur[1] if gain else r["X"] < cur[1]) and r["L"] <= cur[0] + r["slack"]
                taken += 1
            else:
                assert (r["X"] >= cur[1] if gain else r["X"] <= cur[1]) and r["L"] < cur[0]
            cur = (r["L"], r["X"])
    assert taken >= 1


def test_shed_walk_gains_a_loop_a_step(tmp_path):
    """The walk that gives up loops takes far longer: test_price_walk_shed.py."""
    shed_walk(tmp_path, True)
