"""Lagrangian bound for the exact region re-solve of issue 191 (issue 206).

The region model (`region.py`, and `region_walk/region_novel.py` of issue 197) bounds a region by the assignment
problem: every node gets one successor and one predecessor, with no subtour constraints.  That bound is weak by about
one letter per freed 1-cycle, since the assignment closes each freed 1-cycle on itself, and the SAT solver then has
to count its way to a proof (the half-hour time-outs of issues 199 and 202).

Every route must leave each proper set of nodes at least once (a subtour constraint).  `bound` moves such constraints
into the costs with multipliers lam >= 0 (Lagrangian relaxation):

    L(lam) = min over assignments x of  sum_(u,v) (w(u, v) - sum of lam[S] over the sets S that (u, v) leaves) x(u, v)
                                        + sum_S lam[S]

is at most the cost of every route, for any lam >= 0 (a route leaves every set at least once).  The multipliers are
raised by subgradient steps (Polyak's step towards budget + 1, its factor halved after 20 steps without a better
bound), one assignment problem a step, until the bound passes the budget or reaches `stop`.  The sets: each freed
1-cycle (`exit_sets`; whole freed 2-cycles on request) and, if `grow`, the node set of every cycle of an assignment
met along the way (constraints of the Held-Karp kind).  The bound is computed exactly in the end:
multipliers rounded down to multiples of 1/SCALE, integer costs, an integer assignment.  A bound above the budget
proves that no route of the region fits the budget.  Otherwise a route's cost is at least the bound plus the reduced
costs of its joins (from the potentials of that last assignment), so a join whose reduced cost exceeds the room
`budget - bound` cannot be in any route that fits, and the reduced costs of a route's joins add up to at most the
room.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import region as R  # noqa: E402

try:  # the subgradient steps run compiled when numba is there, with the same numbers (see `bound`)
    import numba
    import numpy as np
except ImportError:  # pragma: no cover
    numba = None

SCALE = 1 << 20
HUGE = 10 ** 15


def hungarian(cost: list) -> tuple:
    """Min-cost assignment of a square matrix (Hungarian method with potentials, as `region.assignment`) ->
    (value, row potentials, column potentials, column of each row).  Exact for integer costs."""
    m = len(cost)
    big = float("inf")
    u, v, p, way = [0] * (m + 1), [0] * (m + 1), [0] * (m + 1), [0] * (m + 1)
    for i in range(1, m + 1):
        p[0], j0 = i, 0
        minv, used = [big] * (m + 1), [False] * (m + 1)
        while True:
            used[j0] = True
            i0, delta, j1 = p[j0], big, 0
            row, ui0 = cost[i0 - 1], u[i0]
            for j in range(1, m + 1):
                if not used[j]:
                    cur = row[j - 1] - ui0 - v[j]
                    if cur < minv[j]:
                        minv[j], way[j] = cur, j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(m + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    col = [0] * m
    for j in range(1, m + 1):
        col[p[j] - 1] = j - 1
    return -v[0], u[1:], v[1:], col


if numba is not None:
    @numba.njit(cache=True)
    def _hungarian_compiled(cost):  # pragma: no cover (compiled)
        """`hungarian` on a float matrix, step for step the same operations in the same order, so the same numbers:
        -> (value, column of each row)."""
        m = cost.shape[0]
        big = np.inf
        u = np.zeros(m + 1)
        v = np.zeros(m + 1)
        p = np.zeros(m + 1, np.int64)
        way = np.zeros(m + 1, np.int64)
        minv = np.empty(m + 1)
        used = np.empty(m + 1, np.bool_)
        for i in range(1, m + 1):
            p[0] = i
            j0 = 0
            minv[:] = big
            used[:] = False
            while True:
                used[j0] = True
                i0 = p[j0]
                delta = big
                j1 = 0
                ui0 = u[i0]
                for j in range(1, m + 1):
                    if not used[j]:
                        cur = cost[i0 - 1, j - 1] - ui0 - v[j]
                        if cur < minv[j]:
                            minv[j] = cur
                            way[j] = j0
                        if minv[j] < delta:
                            delta = minv[j]
                            j1 = j
                for j in range(m + 1):
                    if used[j]:
                        u[p[j]] += delta
                        v[j] -= delta
                    else:
                        minv[j] -= delta
                j0 = j1
                if p[j0] == 0:
                    break
            while True:
                j1 = way[j0]
                p[j0] = p[j1]
                j0 = j1
                if j0 == 0:
                    break
        col = np.zeros(m, np.int64)
        for j in range(1, m + 1):
            col[p[j] - 1] = j - 1
        return -v[0], col

    @numba.njit(cache=True)
    def _hungarian_exact(cost):  # pragma: no cover (compiled)
        """`hungarian` on an integer matrix (exact; a large number stands for infinity, which only columns no path
        reaches keep) -> (value, row potentials, column potentials)."""
        m = cost.shape[0]
        big = np.int64(1) << 62
        u = np.zeros(m + 1, np.int64)
        v = np.zeros(m + 1, np.int64)
        p = np.zeros(m + 1, np.int64)
        way = np.zeros(m + 1, np.int64)
        minv = np.empty(m + 1, np.int64)
        used = np.empty(m + 1, np.bool_)
        for i in range(1, m + 1):
            p[0] = i
            j0 = 0
            minv[:] = big
            used[:] = False
            while True:
                used[j0] = True
                i0 = p[j0]
                delta = big
                j1 = 0
                ui0 = u[i0]
                for j in range(1, m + 1):
                    if not used[j]:
                        cur = cost[i0 - 1, j - 1] - ui0 - v[j]
                        if cur < minv[j]:
                            minv[j] = cur
                            way[j] = j0
                        if minv[j] < delta:
                            delta = minv[j]
                            j1 = j
                for j in range(m + 1):
                    if used[j]:
                        u[p[j]] += delta
                        v[j] -= delta
                    else:
                        minv[j] -= delta
                j0 = j1
                if p[j0] == 0:
                    break
            while True:
                j1 = way[j0]
                p[j0] = p[j1]
                j0 = j1
                if j0 == 0:
                    break
        return -v[0], u[1:].copy(), v[1:].copy()

    @numba.njit(cache=True)
    def _penalties(pe, pk, lam, joins):  # pragma: no cover (compiled)
        """For each join, the sum of the multipliers of the sets it leaves, added as Python's `sum` adds floats
        (Neumaier's compensated sum, Python 3.12 and later) in the order of the pairs."""
        s = np.zeros(joins)
        c = np.zeros(joins)
        first = np.ones(joins, np.bool_)
        for i in range(len(pe)):
            e = pe[i]
            x = lam[pk[i]]
            if first[e]:
                s[e] = 0.0 + x
                first[e] = False
            else:
                t = s[e] + x
                if abs(s[e]) >= abs(x):
                    c[e] += (s[e] - t) + x
                else:
                    c[e] += (x - t) + s[e]
                s[e] = t
        for e in range(joins):
            if c[e] != 0.0 and np.isfinite(c[e]):
                s[e] += c[e]
        return s


class _Steps:
    """The costs and subgradients of the subgradient steps with numpy and the compiled assignment.  Every number is
    the one the plain code computes: a join's penalty adds the multipliers of the sets it leaves in the order of the
    sets, as `sum` does (`_penalties`; a set's pairs come after those of earlier sets), the assignment is `hungarian`
    compiled, and the remaining steps of `bound` stay plain Python.  `tests/test_lagrange.py` compares the two."""

    def __init__(self, m: int, w_of: dict):
        self.m = m
        joins = list(w_of.items())
        self.eu = np.array([u for (u, _), _ in joins], np.int64)
        self.ev = np.array([v for (_, v), _ in joins], np.int64)
        self.ew = np.array([float(w) for _, w in joins])
        self.base = np.full((m + 1, m + 1), float(HUGE))
        self.out = [[] for _ in range(m + 1)]
        for e, ((u, v), _) in enumerate(joins):
            self.out[u].append((e, v))
        self.pe, self.pk = [], []
        self.sets = 0

    def add(self, s) -> None:
        """Pairs (join, set) for the joins that leave the next set `s`."""
        for u in s:
            for e, v in self.out[u]:
                if v not in s:
                    self.pe.append(e)
                    self.pk.append(self.sets)
        self.sets += 1

    def step(self, lam: list) -> tuple:
        """-> (value of the assignment, column of each row, subgradients 1 - (times the assignment leaves the set))."""
        pe, pk = np.array(self.pe, np.int64), np.array(self.pk, np.int64)
        pen = _penalties(pe, pk, np.array(lam, dtype=float), len(self.ew))
        cost = self.base.copy()
        cost[self.eu, self.ev] = self.ew - pen
        val, col = _hungarian_compiled(cost)
        chosen = col[self.eu] == self.ev
        assert int(chosen.sum()) == self.m + 1, "the assignment took a missing join"
        g = 1.0 - np.bincount(pk[chosen[pe]], minlength=self.sets)
        return float(val), col.tolist(), g.tolist()

    def exact(self, sets: int, li: list) -> tuple:
        """The exact end of `bound` for the first `sets` sets and integer multipliers `li`, in integers as the plain
        code: -> (assignment value, row potentials, column potentials, costs of the joins), all Python ints."""
        pe, pk = np.array(self.pe, np.int64), np.array(self.pk, np.int64)
        keep = pk < sets
        pen = np.zeros(len(self.ew), np.int64)
        np.add.at(pen, pe[keep], np.array(li, np.int64)[pk[keep]])
        cost = np.full((self.m + 1, self.m + 1), HUGE, np.int64)
        cost[self.eu, self.ev] = self.ew.astype(np.int64) * SCALE - pen
        val, ru, rv = _hungarian_exact(cost)
        return int(val), ru.tolist(), rv.tolist(), cost[self.eu, self.ev].tolist()


def exit_sets(nodes: list, free_cycles: set, two: bool = False) -> list:
    """Node sets every route must leave: the nodes of each freed 1-cycle and, with `two`, the nodes of each 2-cycle
    whose n-1 1-cycles are all freed.  `region.two_cycle(p)` names the 2-cycle of the weight-2 step leaving p, one
    source in each of its n-1 1-cycles, so the 1-cycles are grouped by it (Codex's grouping, PR #209).  The runs of
    issue 206 used the 1-cycles only (`two` False): whole 2-cycles changed the bounds little where tried."""
    one, groups = {}, {}
    for v, nd in enumerate(nodes):
        if len(nd) == 1 and R.one_cycle(nd[0]) in free_cycles:
            c = R.one_cycle(nd[0])
            one.setdefault(c, set()).add(v)
            groups.setdefault(R.two_cycle(nd[0]), set()).add(c)
    sets = [frozenset(s) for s in one.values()]
    if two:
        n = len(nodes[0][0])
        sets += [frozenset().union(*(one[c] for c in cs)) for cs in groups.values() if len(cs) == n - 1]
    return sets


def _costs(m: int, w_of: dict, sets: list, lam: list, scale: int = 1) -> list:
    member = [[] for _ in range(m + 1)]
    for k, s in enumerate(sets):
        for v in s:
            member[v].append(k)
    cost = [[HUGE] * (m + 1) for _ in range(m + 1)]
    for (u, v), w in w_of.items():
        cost[u][v] = w * scale - sum(lam[k] for k in member[u] if v not in sets[k])
    return cost


def bound(m: int, w_of: dict, budget: int, sets: list, steps: int = 1000, theta: float = 2.0,
          patience: int = 20, grow: bool = True, stop: float | None = None, fast: bool | None = None) -> dict:
    """Lagrangian bound of a region model: nodes 0..m-1 and the dummy node m, joins `w_of` {(u, v): letters}.
    Subgradient steps towards budget + 1; the step factor `theta` halves after `patience` steps without a better
    bound, and the search stops at `steps` steps, at a bound above the budget, once theta is below 1e-4, or at a
    bound of `stop` (the cost of a route known to fit, which no bound can pass).
    -> dict(proved: bound > budget, bound: exact bound as a float, value: exact bound times SCALE, room: (budget -
    bound) times SCALE, reduced: {join: reduced cost times SCALE}, sets: number of sets, steps: steps taken).
    `fast` (default) runs the steps and the exact end with `_Steps`, compiled, with the same numbers as the plain
    code and tens of times faster; with `fast=False`, or without numba, the plain code runs."""
    sets = list(sets)
    known = set(sets)
    lam = [0.0] * len(sets)
    best, best_lam, best_sets, since = -math.inf, [], [], 0
    it = 0
    fast = numba is not None and fast is not False  # the compiled path needs numba; without it, the plain one
    if fast:
        steps_of = _Steps(m, w_of)
        for s in sets:
            steps_of.add(s)
    for it in range(1, steps + 1):
        if fast:
            val, col, g = steps_of.step(lam)
        else:
            val, _, _, col = hungarian(_costs(m, w_of, sets, lam))
        value = val + sum(lam)
        if value > best + 1e-9:
            best, best_lam, best_sets, since = value, list(lam), list(sets), 0
        else:
            since += 1
            if since >= patience:
                theta, since = theta / 2, 0
        if best > budget + 1e-6 or theta < 1e-4 or (stop is not None and best >= stop - 1e-9):
            break
        if not fast:
            g = [1.0] * len(sets)
            for k, s in enumerate(sets):
                g[k] -= sum(1 for u in s if col[u] not in s)
        if grow:
            seen = set()
            for start in range(m + 1):
                if start in seen:
                    continue
                cyc, u = [], start
                while u not in seen:
                    seen.add(u)
                    cyc.append(u)
                    u = col[u]
                c = frozenset(cyc)
                if m not in c and c not in known:
                    known.add(c)
                    sets.append(c)
                    lam.append(0.0)
                    g.append(1.0 - sum(1 for u in c if col[u] not in c))
                    if fast:
                        steps_of.add(c)
        norm = sum(x * x for x in g)
        if norm == 0:
            break
        t = theta * (budget + 1 - value) / norm
        lam = [max(0.0, lk + t * gk) for lk, gk in zip(lam, g)]
    # exact: multipliers rounded down to multiples of 1/SCALE, integer costs and assignment
    li = [int(x * SCALE) for x in best_lam]
    if fast:
        val, ru, rv, costs = steps_of.exact(len(best_sets), li)
        reduced = {(u, v): c - ru[u] - rv[v] for (u, v), c in zip(w_of, costs)}
    else:
        cost = _costs(m, w_of, best_sets, li, SCALE)
        val, ru, rv, _ = hungarian(cost)
        reduced = {(u, v): cost[u][v] - ru[u] - rv[v] for (u, v) in w_of}
    assert sum(ru) + sum(rv) == val
    exact = val + sum(li)
    assert all(r >= 0 for r in reduced.values())
    return dict(proved=exact > budget * SCALE, bound=exact / SCALE, value=exact, room=budget * SCALE - exact,
                reduced=reduced, sets=len(best_sets), steps=it)
