"""Exact assignment relaxation for region re-solves (issue #191).

Each real node is a freed permutation or a fixed fragment. Add a dummy node
with zero-cost arcs to/from the real nodes so every Hamiltonian path is an
assignment (a directed cycle cover including the dummy). The assignment
need not be connected: its minimum is a lower bound, not a path witness.

An optimal assignment p maps row i to column p[i]. Define
D[i,j] = C[i,p[j]] - C[i,p[i]]. Every other assignment is a disjoint union
of exchange cycles in D; optimality of p makes every cycle nonnegative.
Forcing arc (i,p[j]) requires a cycle containing i->j. The minimum such
cycle is D[i,j] plus a shortest path j->i; leave all other rows unchanged.
Thus L+D[i,j]+dist[j,i] is the exact minimum assignment cost with this
arc forced. It is a lower bound for a Hamiltonian path using that arc.

For a shortening budget B, reject the region if L > B, or omit any arc
with bound > B. Costs include ALL weights, not just 1..4. In particular,
if every weight >=5 arc can be omitted, a completed capped solve is exact
for this region's fixed-fragment domain. Otherwise heavy arcs remain
unresolved. This is not a global superpermutation restriction.

O(k^3) time and O(k^2) memory for k nodes; opt-in, not on the live solver's
path. The dense integer Floyd-Warshall retains zero and negative arcs.
"""
from __future__ import annotations

import numpy as np
from ortools.graph.python import linear_sum_assignment

from .graph import overlap_graph


def region_join_costs(route, free, n: int = 7):
    """Full join costs and current join cost for the resolve_region nodes.

    Fixed internal fragment costs and the initial n letters cancel in a
    shortening test, so the improving join budget is current - 1. The
    diagonal is ignored by the assignment routine.
    """
    route = np.asarray(route, dtype=np.int64)
    free = np.asarray(free, dtype=bool)
    if route.ndim != 1 or len(route) == 0:
        raise ValueError("expected a nonempty route")
    entries, exits = [], []
    i = 0
    while i < len(route):
        j = i + 1
        if not free[route[i]]:
            while j < len(route) and not free[route[j]]:
                j += 1
        entries.append(route[i])
        exits.append(route[j - 1])
        i = j
    costs = overlap_graph(n)[np.ix_(exits, entries)].astype(np.int64)
    idx = np.arange(len(entries) - 1)
    return costs, int(costs[idx, idx + 1].sum())


def assignment_arc_bounds(cost):
    """Return (L, forced) for real join matrix cost, including dummy last.

    forced[a,b] lower-bounds paths using arc a->b (dummy->b starts at b,
    a->dummy ends at a). Diagonal arcs are forbidden and must be ignored.
    No claim that a path achieving the bound exists.
    """
    cost = np.asarray(cost)
    if cost.ndim != 2 or cost.shape[0] != cost.shape[1] or not len(cost):
        raise ValueError("expected a nonempty square cost matrix")
    if cost.dtype.kind not in "iu" or np.any(cost < 0):
        raise ValueError("expected nonnegative integer costs")
    k = len(cost)
    # A diagonal arc must be strictly dearer than any real path. Keep
    # arithmetic in a conservative range for the solver and Floyd-Warshall.
    sentinel = (k + 1) * int(cost.max()) + 1
    if sentinel >= 2**40:
        raise ValueError("cost too large")
    c = np.zeros((k + 1, k + 1), dtype=np.int64)
    c[:k, :k] = cost
    np.fill_diagonal(c, sentinel)
    rows, cols = np.indices(c.shape, dtype=np.int32)
    solver = linear_sum_assignment.SimpleLinearSumAssignment()
    solver.add_arcs_with_cost(rows.ravel(), cols.ravel(), c.ravel())
    if solver.solve() != solver.OPTIMAL:
        raise RuntimeError("assignment solver did not return an optimum")
    p = np.array([solver.right_mate(i) for i in range(k + 1)])
    base = c[np.arange(k + 1), p]
    lower = int(base.sum())
    assert lower == solver.optimal_cost() and lower < sentinel
    d = c[:, p] - base[:, None]
    dist = d.copy()
    for j in range(len(d)):
        dist = np.minimum(dist, dist[:, j, None] + dist[None, j, :])
    assert np.all(np.diag(dist) == 0)
    forced = np.empty_like(d)
    forced[:, p] = lower + d + dist.T
    return lower, forced
