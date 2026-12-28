"""Tests of the forced hop (issue 233): experiments/never_hop/forced_hop.py."""
from __future__ import annotations

import itertools
import json
import random
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")
pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "never_hop"))

import forced_hop as F  # noqa: E402
import hops as H  # noqa: E402

R = F.R
CONTROL = ROOT / "data" / "region_control"
S4 = "123412314231243121342132413214321"  # the shortest string at four symbols: 1, 2 and 3 never hop


def five_symbol_strings() -> list:
    out = []
    for name in ("shortest_n5_153.txt", "near_n5_154.txt", "near_n5_155.txt"):
        out += [x.split()[0] for x in (CONTROL / name).read_text().splitlines() if x.strip() and x[0].isdigit()]
    return out


def test_hop_in_reads_a_join_as_hops_py_reads_a_string():
    assert F.hop_in("312", "213", 2, "3") and not F.hop_in("312", "123", 1, "3")  # 123 231 312 . 213 (test_never_hop)
    for n in (4, 5):
        syms = H.SYMBOLS[:n]
        for p in map("".join, itertools.permutations(syms)):
            for k in range(1, 5):
                for tail in itertools.permutations(p[:k]):
                    q = p[k:] + "".join(tail)
                    counts = H.hop_counts(p + q[n - k:], n)
                    for z in syms:
                        assert F.hop_in(p, q, k, z) == (counts[syms.index(z)] > 0)


def least_with_hop(route: list, free: set, z: str, maxw: int = 4):
    """Held-Karp over the nodes of the region, with one bit for "z has hopped": the least length of a route that
    keeps the pieces outside the region and lets z hop at one of its joins (None if there is none). Hops are read
    off the letters of each join by `hops.hop_counts`."""
    n = len(route[0])
    nodes = R.pieces(route, free)
    m = len(nodes)
    inner = sum(R.weight(p, q) for nd in nodes for p, q in zip(nd, nd[1:]))
    w, hop = {}, {}
    for u in range(m):
        for v in range(m):
            p, q = nodes[u][-1], nodes[v][0]
            k = R.weight(p, q)
            if u != v and k <= maxw:
                w[u, v] = k
                hop[u, v] = H.hop_counts(p + q[n - k:], n)[H.SYMBOLS.index(z)] > 0
    full = (1 << m) - 1
    best = {(1 << v, v, False): 0 for v in range(m)}
    for mask in range(1, full + 1):  # a mask comes after all its subsets
        for last in range(m):
            for h in (False, True):
                c = best.get((mask, last, h))
                if c is None:
                    continue
                for v in range(m):
                    if not mask >> v & 1 and (last, v) in w:
                        key = (mask | 1 << v, v, h or hop[last, v])
                        if c + w[last, v] < best.get(key, 10 ** 9):
                            best[key] = c + w[last, v]
    ends = [best[full, v, True] for v in range(m) if (full, v, True) in best]
    return n + inner + min(ends) if ends else None


def small_cases(most_nodes: int = 12) -> list:
    """Regions of one or two 1-cycles with at most `most_nodes` nodes: of the shortest string at four symbols (each
    of its never-hopping symbols) and of the stored strings of 153 to 155 at five symbols (each never-hopping
    symbol), 120 in all, chosen at random with a fixed seed."""
    cases = []
    for s in [S4] + five_symbol_strings():
        n = len(set(s))
        route = R.route_of(s, n)
        if R.string_of(route) != s:
            continue
        cycles = sorted({R.one_cycle(p) for p in route})
        for z in H.never_hopping(s, n):
            for free in [{c} for c in cycles] + [set(c) for c in itertools.combinations(cycles, 2)]:
                if len(R.pieces(route, free)) <= most_nodes:
                    cases.append((s, z, free))
    return random.Random(233).sample(cases, 120)


@pytest.mark.parametrize("card", ["mtotalizer", "kmtotalizer"])
def test_forced_finds_the_least_length_with_a_hop(card):
    """On small regions the least target at which `forced` finds a string equals the least length by Held-Karp: one
    letter less gives "none", that length gives a string of at most that length in which z hops.  In most of these
    regions (89 of 120) z cannot hop at all with joins of at most 4 letters; where it can, it costs 1 to 6 letters
    more."""
    met = {"hop": 0, "longer": 0, "no route": 0}
    for s, z, free in small_cases():
        n = len(set(s))
        route = R.route_of(s, n)
        least = least_with_hop(route, free, z)
        if least is None:
            met["no route"] += 1
            status, new, _ = F.forced(route, free, z, target=len(s) + 12, card=card)
            assert status == "none" and new is None
            continue
        met["hop"] += 1
        met["longer"] += least > len(s)
        status, new, _ = F.forced(route, free, z, target=least - 1, card=card)
        assert status == "none" and new is None
        info = {}
        status, new, _ = F.forced(route, free, z, target=least, info=info, card=card)
        assert status == "found" and info["by"] == "sat" and info["hop_kept"] >= 1
        t = R.string_of(new)
        assert len(t) <= least and H.hop_counts(t, n)[H.SYMBOLS.index(z)] > 0
        assert sorted(new) == sorted(route)
    assert met["hop"] >= 20 and met["longer"] >= 20 and met["no route"] >= 40, met


def test_a_start_must_have_exactly_one_never_hopping_symbol(tmp_path):
    with pytest.raises(AssertionError):
        F.symbol_of(S4, 4)  # three
    s = next(s for s in five_symbol_strings() if len(H.never_hopping(s, 5)) == 0)
    with pytest.raises(AssertionError):
        F.symbol_of(s, 5)
    f = tmp_path / "s.txt"
    f.write_text(S4 + "\n")
    with pytest.raises(AssertionError):
        F.main(["sweep", str(f), "1", "34", "10", str(tmp_path / "out.jsonl")])
    assert not (tmp_path / "out.jsonl").exists()


def test_sweep_and_around_write_one_line_a_region(tmp_path):
    ones = [s for s in five_symbol_strings() if len(H.never_hopping(s, 5)) == 1 and R.string_of(R.route_of(s, 5)) == s]
    assert len(ones) >= 2
    f = tmp_path / "s.txt"
    f.write_text(ones[0] + "\n")
    out = tmp_path / "sweep.jsonl"
    args = ["sweep", str(f), "2", str(len(ones[0]) + 2), "30", str(out), "--card", "kmtotalizer"]
    F.main(args)
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    assert len(rows) == 24 and len({r["cycle"] for r in rows}) == 24
    z = H.never_hopping(ones[0], 5)[0]
    for r in rows:
        assert r["z"] == z and r["card"] == "kmtotalizer" and r["status"] in ("none", "found")
        if r["status"] == "found":
            t = r["found"]
            assert len(t) <= r["target"] and r["hops"] == H.hop_counts(t, 5) and r["hops"][H.SYMBOLS.index(z)] > 0
            assert len({t[i:i + 5] for i in range(len(t) - 4) if len(set(t[i:i + 5])) == 5}) == 120
        else:
            assert r["found"] is None
    F.main(args)  # every region is there already
    assert len(out.read_text().splitlines()) == 24
    with pytest.raises(AssertionError):
        F.main(["sweep", str(f), "2", str(len(ones[0]) + 1), "30", str(out), "--card", "kmtotalizer"])
    g = tmp_path / "two.txt"
    g.write_text("\n".join(ones[:2]) + "\n")
    out2 = tmp_path / "around.jsonl"
    F.main(["around", str(g), "2", str(len(ones[0]) + 2), "30", str(out2), "--every", "6"])
    rows = [json.loads(x) for x in out2.read_text().splitlines()]
    keys = F.FR.family(g)
    assert len(rows) == 2 * 4 and {r["a"] for r in rows} == {0, 1} and "card" not in rows[0]
    for r in rows:
        assert r["a_sha"] == F.RL.sha(keys[r["a"]]) and r["z"] == H.never_hopping(keys[r["a"]], 5)[0]


def test_no_string_of_5905_lets_the_record_s_symbol_hop_in_a_region_of_60():
    """Published class 0, the region of 60 grown from 1-cycle 1234567: "none" at 5,905 (its own length)."""
    s = F.RL.published()[0]
    z = F.symbol_of(s, 7)
    route = R.route_of(s, 7)
    nb = R.neighbours(7)
    row = F.one(route, F.LS.region_of("1234567", 60, nb, 1), z, 5905, 60)
    assert row["status"] == "none" and row["by"] in ("sat", "hops") and row["hop_joins"] > 0


def test_any_asks_that_one_of_several_never_hopping_symbols_hop():
    """`--any` (issue 251): with all of a start's never-hopping symbols in z, the least target at which `forced`
    finds a string is the least, over those symbols, of the least length with that symbol hopping (Held-Karp)."""
    assert F.symbol_of(S4, 4, any_never=True) == "".join(H.never_hopping(S4, 4)) == "123"
    s0 = next(s for s in five_symbol_strings() if len(H.never_hopping(s, 5)) == 0)
    with pytest.raises(AssertionError):
        F.symbol_of(s0, 5, any_never=True)
    cases = []
    for s in [S4] + five_symbol_strings():
        n = len(set(s))
        route = R.route_of(s, n)
        zs = H.never_hopping(s, n)
        if R.string_of(route) != s or len(zs) < 2:
            continue
        cycles = sorted({R.one_cycle(p) for p in route})
        for free in [{c} for c in cycles] + [set(c) for c in itertools.combinations(cycles, 2)]:
            if len(R.pieces(route, free)) <= 12:
                cases.append((s, "".join(zs), free))
    assert len(cases) >= 40
    met = 0
    for s, z, free in random.Random(251).sample(cases, 40):
        n = len(set(s))
        route = R.route_of(s, n)
        each = [x for x in (least_with_hop(route, free, c) for c in z) if x is not None]
        if not each:
            status, new, _ = F.forced(route, free, z, target=len(s) + 12, card="kmtotalizer")
            assert status == "none" and new is None
            continue
        met += 1
        least = min(each)
        status, new, _ = F.forced(route, free, z, target=least - 1, card="kmtotalizer")
        assert status == "none" and new is None
        status, new, _ = F.forced(route, free, z, target=least, card="kmtotalizer")
        t = R.string_of(new)
        assert status == "found" and len(t) <= least and sorted(new) == sorted(route)
        assert any(H.hop_counts(t, n)[H.SYMBOLS.index(c)] > 0 for c in z)
    assert met >= 10, met


def test_sweep_with_any_takes_every_never_hopping_symbol(tmp_path):
    f = tmp_path / "s4.txt"
    f.write_text(S4 + "\n")
    out = tmp_path / "sweep.jsonl"
    F.main(["sweep", str(f), "1", str(len(S4) + 3), "30", str(out), "--any", "--card", "kmtotalizer"])
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    assert len(rows) == 6 and {r["z"] for r in rows} == {"123"}
    for r in rows:
        if r["status"] == "found":
            t = r["found"]
            assert len(t) <= r["target"] and any(r["hops"][H.SYMBOLS.index(c)] > 0 for c in "123")
    assert any(r["status"] == "found" for r in rows)
