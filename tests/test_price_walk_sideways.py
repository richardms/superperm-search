"""Tests of the sideways steps of the price walk (issue 247, experiments/price_walk/price_walk.py --sideways): at four
symbols against every order of a small region's nodes, and a short walk at seven symbols against the same walk
without them."""
from __future__ import annotations

import gzip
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


def test_sideways_agrees_with_every_order_at_four_symbols():
    """A sideways re-solve finds a route exactly when some other order of the region's nodes (one that leaves out a
    join of the route) costs at most the route's own changed cost, both as it is and settled, and spells a string that
    is neither the route's nor barred; the route it returns is settled, costs no more, and spells such a string.  With
    every such string barred the answer is "none".  (The routes here need not be settled, as a walk's always are, so
    the route's own order can settle to another string; the option does not take it.)"""
    nb = R.neighbours(4)
    seen = {"found": 0, "none": 0, "barred": 0}
    for seed in range(1, 31):
        rng = random.Random(seed)
        route = R.route_of(R.greedy(4, rng), 4)
        if seed % 2:  # a worse route: a block of it shuffled
            i = rng.randrange(len(route) - 6)
            block = route[i:i + 6]
            rng.shuffle(block)
            route = route[:i] + block + route[i + 6:]
        old = R.string_of(route)
        for _ in range(4):
            free = R.region_around(rng.choice(sorted(nb)), rng.choice([1, 2]), nb, rng)
            if len(R.pieces(route, free)) > 7:
                continue
            orders = every_order(route, free)
            for d, mu in ((1, 0), (2, 1), (3, -1), (4, 1)):
                own = PW.cost_of(route, d, mu)
                other = {R.string_of(x) for t, x in orders if t != route and PW.cost_of(t, d, mu) <= own
                         and PW.cost_of(x, d, mu) <= own and R.string_of(x) != old}
                for barred in (frozenset(), frozenset(sorted(other)[1:]), frozenset(other)):
                    status, new, info = PW.resolve(route, free, d, mu, 60, sideways=True, barred=barred)
                    assert status == ("found" if other - barred else "none"), (seed, sorted(free), d, mu, info)
                    if new is not None:
                        s = R.string_of(new)
                        assert sorted(new) == sorted(route) and new == PW.settle(s, 4)
                        assert PW.cost_of(new, d, mu) <= own and s in other - barred
                    seen["barred" if barred and status == "none" and other else status] += 1
    assert seen["found"] >= 20 and seen["none"] >= 20 and seen["barred"] >= 10, seen


def test_a_sideways_walk_takes_the_same_regions_and_moves_only_at_equal_or_lower_cost(tmp_path):
    """From the walk of issue 242 that stalled at M 630 (its last string, through a stored line of
    data/empty_middle), regions of 40: the walk with `--sideways` draws the same regions as the walk without, agrees
    with it up to its first sideways step, takes that step at the same changed cost to a string it had not met, and
    records the answers."""
    rows = [json.loads(x) for x in gzip.open(ROOT / "data" / "empty_middle" / "empty_middle_runs.jsonl.gz", "rt")]
    walk = [r for r in rows if r["run"] == "from_5907_more" and r.get("status") == "found"]
    start = tmp_path / "start.jsonl"  # START WALK.jsonl:-1 takes the string as it is (FILE:I would rename it)
    start.write_text(json.dumps({"string": walk[-1]["string"]}) + "\n")
    out = {side: tmp_path / f"{side}.jsonl" for side in (False, True)}
    for side, f in out.items():
        PW.main([f"{start}:-1", "4", "1", "40", "30", "3", "7", str(f), "--card", "kmtotalizer"]
                + (["--sideways"] if side else []))
    plain, side = ([json.loads(x) for x in out[s].read_text().splitlines()] for s in (False, True))
    assert "sideways" not in plain[0] and side[0]["sideways"] is True
    assert [(r["cycle"], r["region_seed"]) for r in plain[1:]] == [(r["cycle"], r["region_seed"]) for r in side[1:]]
    first = next(i for i, r in enumerate(side) if r.get("status") == "side")
    keys = ("cycle", "region_seed", "nodes", "budget", "bound", "by", "joins")
    for a, b in zip(plain[1:first + 1], side[1:first + 1]):
        assert {k: a.get(k) for k in keys} == {k: b.get(k) for k in keys} and a["status"] == "none"
        assert "side" not in a and b["side"] in ("found", "none", "time")
    met = {walk[-1]["string"]} | {r["string"] for r in side[1:first] if "string" in r}
    s = side[first]
    assert s["side"] == "found" and s["string"] not in met and s["cost"] == side[0]["cost"]
    route = PW.settle(s["string"])
    assert len(route) == 5040 and R.string_of(route) == s["string"]
    assert PW.counts(route) == {k: s[k] for k in ("L", "X", "Y", "w3", "w4", "more")}
