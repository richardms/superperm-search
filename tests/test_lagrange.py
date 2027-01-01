"""Tests of the Lagrangian bound for region re-solves (issue 206): experiments/region_control/lagrange.py, its use in
region_novel.novel (`lagrange=True`) and experiments/region_walk/lagrange_sweep.py."""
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
sys.path.insert(0, str(ROOT / "experiments" / "region_control"))
sys.path.insert(0, str(ROOT / "experiments" / "region_walk"))

import lagrange as L  # noqa: E402
import lagrange_sweep as sweep  # noqa: E402
import region  # noqa: E402
import region_novel as novel  # noqa: E402

CONTROL = ROOT / "data" / "region_control"
WALK = ROOT / "data" / "region_walk"
RECORD = ROOT / "data" / "n7_5905_rebuilt_from_teodorescu_kernel.txt"
EGAN = ROOT / "data" / "known" / "egan_7_5906_all83.txt"


def model(route, free, target, maxw=4):
    """The region model of `region_novel.novel`: nodes, the dummy node m, budget and joins {(u, v): letters}."""
    n = len(route[0])
    nodes = region.pieces(route, free)
    m = len(nodes)
    inner = sum(region.weight(p, q) for nd in nodes for p, q in zip(nd, nd[1:]))
    budget = target - n - inner
    by_entry = {}
    for v, nd in enumerate(nodes):
        by_entry.setdefault(nd[0], []).append(v)
    w_of = {}
    for u, nd in enumerate(nodes):
        p = nd[-1]
        for k in range(1, min(maxw, budget - (m - 2)) + 1):
            for tail in itertools.permutations(p[:k]):
                q = p[k:] + "".join(tail)
                if region.weight(p, q) == k:
                    for v in by_entry.get(q, []):
                        if v != u:
                            w_of[(u, v)] = k
    for v in range(m):
        w_of[(m, v)] = w_of[(v, m)] = 0
    return nodes, m, budget, w_of


def best_orders(route, free, maxw=4):
    """The cheapest join cost over every order of the region's nodes, and the orders that reach it."""
    nodes = region.pieces(route, free)
    best, orders = None, []
    for order in itertools.permutations(range(len(nodes))):
        cost = 0
        for a, b in zip(order, order[1:]):
            w = region.weight(nodes[a][-1], nodes[b][0])
            if w > maxw:
                break
            cost += w
        else:
            if best is None or cost < best:
                best, orders = cost, [order]
            elif cost == best:
                orders.append(order)
    return best, orders


def test_hungarian_is_exact_and_agrees_with_the_assignment_of_issue_191():
    rng = random.Random(1)
    for m in range(1, 9):
        for _ in range(6):
            cost = [[rng.randrange(-5, 30) if rng.random() < 0.8 else 10 ** 6 for _ in range(m)] for _ in range(m)]
            val, u, v, col = L.hungarian(cost)
            assert sorted(col) == list(range(m)) and sum(cost[i][col[i]] for i in range(m)) == val
            assert val == region.assignment(cost)[0] == sum(u) + sum(v)
            assert all(cost[i][j] - u[i] - v[j] >= 0 for i in range(m) for j in range(m))
            assert val == min(sum(cost[i][p[i]] for i in range(m)) for p in itertools.permutations(range(m)))


def test_the_bound_never_passes_the_best_route_and_keeps_its_joins():
    nb = region.neighbours(4)
    checked = proved = 0
    for seed in range(1, 9):
        rng = random.Random(seed)
        route = region.route_of(region.greedy(4, rng), 4)
        for _ in range(6):
            free = region.region_around(rng.choice(sorted(nb)), rng.choice([1, 2]), nb, rng)
            if len(region.pieces(route, free)) > 8:
                continue
            best, orders = best_orders(route, free)
            if best is None:
                continue
            nodes = region.pieces(route, free)
            inner = sum(region.weight(p, q) for nd in nodes for p, q in zip(nd, nd[1:]))
            length = 4 + inner + best
            checked += 1
            # at the best length the bound proves nothing, and every best route keeps to its room
            nodes, m, budget, w_of = model(route, free, length)
            lb = L.bound(m, w_of, budget, L.exit_sets(nodes, free))
            assert not lb["proved"] and lb["value"] <= budget * L.SCALE
            for order in orders:
                joins = [(m, order[0])] + list(zip(order, order[1:])) + [(order[-1], m)]
                assert sum(lb["reduced"][e] for e in joins) <= lb["room"]
            # one letter less: a proof, where there is one, agrees with the search
            nodes, m, budget, w_of = model(route, free, length - 1)
            if budget >= m - 1:
                lb = L.bound(m, w_of, budget, L.exit_sets(nodes, free))
                proved += lb["proved"]
                assert region.resolve(route, free, 4, 60, target=length - 1)[0] == "none"
    assert checked >= 20 and proved >= 1


def test_the_bound_keeps_every_shorter_string_of_the_controls_at_five_symbols():
    words = {name: (CONTROL / f"{name}.txt").read_text().split() for name in ("near_n5_154", "near_n5_155")}
    for x in (CONTROL / "cover_n5.jsonl").read_text().splitlines():
        r = json.loads(x)
        s = words[r["set"]][r["index"]]
        route = region.route_of(s, 5)
        info = {}
        status, found, _, _, _ = novel.novel(route, set(r["region"]), [], set(), 4, 120, target=r["reached"], most=1,
                                             lagrange=True, info=info)
        assert status == "most" and len(region.string_of(found[0])) <= r["reached"] == 153
        assert not info["proved"] and info["bound"] <= info["budget"]


@pytest.mark.parametrize("n,size", [(5, 6), (6, 12)])
def test_novel_answers_the_same_with_the_bound(n, size):
    s = (CONTROL / ("near_n5_154.txt" if n == 5 else "near_n6.txt")).read_text().split()[0]
    route = region.route_of(s, n)
    nb = region.neighbours(n)
    rng = random.Random(206)
    for target in (len(s) - 1, len(s)):
        for c in rng.sample(sorted(nb), 4):
            free = region.region_around(c, size, nb, rng)
            got = [novel.novel(route, free, [], set(), 4, 120, target=target, most=30, lagrange=lag)
                   for lag in (False, True)]
            assert got[0][0] == got[1][0] and got[0][0] in ("none", "most")
            assert sorted(region.string_of(f) for f in got[0][1]) == sorted(region.string_of(f) for f in got[1][1])


def test_the_sweep_grows_the_regions_of_issue_191_and_writes_one_line_a_region(tmp_path):
    nb = region.neighbours(5)
    for c in sorted(nb)[:5]:
        assert sweep.region_of(c, 6, nb) == region.region_around(c, 6, nb, random.Random(f"1:6:{c}"))
    out = tmp_path / "out.jsonl"
    src = tmp_path / "s.txt"
    src.write_text((CONTROL / "near_n5_154.txt").read_text().split()[0] + "\n")
    sweep.main(["sweep", str(src), "6", "153", "60", str(out), "--worker", "1", "--workers", "6"])
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    assert [r["cycle"] for r in rows] == sorted(nb)[1::6]
    assert all(r["status"] in ("none", "found", "time") and (r["status"] == "none") >= r["proved"] for r in rows)
    sweep.main(["sweep", str(src), "6", "153", "60", str(out), "--worker", "1", "--workers", "6"])
    assert len(out.read_text().splitlines()) == len(rows)
    with pytest.raises(AssertionError):
        sweep.main(["sweep", str(src), "7", "153", "60", str(out)])


def test_the_novelty_sweep_forbids_the_published_strings_and_finds_them_without(tmp_path):
    out = tmp_path / "novel.jsonl"
    sweep.main(["sweep", str(RECORD), "8", "5905", "120", str(out), "--novel", "3", "--worker", "0", "--workers",
                "240"])
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    nb = region.neighbours(7)
    assert [r["cycle"] for r in rows] == sorted(nb)[::240]
    for r in rows:
        # the record itself is published, so every region can express it and forbids it
        assert r["novel"] == 3 and r["forbidden"] >= r["expressible"] >= 1
        assert r["status"] == "none" and r["found"] == [] and r["by"] == "sat"
        assert r["bound"] <= r["budget"]
    s = RECORD.read_text().split()[0]
    route = region.route_of(s, 7)
    back = sweep.one(route, sweep.region_of(rows[0]["cycle"], 8, nb), 5905, 120)
    assert back["status"] == "found" and len(back["found"][0]) == 5905 and back["forbidden"] == 0


def test_the_pairs_mode_takes_the_regions_of_issue_202_and_decides_them(tmp_path):
    out = tmp_path / "pairs.jsonl"
    sweep.main(["pairs", str(EGAN), str(WALK / "egan_pairs.jsonl.gz"), "family", "0", "24", "5905", "120",
                str(out)])
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    old = {(r["a"], r["b"]): r for x in gzip.open(WALK / "egan_relink.jsonl.gz", "rt")
           for r in [json.loads(x)] if r["run"] == "egan_5905"}
    assert len(rows) == len([r for r in old.values() if r["cover"] <= 24]) >= 5
    for r in rows:
        o = old[(r["a"], r["b"])]
        assert (r["a_sha"], r["b_sha"], r["cover"], r["region"]) == (o["a_sha"], o["b_sha"], o["cover"], o["region"])
        assert r["status"] == o["status"] == "none" and r["target"] == 5905
    out2 = tmp_path / "pub.jsonl"
    sweep.main(["pairs", "published", str(WALK / "relink_pairs.jsonl.gz"), "pairs", "0", "6", "5904", "120",
                str(out2), "--worker", "0", "--workers", "98"])
    rows = [json.loads(x) for x in out2.read_text().splitlines()]
    assert rows and all(r["a"] == 0 and r["status"] == "none" and r["proved"] for r in rows)
    sweep.main(["pairs", "published", str(WALK / "relink_pairs.jsonl.gz"), "pairs", "0", "6", "5904", "120",
                str(out2), "--worker", "0", "--workers", "98"])
    assert len(out2.read_text().splitlines()) == len(rows)  # resumed: every pair is already there
    with pytest.raises(AssertionError):
        sweep.main(["pairs", "published", str(WALK / "relink_pairs.jsonl.gz"), "pairs", "0", "6", "5905", "120",
                    str(out2)])


def test_around_takes_a_few_regions_of_each_published_string(tmp_path):
    out = tmp_path / "around.jsonl"
    sweep.main(["around", "published", "8", "5905", "120", str(out), "--every", "360", "--novel", "2", "--worker", "0",
                "--workers", "98"])
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    nb = sorted(region.neighbours(7))
    assert [(r["a"], r["cycle"]) for r in rows] == [(0, nb[0]), (49, nb[0])]
    for r in rows:
        assert r["every"] == 360 and r["novel"] == 2 and r["forbidden"] >= r["expressible"] >= 1
        assert r["status"] == "none" and r["found"] == []
    with pytest.raises(AssertionError):
        sweep.main(["around", "published", "8", "5905", "120", str(out), "--every", "180", "--novel", "2"])


def test_twice_frees_two_regions_at_once(tmp_path):
    out = tmp_path / "twice.jsonl"
    args = ["twice", "published", "6", "5904", "120", str(out), "--every", "360", "--worker", "0", "--workers", "98"]
    sweep.main(args)  # every 360th 1-cycle: 2 seeds, 1 pair a class; worker 0 of 98 has the first class only
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    nb = region.neighbours(7)
    c, d = sorted(nb)[::360]
    assert [(r["a"], r["cycle"], r["cycle2"]) for r in rows] == [(0, c, d)]
    x, y = sweep.region_of(c, 6, nb), sweep.region_of(d, 6, nb)
    r = rows[0]
    assert (r["overlap"], r["free"], r["every"], r["size"], r["target"]) == (len(x & y), len(x | y), 360, 6, 5904)
    assert "novel" not in r and r["a_sha"] == sweep.RL.sha(sweep.RL.published()[0])
    # the line is the answer for the union of the two regions
    back = sweep.one(region.route_of(sweep.RL.published()[0], 7), x | y, 5904, 120)
    assert {k: r[k] for k in back if k != "seconds"} == {k: v for k, v in back.items() if k != "seconds"}
    assert r["status"] == "none" and r["found"] == []
    sweep.main(args)  # resumed: the region is in OUT already
    assert len(out.read_text().splitlines()) == 1
    with pytest.raises(AssertionError, match="other settings"):
        sweep.main(["twice", "published", "6", "5904", "120", str(out), "--every", "180"])
    out.write_text(json.dumps(dict(r, a_sha=sweep.RL.sha(sweep.RL.published()[1]))) + "\n")
    with pytest.raises(AssertionError, match="other input"):
        sweep.main(args)



def test_twice_records_the_encoding_only_when_it_is_not_the_default(tmp_path):
    """`--card kmtotalizer` (issue 230) in the mode of issue 223: the line says so, the answer is the same, and a run
    goes on only with the encoding its lines were made with."""
    out = {card: tmp_path / f"{card}.jsonl" for card in ("mtotalizer", "kmtotalizer")}

    def args(f, card):
        extra = [] if card == "mtotalizer" else ["--card", card]
        return ["twice", "published", "6", "5904", "120", str(f), "--every", "360", "--worker", "0", "--workers",
                "98"] + extra

    for card, f in out.items():
        sweep.main(args(f, card))
    plain, small = ([json.loads(x) for x in out[card].read_text().splitlines()] for card in out)
    assert len(plain) == len(small) == 1 and "card" not in plain[0] and small[0]["card"] == "kmtotalizer"
    assert {k: v for k, v in small[0].items() if k not in ("card", "seconds")} == \
        {k: v for k, v in plain[0].items() if k != "seconds"}
    with pytest.raises(AssertionError, match="other settings"):
        sweep.main(args(out["kmtotalizer"], "mtotalizer"))

def test_resuming_reuses_only_lines_from_the_same_input(tmp_path):
    """A line of OUT stands in for its region only if it came from the same string, strings or cover (review of PR
    213): otherwise the tool stops before it solves anything."""
    s = (CONTROL / "near_n5_154.txt").read_text().split()[0]
    src = tmp_path / "s.txt"
    src.write_text(s + "\n")
    nb5 = sorted(region.neighbours(5))
    line = dict(cycle=nb5[0], start=sweep.RL.sha(s), size=6, target=153, seed=1, novel=0, status="none")
    out = tmp_path / "sweep.jsonl"
    args = ["sweep", str(src), "6", "153", "60", str(out), "--worker", "0", "--workers", str(len(nb5))]
    out.write_text(json.dumps(line) + "\n")
    sweep.main(args)  # worker 0 has only the region of nb5[0], which OUT holds: nothing to do
    assert out.read_text().splitlines() == [json.dumps(line)]
    for bad in (dict(line, start=sweep.RL.sha(s[::-1])), {k: v for k, v in line.items() if k != "start"}):
        out.write_text(json.dumps(bad) + "\n")
        with pytest.raises(AssertionError, match="other settings"):
            sweep.main(args)

    keys = sweep.RL.published()
    nb7 = sorted(region.neighbours(7))
    line = dict(a=0, a_sha=sweep.RL.sha(keys[0]), cycle=nb7[0], size=8, target=5905, seed=1, novel=0, every=360,
                status="none")
    out = tmp_path / "around.jsonl"
    args = ["around", "published", "8", "5905", "120", str(out), "--every", "360", "--worker", "0", "--workers",
            str(2 * len(keys))]
    out.write_text(json.dumps(line) + "\n")
    sweep.main(args)  # worker 0 has only (0, nb7[0])
    assert out.read_text().splitlines() == [json.dumps(line)]
    for bad in (dict(line, a_sha=sweep.RL.sha(keys[1])), dict(line, a=len(keys))):
        out.write_text(json.dumps(bad) + "\n")
        with pytest.raises(AssertionError, match="other input"):
            sweep.main(args)

    keys = sweep.FR.family(EGAN)
    rows = [json.loads(x) for x in gzip.open(WALK / "egan_pairs.jsonl.gz", "rt")]
    size, a, b, cover, broken = sweep.RL.jobs([dict(a=r["a"], pairs=r["family"]) for r in rows], 24)[0]
    line = dict(a=a, b=b, a_sha=sweep.RL.sha(keys[a]), b_sha=sweep.RL.sha(keys[b]), cover=size, broken=broken,
                region=sorted(cover), size=size, target=5905, seed=0, novel=0, status="none")
    other = next(c for c in sorted(region.neighbours(7)) if c not in cover)
    out = tmp_path / "pairs.jsonl"
    args = ["pairs", str(EGAN), str(WALK / "egan_pairs.jsonl.gz"), "family", "0", "24", "5905", "120", str(out)]
    for bad in (dict(line, region=sorted(cover)[1:] + [other]), dict(line, cover=size + 1),
                dict(line, b_sha=sweep.RL.sha(keys[a]))):
        out.write_text(json.dumps(bad) + "\n")
        with pytest.raises(AssertionError, match="other input"):
            sweep.main(args)


def test_the_bit_rows_of_reach_give_the_same_forbidden_strings_as_near():
    import numpy as np

    s = RECORD.read_text().split()[0]
    route = region.route_of(s, 7)
    P = novel.Perms(7)
    pub = [novel.canon(s), *sweep.RL.published()[::7]]
    nb = region.neighbours(7)
    rng = random.Random(206)
    for size in (8, 30):
        reach = sweep.Reach(route, pub, P, 14 * size)
        cand = novel.near(route, pub, P, 14 * size)
        assert len(reach.who) >= len(cand)
        r = np.array([P.index[p] for p in route])
        for c in rng.sample(sorted(nb), 3):
            free = sweep.region_of(c, size, nb)
            mask = np.array([region.one_cycle(p) in free for p in P.list])
            ok = mask[r[:-1]] | mask[r[1:]]
            old = [lab for idx, lab in cand if np.all(ok[idx])]
            assert sorted(reach.forbidden(free)) == sorted(old) and old


@pytest.mark.parametrize("n", [4, 5, 7])
def test_whole_two_cycles_are_exit_sets_only_on_request_and_only_when_complete(n):
    # one 2-cycle: the n-1 1-cycles "1" + a rotation of the other symbols (the grouping of Codex's PR #209)
    symbols = "1234567"[:n]
    route = ["".join(p) for p in itertools.permutations(symbols)]
    tail = symbols[1:]
    free = {"1" + tail[i:] + tail[:i] for i in range(n - 1)}
    nodes = region.pieces(route, free)
    whole = frozenset(i for i, nd in enumerate(nodes) if len(nd) == 1 and region.one_cycle(nd[0]) in free)
    assert len(whole) == n * (n - 1)
    assert whole in L.exit_sets(nodes, free, two=True) and whole not in L.exit_sets(nodes, free)
    assert sorted(map(len, L.exit_sets(nodes, free))) == [n] * (n - 1)
    free.remove(min(free))
    nodes = region.pieces(route, free)
    assert all(len(s) == n for s in L.exit_sets(nodes, free, two=True))


def test_whole_two_cycles_keep_the_bound_valid():
    s = (CONTROL / "near_n5_154.txt").read_text().split()[0]
    route = region.route_of(s, 5)
    nb = region.neighbours(5)
    rng = random.Random(209)
    whole = 0
    for c in rng.sample(sorted(nb), 6):
        free = region.region_around(c, 6, nb, rng)
        nodes = region.pieces(route, free)
        sets = L.exit_sets(nodes, free, two=True)
        whole += sum(len(x) == 20 for x in sets)
        # the shortest length the region reaches (SAT re-solve): the bound must not rule it out
        best = len(s)
        while region.resolve(route, free, 4, 60, target=best - 1)[0] != "none":
            best -= 1
        nodes, m, budget, w_of = model(route, free, best)
        assert not L.bound(m, w_of, budget, sets)["proved"]
    assert whole >= 1


def test_the_compiled_penalties_add_as_pythons_sum():
    """The penalty of a join adds the multipliers of the sets it leaves exactly as Python's `sum` (compensated since
    Python 3.12), in the order of the sets, so the compiled steps cost the joins to the last bit."""
    pytest.importorskip("numba")
    import numpy as np
    rng = random.Random(3)
    lam = [rng.choice([0.0, rng.random(), rng.random() * 1e-7, rng.random() * 1e3]) for _ in range(60)]
    pairs = sorted((k, e) for e in range(300) for k in rng.sample(range(60), rng.randint(0, 9)))
    pk, pe = (np.array(x, dtype=np.int64) for x in zip(*pairs))
    got = L._penalties(pe, pk, np.array(lam), 300)
    for e in range(300):
        assert got[e] == sum(lam[k] for k, f in pairs if f == e)


def test_the_compiled_steps_give_the_same_numbers_as_the_plain_ones():
    """`bound(fast=True)` (numba) and `bound(fast=False)` agree in every field, every reduced cost included, on a
    region where the subgradient takes dozens of steps and grows its sets (20 seconds a region without numba)."""
    pytest.importorskip("numba")
    s = RECORD.read_text().split()[0]
    route = region.route_of(s, 7)
    nb = region.neighbours(7)
    for c in sorted(nb)[:1]:
        free = sweep.region_of(c, 60, nb, 1)
        nodes, m, budget, w_of = model(route, free, 5905)
        inner = sum(region.weight(p, q) for nd in nodes for p, q in zip(nd, nd[1:]))
        own = len(s) - 7 - inner
        assert own == budget  # the record fits: the bound stops at its cost
        sets = L.exit_sets(nodes, free)
        fast = L.bound(m, w_of, budget, sets, stop=own, fast=True)
        plain = L.bound(m, w_of, budget, sets, stop=own, fast=False)
        assert fast["steps"] > 20 and fast["sets"] > len(sets)
        assert fast == plain



def test_explicit_fast_without_numba_uses_plain_path(monkeypatch):
    """Codex's test (PR #219), for the review of #218: without numba, `fast=True` and the default keep the plain path
    and never reach `_Steps`."""
    monkeypatch.setattr(L, "numba", None)

    def unavailable(*args, **kwargs):
        pytest.fail("attempted to use the unavailable compiled path")

    monkeypatch.setattr(L, "_Steps", unavailable)
    w = {(0, 1): 0, (1, 0): 0}
    sets = [frozenset({0})]
    expected = L.bound(1, w, 0, sets, fast=False)
    assert L.bound(1, w, 0, sets) == expected
    assert L.bound(1, w, 0, sets, fast=True) == expected
