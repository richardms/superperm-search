"""Tests of the exact window move of issue 189 (experiments/window_control/window.py)."""
from __future__ import annotations

import itertools
import math
import random
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "experiments" / "window_control"))

import window  # noqa: E402


def holds_all(t: str, n: int) -> bool:
    return len(window.permutations_in(t, n)) == math.factorial(n)


def every_middle(s: str, a: int, b: int, k: int):
    """Try every middle of k letters; the first that keeps every permutation, or None."""
    sym = sorted(set(s))
    for mid in itertools.product(sym, repeat=k):
        if holds_all(s[:a] + "".join(mid) + s[b:], len(sym)):
            return "".join(mid)
    return None


def windows(s: str, rng: random.Random, count: int, lo: int, hi: int):
    out = [(0, min(len(s), lo)), (max(0, len(s) - lo), len(s))]
    for _ in range(count):
        a = rng.randrange(len(s))
        out.append((a, min(len(s), a + rng.randrange(lo, hi))))
    return out


@pytest.mark.parametrize("n,seed", [(3, 1), (3, 2), (4, 1), (4, 2), (4, 3)])
def test_replace_agrees_with_trying_every_middle(n, seed):
    rng = random.Random(seed)
    s = window.greedy(n, rng)
    assert holds_all(s, n)
    for a, b in windows(s, rng, 15, 1, 7 if n == 4 else 6):
        for k in range(b - a, -1, -1):
            got = window.replace(s, a, b, k)
            want = every_middle(s, a, b, k)
            assert (got is None) == (want is None), (s, a, b, k)
            if got is not None:
                assert len(got) == k and holds_all(s[:a] + got + s[b:], n)


def sat_middle(s: str, a: int, b: int, k: int) -> bool:
    """An independent model: one-hot letters of the middle, one clause per needed permutation (one of the windows
    that meet the middle shows it)."""
    from pysat.formula import IDPool
    from pysat.solvers import Solver

    sym = sorted(set(s))
    n = len(sym)
    P, S = s[:a], s[b:]
    L = a + k + len(S)
    need = sorted({"".join(p) for p in itertools.permutations(sym)} - window.permutations_in(P, n)
                  - window.permutations_in(S, n))
    pool = IDPool()
    x = [[pool.id(("x", i, c)) for c in sym] for i in range(k)]
    cls = []
    for i in range(k):
        cls.append(x[i])
        cls += [[-x[i][u], -x[i][v]] for u in range(n) for v in range(u + 1, n)]
    for q in need:
        ors = []
        for t in range(max(0, a - n + 1), min(L - n, a + k - 1) + 1):
            lits, ok = [], True
            for j in range(n):
                p = t + j
                if p < a:
                    ok = P[p] == q[j]
                elif p >= a + k:
                    ok = S[p - a - k] == q[j]
                else:
                    lits.append(x[p - a][sym.index(q[j])])
                if not ok:
                    break
            if ok:
                y = pool.id(("y", q, t))
                cls += [[-y, lit] for lit in lits]
                ors.append(y)
        if not ors:
            return False
        cls.append(ors)
    with Solver(name="cadical195", bootstrap_with=cls) as solver:
        return solver.solve()


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_replace_agrees_with_a_sat_model_at_five_symbols(seed):
    pytest.importorskip("pysat")
    rng = random.Random(seed)
    s = window.greedy(5, rng)
    for a, b in windows(s, rng, 6, 10, 17):
        k = b - a
        while k > 0 and window.replace(s, a, b, k - 1) is not None:
            k -= 1
        assert sat_middle(s, a, b, k)
        if k > 0:
            assert not sat_middle(s, a, b, k - 1), (s, a, b, k)


def test_no_shorter_middle_below_a_length_that_has_none():
    # the sweep shortens a window one letter at a time while that works; check that no length below one that has
    # no middle has one, for every length of random windows
    for n, lo, hi in ((4, 3, 12), (5, 6, 18)):
        for seed in range(1, 4):
            rng = random.Random(seed)
            s = window.greedy(n, rng)
            for a, b in windows(s, rng, 10, lo, hi):
                feasible = [window.replace(s, a, b, k) is not None for k in range(b - a + 1)]
                assert feasible[b - a]
                first_none = next((k for k in range(b - a, -1, -1) if not feasible[k]), None)
                if first_none is not None:
                    assert not any(feasible[:first_none]), (n, seed, a, b, feasible)


def test_greedy_strings_are_superpermutations_and_come_out_again():
    for n in (3, 4, 5, 6):
        one = [window.greedy(n, random.Random(7)) for _ in range(2)]
        assert one[0] == one[1] and holds_all(one[0], n)


def test_sweep_keeps_every_permutation_and_ends_where_no_window_shortens():
    rng = random.Random(1)
    for n, w in ((4, 8), (5, 12)):
        for _ in range(4):
            s0 = window.greedy(n, rng)
            s, passes, gains, timeouts = window.sweep(s0, w, 3, 30)
            assert holds_all(s, n) and timeouts == 0
            assert len(s0) - len(s) == sum(gains) and gains[-1] == 0 and passes == len(gains)
            again = window.sweep(s, w, 3, 30)
            assert again[0] == s and again[2] == [0]


def test_a_timeout_is_raised_and_counted():
    rng = random.Random(1)
    s = window.greedy(5, rng)
    with pytest.raises(window.Timeout):
        window.replace(s, 20, 60, 39, time.time() - 1)
    t, passes, gains, timeouts = window.sweep(s, 40, 40, 0.0)
    assert t == s and timeouts > 0


def test_the_cli_writes_one_line_per_string_and_skips_done_ones(tmp_path):
    import json

    out = tmp_path / "g.jsonl"
    window.main(["4", "1", "3", "8", "3", "5", str(out)])
    rows = [json.loads(line) for line in out.read_text().splitlines()]
    assert [r["index"] for r in rows] == [0, 1, 2]
    window.main(["4", "1", "3", "8", "3", "5", str(out)])
    assert len(out.read_text().splitlines()) == 3
    starts = tmp_path / "starts.txt"
    starts.write_text("\n".join(r["end_string"] for r in rows) + "\n")
    out2 = tmp_path / "f.jsonl"
    window.main(["file", str(starts), "8", "3", "5", str(out2)])
    rows2 = [json.loads(line) for line in out2.read_text().splitlines()]
    assert [r["source"] for r in rows2] == ["starts.txt"] * 3 and all(r["seed"] is None for r in rows2)
    assert [r["end_string"] for r in rows2] == [r["end_string"] for r in rows]
