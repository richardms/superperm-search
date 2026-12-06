import math
import random
from itertools import permutations
from pathlib import Path

import numpy as np
import pytest

from superperm import (all_perms, evaluate, hamiltonian_route, overlap_graph, perm_to_str, rank,
                       route_length, route_to_string, string_to_route)

DATA = Path(__file__).resolve().parent.parent / "data"
EGAN = (DATA / "egan_7_5906.txt").read_text().strip()
MINIMAL = {1: 1, 2: 3, 3: 9, 4: 33, 5: 153}


def recursive_superperm(n: int) -> str:
    """The classic recursive construction, length 1! + 2! + ... + n!."""
    if n == 1:
        return "1"
    prev, out, seen = recursive_superperm(n - 1), "", set()
    for i in range(len(prev) - n + 2):
        w = prev[i:i + n - 1]
        if len(set(w)) == n - 1 and w not in seen:
            seen.add(w)
            piece = w + str(n) + w
            k = next(k for k in range(min(len(out), len(piece)), -1, -1) if out.endswith(piece[:k]))
            out += piece[k:]
    return out


def slow_valid(s: str, n: int) -> bool:
    """Independent check with no shared code: plain substring search."""
    return all("".join(p) in s for p in permutations("1234567"[:n]))


def slow_weight(a: str, b: str) -> int:
    n = len(a)
    return n if a == b else next(k for k in range(1, n + 1) if a[k:] == b[:n - k])


# --- evaluator -------------------------------------------------------------

@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 6])
def test_recursive_construction_is_accepted(n):
    s = recursive_superperm(n)
    ev = evaluate(s, n)
    assert ev.valid and slow_valid(s, n)
    assert ev.length == sum(math.factorial(k) for k in range(1, n + 1))
    if n in MINIMAL:
        assert ev.length == MINIMAL[n]


def test_egan_baseline_is_accepted():
    ev = evaluate(EGAN)
    assert ev.valid and ev.length == 5906 and ev.found == 5040
    assert slow_valid(EGAN, 7)


def test_all_nine_egan_strings_are_accepted():
    lines = (DATA / "egan_7_5906_kernel_666646664466646666_all9.txt").read_text().split()
    assert len(lines) == 9 and len(set(lines)) == 9
    assert all(evaluate(s).valid and len(s) == 5906 for s in lines)


def test_damaged_strings_are_rejected():
    rng = random.Random(0)
    for _ in range(200):
        i = rng.randrange(len(EGAN))
        kind = rng.choice(["delete", "change"])
        if kind == "delete":
            s = EGAN[:i] + EGAN[i + 1:]
        else:
            s = EGAN[:i] + rng.choice([c for c in "1234567" if c != EGAN[i]]) + EGAN[i + 1:]
        ev = evaluate(s)
        assert ev.valid == slow_valid(s, 7)
        assert not ev.valid          # Egan's string has no spare permutation anywhere
        assert len(ev.missing) == 5040 - ev.found
    assert not evaluate(EGAN[:-1]).valid and not evaluate(EGAN[1:]).valid


def test_missing_permutations_are_named():
    ev = evaluate("123121", 3)   # holds 123, 231, 312, 121(not a perm) -> missing 132, 213, 321
    assert not ev.valid
    assert sorted(perm_to_str(i, 3) for i in ev.missing) == ["132", "213", "321"]
    assert ev.wasted == 1 and ev.repeats == 0


def test_bad_characters_raise():
    with pytest.raises(ValueError):
        evaluate("1234568")
    with pytest.raises(ValueError):
        evaluate("123x", 3)
    assert evaluate("123 121\n321", 3).valid     # whitespace is ignored


# --- graph -----------------------------------------------------------------

def test_perm_indexing():
    P = all_perms(7)
    assert P.shape == (5040, 7)
    assert perm_to_str(0, 7) == "1234567" and perm_to_str(5039, 7) == "7654321"
    assert all(rank(perm_to_str(i, 7)) == i for i in range(0, 5040, 37))


@pytest.mark.parametrize("n", [3, 4, 5])
def test_graph_matches_brute_force(n):
    W = overlap_graph(n)
    strs = [perm_to_str(i, n) for i in range(len(W))]
    for a in range(len(W)):
        for b in range(len(W)):
            assert W[a, b] == slow_weight(strs[a], strs[b])


def test_graph_n7():
    W = overlap_graph(7)
    assert W.shape == (5040, 5040) and W.dtype == np.uint8
    assert W.min() == 1 and W.max() == 7
    # every node has exactly k! edges of weight k for k = 1..6; the other 4,166 are weight 7
    expected = [0, 1, 2, 6, 24, 120, 720]
    for row in W[:: 97]:
        counts = np.bincount(row, minlength=8)
        assert list(counts[:7]) == expected and counts[7] == 4167   # 4166 + the diagonal
    # in-degrees match out-degrees
    assert (np.bincount(W[:, 1234], minlength=8)[:7] == expected).all()
    rng = random.Random(1)
    for _ in range(3000):
        a, b = rng.randrange(5040), rng.randrange(5040)
        assert W[a, b] == slow_weight(perm_to_str(a, 7), perm_to_str(b, 7))
    a = rank("1234567")
    assert W[a, rank("2345671")] == 1 and W[a, rank("3456721")] == 2 and W[a, rank("7654321")] == 6


def test_triangle_inequality_sample():
    W = overlap_graph(7).astype(np.int64)
    rng = np.random.default_rng(2)
    a, b, c = rng.integers(0, 5040, size=(3, 200_000))
    assert (W[a, c] <= W[a, b] + W[b, c])[a != c].all()


# --- route <-> string ------------------------------------------------------

def test_egan_round_trip():
    route = string_to_route(EGAN)
    assert len(route) == 5040 and len(set(route.tolist())) == 5040   # each permutation exactly once
    assert route_to_string(route) == EGAN
    assert route_length(route) == 5906
    assert (hamiltonian_route(EGAN) == route).all()


@pytest.mark.parametrize("n", [3, 4, 5, 6])
def test_round_trip_small(n):
    s = recursive_superperm(n)
    assert route_to_string(string_to_route(s, n), n) == s


def test_random_routes_round_trip():
    rng = np.random.default_rng(3)
    W = overlap_graph(7)
    for _ in range(20):
        route = rng.permutation(5040)
        s = route_to_string(route)
        assert len(s) == route_length(route) == 7 + int(W[route[:-1], route[1:]].sum(dtype=np.int64))
        assert evaluate(s).valid
        # the string may pass through extra permutations by accident, but the route is a subsequence
        back = iter(string_to_route(s).tolist())
        assert all(any(x == y for y in back) for x in route.tolist())
        assert len(route_to_string(hamiltonian_route(s))) <= len(s)


def test_slack_is_squeezed_out():
    padded = "11" + EGAN[:3000] + "7777777777" + EGAN[2994:] + "1"
    assert evaluate(padded).valid
    rebuilt = route_to_string(string_to_route(padded))
    assert evaluate(rebuilt).valid and len(rebuilt) < len(padded)
    tour = route_to_string(hamiltonian_route(padded))
    assert evaluate(tour).valid and len(tour) <= len(rebuilt)


def test_torch_matches_numpy():
    torch = pytest.importorskip("torch")
    from superperm import overlap_graph_torch, route_lengths_torch
    Wt = overlap_graph_torch(7)
    assert Wt.dtype == torch.uint8 and torch.equal(Wt, torch.from_numpy(overlap_graph(7).copy()))
    rng = np.random.default_rng(4)
    routes = np.stack([string_to_route(EGAN)] + [rng.permutation(5040) for _ in range(7)])
    lengths = route_lengths_torch(torch.from_numpy(routes), Wt)
    assert lengths.tolist() == [route_length(r) for r in routes] and lengths[0] == 5906
