"""Checks of #223's small disconnected-region pilot and integer proof replay."""
import collections
import hashlib
import itertools
import json
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

pytest.importorskip("pysat")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments/region_walk"))
import disconnected_region_pilot as pilot  # noqa: E402

ROWS = ROOT / "data/region_walk/disconnected_75_pilot.jsonl"


def rows():
    return [json.loads(line) for line in ROWS.read_text().splitlines()]


def connected(vertices, nb):
    remaining = set(vertices)
    queue = [remaining.pop()]
    for u in queue:
        more = nb[u] & remaining
        remaining -= more
        queue.extend(sorted(more))
    return not remaining


def test_shapes_and_ledger():
    nb = pilot.sweep.R.neighbours(7)
    word = pilot.sweep.RL.published()[0]
    all_perms = {"".join(p) for p in itertools.permutations("1234567")}
    assert all_perms <= {word[i:i+7] for i in range(len(word) - 6)}
    assert len(word) == 5905
    expected = [(a, b, sorted(left), sorted(right)) for a, b, left, right in pilot.separated_pairs(nb)]
    data = rows()
    assert len(data) == 4
    assert [(r["a"], r["b"], r["left"], r["right"]) for r in data] == expected
    assert len({frozenset(r["left"] + r["right"]) for r in data}) == 4
    for r in data:
        left, right = set(r["left"]), set(r["right"])
        assert len(left) == len(right) == 75
        assert connected(left, nb) and connected(right, nb)
        assert not left & right and not any(nb[v] & right for v in left)
        assert r["parent"] == hashlib.sha256(word.encode()).hexdigest()
        assert (r["seed"], r["cap"], r["target"], r["forbidden"]) == (1, 4, 5904, 0)
        assert r["status"] == "none" and r["found"] == []
        assert r["by"] == "lagrange" and r["proved"] and r["bound"] > r["budget"]


def test_planned_connected_unions_are_different_shapes():
    S = pilot.sweep
    nb = S.R.neighbours(7)
    seeds = sorted(nb)
    a = [S.region_of(c, 75, nb) for c in seeds[::90]]
    unions = [u | v for u, v in itertools.combinations(a, 2)]
    assert len({frozenset(s) for s in unions}) == 28
    assert min(map(len, unions)) == 116 and max(map(len, unions)) == 150
    assert all(connected(s, nb) for s in unions)
    single = [S.region_of(c, k, nb) for k, e in [(100, 10), (150, 30)] for c in seeds[::e]]
    assert not any(s <= t or t <= s for s in unions for t in single)
    for s in a:
        allowed = set(nb) - s - set.union(*(nb[v] for v in s))
        assert 252 <= len(allowed) <= 272 and connected(allowed, nb)


def weight(a, b):
    return next((i for i in range(1, 7) if a[i:] == b[:-i]), 7)


@pytest.mark.parametrize("index", range(4))
def test_replay_and_check_integer_dual(index):
    """Capture the exact end's potentials and check every independently enumerated cap-4 arc."""
    pytest.importorskip("numba")
    S = pilot.sweep
    L = S.N.L
    route = S.R.route_of(S.RL.published()[0], 7)
    r = rows()[index]
    free = set(r["left"] + r["right"])
    nodes = S.R.pieces(route, free)
    m = len(nodes)
    inner = sum(weight(a, b) for nd in nodes for a, b in zip(nd, nd[1:]))
    budget = 5904 - 7 - inner
    assert (m, budget) == (r["nodes"], r["budget"])
    added, cert = [], []
    original_add, original_exact = L._Steps.add, L._Steps.exact

    def capture_add(self, members):
        added.append(frozenset(members))
        return original_add(self, members)

    def capture_exact(self, count, multipliers):
        value, u, v, costs = original_exact(self, count, multipliers)
        cert.append((value, u, v, list(zip(added[:count], multipliers))))
        return value, u, v, costs

    with patch.object(L._Steps, "add", capture_add), patch.object(L._Steps, "exact", capture_exact):
        replay = S.one(route, free, 5904, 60)
    assert replay["status"] == "none" and replay["by"] == "lagrange"
    assert replay["bound"] == r["bound"]
    assert len(cert) == 1
    value, u, v, cuts = cert[0]
    assert len(u) == len(v) == m + 1
    assert all(type(i) is int for i in u + v)
    assert all(0 < len(s) < m + 1 and min(s) >= 0 and max(s) <= m
               and type(mu) is int and mu >= 0 for s, mu in cuts)
    # Exit every proper nonempty cut at least once; all row/column degrees = 1.
    scale = 1 << 20
    numerator = sum(u) + sum(v) + sum(mu for _, mu in cuts)
    assert sum(u) + sum(v) == value
    assert numerator > scale * budget and numerator / scale == r["bound"]
    members = collections.defaultdict(list)
    for cut, mu in cuts:
        if mu:
            for i in cut:
                members[i].append((cut, mu))
    for i, j in itertools.permutations(range(m + 1), 2):
        w = 0 if m in (i, j) else weight(nodes[i][-1], nodes[j][0])
        if w <= 4:
            assert u[i] + v[j] + sum(mu for cut, mu in members[i] if j not in cut) <= scale * w
