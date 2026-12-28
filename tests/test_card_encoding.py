"""Tests of the encodings of the region models' budgets (issue 230): `region.card_encoding`, the option `card` of
region.resolve, region_plateau.resolve, region_novel.novel and price_walk.resolve, and the tools' `--card`."""
from __future__ import annotations

import collections
import itertools
import json
import random
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")

from pysat.card import CardEnc  # noqa: E402
from pysat.solvers import Solver  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "price_walk"))
sys.path.insert(0, str(ROOT / "experiments" / "region_walk"))
sys.path.insert(0, str(ROOT / "experiments" / "region_control"))

import lagrange_sweep as LS  # noqa: E402
import price_walk as PW  # noqa: E402
import region as R  # noqa: E402
import region_novel as N  # noqa: E402
import region_plateau as P  # noqa: E402

CONTROL = ROOT / "data" / "region_control"
SMALL = "kmtotalizer"


def test_both_encodings_allow_exactly_the_inputs_with_at_most_k_true():
    for card in R.CARDS:
        for n in range(1, 9):
            lits = list(range(1, n + 1))
            for k in range(n):
                enc = CardEnc.atmost(lits=lits, bound=k, top_id=n, encoding=R.card_encoding(card))
                with Solver(name="cadical195", bootstrap_with=enc.clauses) as s:
                    for bits in itertools.product((0, 1), repeat=n):
                        got = s.solve(assumptions=[x if b else -x for x, b in zip(lits, bits)])
                        assert got == (sum(bits) <= k), (card, n, k, bits)


def test_the_small_encoding_takes_far_fewer_clauses_on_a_big_budget():
    """On the regions that ran out of memory (tens of thousands of units, bounds in the hundreds) the ratio was 9 to
    13 (issue 230); it grows with the number of units, and is already above 4 at 4,000 units and a bound of 100."""
    lits = list(range(1, 4001))
    size = {card: len(CardEnc.atmost(lits=lits, bound=100, top_id=4000, encoding=R.card_encoding(card)).clauses)
            for card in R.CARDS}
    assert size[SMALL] * 4 < size["mtotalizer"], size


def test_an_unknown_encoding_is_refused(tmp_path):
    for card in ("totalizer", "seqcounter", "", None):
        with pytest.raises(ValueError):
            R.card_encoding(card)
    out = tmp_path / "walk.jsonl"
    with pytest.raises(ValueError):
        PW.walk("published:0", 2, 1, 8, 60, 1, 1, str(out), card="totalizer")
    assert not out.exists()  # refused before the walk writes anything
    with pytest.raises(SystemExit):
        LS.main(["sweep", str(tmp_path / "s.txt"), "6", "153", "60", str(tmp_path / "o.jsonl"), "--card", "x"])


def control_regions(most_cycles=5):
    """The regions of data/region_control/cover_n5.jsonl (issue 191) of at most `most_cycles` 1-cycles: each holds a
    string of 153 letters, the shortest at five symbols, beside one of 154 or 155: (string, route, region)."""
    words = {name: (CONTROL / f"{name}.txt").read_text().split() for name in ("near_n5_154", "near_n5_155")}
    out = []
    for x in (CONTROL / "cover_n5.jsonl").read_text().splitlines():
        r = json.loads(x)
        if len(r["region"]) <= most_cycles:
            s = words[r["set"]][r["index"]]
            assert r["reached"] == 153 < len(s)
            out.append((s, R.route_of(s, 5), set(r["region"])))
    return out


def test_region_resolve_and_the_plateau_answer_the_same_with_both_encodings():
    """Both encodings are exact: each finds the string of 153 letters the region holds, proves that none of 152
    exists (153 is the shortest at five symbols), and finds another route of the string's own length."""
    regions = control_regions()
    assert len(regions) == 7
    for s, route, free in regions:
        for card in R.CARDS:
            status, new, _ = R.resolve(route, free, 4, 120, target=153, card=card)
            assert status == "improved" and sorted(new) == sorted(route) and R.length_of(new) == 153
            assert R.resolve(route, free, 4, 120, target=152, card=card)[0] == "none"
            status, new, _ = P.resolve(route, free, 4, 120, target=len(s), different=True, card=card)
            assert status == "improved" and new != route and sorted(new) == sorted(route)
            assert R.length_of(new) <= len(s)


@pytest.mark.parametrize("lagrange", [False, True])
def test_novel_enumerates_the_same_strings_with_both_encodings(lagrange):
    """`novel` with no limit on the strings lists every route of at most 153 letters: the same list either way."""
    found = 0
    for s, route, free in control_regions():
        got = {card: N.novel(route, free, [], set(), 4, 120, target=153, most=10 ** 6, lagrange=lagrange, card=card)
               for card in R.CARDS}
        assert got["mtotalizer"][0] == got[SMALL][0] == "none"
        strings = {card: sorted(R.string_of(f) for f in g[1]) for card, g in got.items()}
        assert strings["mtotalizer"] == strings[SMALL] and all(len(x) == 153 for x in strings[SMALL])
        found += len(strings[SMALL])
    assert found >= 14, found


def every_order(route, free, maxw=4):
    """Every order of the region's nodes with joins of at most maxw letters between them: the route it makes and the
    settled route of the string it spells (as in tests/test_price_walk.py)."""
    nodes = R.pieces(route, free)
    n = len(route[0])
    out = []
    for order in itertools.permutations(range(len(nodes))):
        if all(R.weight(nodes[a][-1], nodes[b][0]) <= maxw for a, b in zip(order, order[1:])):
            tour = [p for i in order for p in nodes[i]]
            out.append((tour, PW.settle(R.string_of(tour), n)))
    return out


def test_the_price_walk_with_the_small_encoding_agrees_with_every_order_at_four_symbols():
    """The check of tests/test_price_walk.py on the small encoding: `resolve` finds a route exactly when an order of
    the region's nodes costs less at the changed price and keeps the cap, both as it is and settled."""
    nb = R.neighbours(4)
    checked = collections.Counter()
    for seed in range(1, 25):
        rng = random.Random(seed)
        route = R.route_of(R.greedy(4, rng), 4)
        if seed % 2:
            i = rng.randrange(len(route) - 6)
            block = route[i:i + 6]
            rng.shuffle(block)
            route = route[:i] + block + route[i + 6:]
        for _ in range(4):
            free = R.region_around(rng.choice(sorted(nb)), rng.choice([1, 2]), nb, rng)
            if len(R.pieces(route, free)) > 7:
                continue
            orders = every_order(route, free)
            for d, mu in ((1, 0), (2, 1), (1, 1), (2, -1), (3, 1)):
                below = PW.cost_of(route, d, mu)
                ys = [max(PW.counts(t)["Y"], PW.counts(x)["Y"]) for t, x in orders
                      if PW.cost_of(t, d, mu) < below and PW.cost_of(x, d, mu) < below]
                for cap in [None] + ([min(ys), min(ys) - 1] if ys else [PW.counts(route)["Y"]]):
                    status, new, info = PW.resolve(route, free, d, mu, 60, cap=cap, card=SMALL)
                    want = any(cap is None or y <= cap for y in ys)
                    assert status == ("found" if want else "none"), (seed, sorted(free), d, mu, cap, info)
                    if new is not None:
                        assert sorted(new) == sorted(route) and new == PW.settle(R.string_of(new), 4)
                        assert PW.cost_of(new, d, mu) < PW.cost_of(route, d, mu)
                        assert cap is None or PW.counts(new)["Y"] <= cap
                    checked[(status, cap is not None, info.get("by"))] += 1
    assert checked[("found", True, "sat")] >= 5 and checked[("none", True, "sat")] >= 5, checked
    assert checked[("found", False, "sat")] >= 5


def test_the_sweep_records_the_encoding_only_when_it_is_not_the_default(tmp_path):
    """A sweep at the string's own length, so that SAT decides every region (at 153 letters the bound does)."""
    src = tmp_path / "s.txt"
    src.write_text((CONTROL / "near_n5_154.txt").read_text().split()[0] + "\n")
    out = {card: tmp_path / f"{card}.jsonl" for card in R.CARDS}
    for card in R.CARDS:
        extra = [] if card == "mtotalizer" else ["--card", card]
        LS.main(["sweep", str(src), "6", "154", "60", str(out[card]), "--worker", "1", "--workers", "6"] + extra)
    rows = {card: [json.loads(x) for x in out[card].read_text().splitlines()] for card in R.CARDS}
    assert rows["mtotalizer"] and all("card" not in r for r in rows["mtotalizer"])  # lines read as before
    assert all(r["card"] == SMALL for r in rows[SMALL])
    assert len(rows[SMALL]) == 4 and all(r["status"] == "found" and r["by"] == "sat" for r in rows[SMALL])
    keys = ("cycle", "status", "nodes", "budget", "bound", "by", "joins")
    assert [{k: r.get(k) for k in keys} for r in rows["mtotalizer"]] == [{k: r.get(k) for k in keys} for r in
                                                                         rows[SMALL]]
    # a run goes on only with the encoding its lines were made with
    for card, other in (("mtotalizer", SMALL), (SMALL, "mtotalizer")):
        extra = [] if other == "mtotalizer" else ["--card", other]
        with pytest.raises(AssertionError):
            LS.main(["sweep", str(src), "6", "154", "60", str(out[card]), "--worker", "1", "--workers", "6"] + extra)
    LS.main(["sweep", str(src), "6", "154", "60", str(out[SMALL]), "--worker", "1", "--workers", "6", "--card", SMALL])
    assert len(out[SMALL].read_text().splitlines()) == len(rows[SMALL])


def test_the_price_walk_records_the_encoding_only_when_it_is_not_the_default(tmp_path):
    heads = {}
    for card in R.CARDS:
        out = tmp_path / f"{card}.jsonl"
        extra = [] if card == "mtotalizer" else ["--card", card]
        PW.main(["published:0", "2", "1", "8", "60", "2", "1", str(out)] + extra)
        rows = [json.loads(x) for x in out.read_text().splitlines()]
        assert len(rows) == 3 and all(r["status"] in ("found", "none", "time") for r in rows[1:])
        heads[card] = rows[0]
    assert "card" not in heads["mtotalizer"] and heads[SMALL].pop("card") == SMALL
    assert heads["mtotalizer"] == heads[SMALL]
