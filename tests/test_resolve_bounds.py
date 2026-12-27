"""Brute force the assignment relaxation, not just the unconstrained minimum."""
from itertools import permutations

import numpy as np
import pytest

pytest.importorskip("ortools")

from superperm import hamiltonian_route, route_length
from superperm.constructions import recursive_superperm
from superperm.graph import overlap_graph
from superperm.resolve_bounds import assignment_arc_bounds, region_join_costs


def test_every_forced_assignment_arc():
    rng = np.random.default_rng(112)
    for k in range(1, 7):
        for _ in range(24):
            cost = rng.integers(1, 8, size=(k, k))
            lower, forced = assignment_arc_bounds(cost)
            full = np.zeros((k + 1, k + 1), dtype=int)
            full[:k, :k] = cost
            expected = np.full_like(full, 10**6)
            for p in permutations(range(k + 1)):
                if any(i == p[i] for i in range(k + 1)):
                    continue
                val = full[np.arange(k + 1), p].sum()
                expected[np.arange(k + 1), p] = np.minimum(expected[np.arange(k + 1), p], val)
            offdiag = ~np.eye(k + 1, dtype=bool)
            assert lower == expected.min()
            np.testing.assert_array_equal(expected[offdiag], forced[offdiag])


def test_path_bounds_and_dummy_endpoints():
    # Directed weights with cheaper disconnected cycles: a relaxation, not
    # an exact Hamiltonian path minimum.
    cost = np.array([[0, 1, 6, 6, 6, 6],
                     [1, 0, 6, 6, 6, 6],
                     [6, 6, 0, 1, 6, 6],
                     [6, 6, 1, 0, 6, 6],
                     [6, 6, 6, 6, 0, 1],
                     [6, 6, 6, 6, 1, 0]])
    lower, forced = assignment_arc_bounds(cost)
    vals = []
    k = len(cost)
    for p in permutations(range(k)):
        val = int(cost[p[:-1], p[1:]].sum())
        vals.append(val)
        assert lower <= val
        assert forced[k, p[0]] <= val and forced[p[-1], k] <= val
        assert np.all(forced[p[:-1], p[1:]] <= val)
    assert lower < min(vals)


def test_region_join_budget():
    r = hamiltonian_route(recursive_superperm(4), 4)
    W = overlap_graph(4)
    rng = np.random.default_rng(303)
    for _ in range(20):
        free = rng.integers(0, 2, size=len(r)).astype(bool)
        c, current = region_join_costs(r, free, 4)
        # Outside-to-outside successive steps are precisely those hidden
        # inside fixed fragments; all other consecutive steps are joins.
        split = free[r[:-1]] | free[r[1:]]
        assert current == W[r[:-1], r[1:]][split].sum()
        assert len(c) == 1 + int(split.sum())
        assert route_length(r, 4) - 4 == current + W[r[:-1], r[1:]][~split].sum()
    for free in (np.zeros(len(r), bool), np.ones(len(r), bool)):
        c, cur = region_join_costs(r, free, 4)
        lower, forced = assignment_arc_bounds(c)
        assert lower <= cur
        assert forced[-1, 0] <= cur and forced[len(c) - 1, -1] <= cur


def test_invalid_costs():
    for c in ([], [[1, 2]], [[-1]], [[1.2]]):
        with pytest.raises(ValueError):
            assignment_arc_bounds(c)


def test_optional_circuit_decision():
    from experiments.resolve_assignment_bound import path_decision

    # Capped domain is empty at budget 2; unrestricted path 0,1,2 costs 2.
    # Use a lower cap than in the seven-symbol pilot to exercise both paths.
    c = np.array([[0, 1, 7], [7, 0, 1], [7, 7, 0]])
    lower, forced = assignment_arc_bounds(c)
    assert lower == 2
    assert path_decision(c, 2, forced, 0, 5)["status"] == "INFEASIBLE"
    ans = path_decision(c, 2, forced, 7, 5)
    assert ans["status"] in ("OPTIMAL", "FEASIBLE")
    assert ans["node_order"] == [0, 1, 2] and ans["join_cost"] == 2
    assert path_decision(c, 1, forced, 7, 5)["status"] == "INFEASIBLE"
