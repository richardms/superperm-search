"""Exact common-adjacency recombination of two labelled Hamiltonian routes.

A restricted neighbourhood for path relinking (#199), not a global
superpermutation search. No live search state or corpus is modified.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import factorial
from time import monotonic

from ortools.sat.python import cp_model

from .corpus import canonical


def first_route(word: str, n: int) -> tuple[str, ...]:
    """First-occurrence order; other spelling orders may exist (#198)."""
    if n < 1 or len(set(word)) != n:
        raise ValueError("expected a word on n symbols")
    route = tuple(dict.fromkeys(word[i:i+n] for i in range(len(word)-n+1)
                                if len(set(word[i:i+n])) == n))
    if len(route) != factorial(n):
        raise ValueError("word is not a superpermutation")
    return route


def weight(a: str, b: str) -> int:
    return next((k for k in range(1, len(a)) if a[k:] == b[:len(a)-k]), len(a))


def render(route) -> str:
    return route[0] + "".join(b[-weight(a, b):] for a, b in zip(route, route[1:]))


def common_fragments(a, b):
    """Partition A into maximal chains with every directed edge also in B.

    Both routes must contain each of the same distinct permutations once.
    Any order of the fragments preserves all of the shared adjacencies;
    conversely every route preserving those adjacencies is such an order.
    """
    a, b = tuple(a), tuple(b)
    if not a or len(set(a)) != len(a) or len(set(b)) != len(b) or set(a) != set(b):
        raise ValueError("routes must have the same distinct nodes")
    succ = dict(zip(b, b[1:]))
    fragments = [[a[0]]]
    for p, q in zip(a, a[1:]):
        if succ.get(p) != q:
            fragments.append([])
        fragments[-1].append(q)
    return tuple(tuple(f) for f in fragments)


@dataclass(frozen=True)
class SearchResult:
    status: str            # none (proved), novel (verified), time (undecided)
    nodes: int
    archived_tours: int
    word: str | None = None


def search(a, b, archive, target: int, max_join: int = 4,
           seconds: float = 60.0) -> SearchResult:
    """Search all orders of the common fragments, up to target letters.

    archive contains canonical words (not route IDs). Every archived
    returned tour is blocked exactly, including its dummy start/end arcs.
    A novel result is relative to this archive only. A timeout is never
    an exclusion. The join cap applies to fragment boundaries only; a cap >= n allows
    every possible boundary.
    """
    t0 = monotonic()
    fragments = common_fragments(a, b)
    n = len(fragments[0][0])
    alphabet = set(fragments[0][0])
    if (n < 1 or len(alphabet) != n or sum(map(len, fragments)) != factorial(n)
            or any(len(p) != n or set(p) != alphabet for f in fragments for p in f)):
        raise ValueError("parents must be Hamiltonian permutation routes")
    if max_join < 1 or seconds <= 0:
        raise ValueError("invalid join cap or time budget")
    archived = set(archive)
    fixed = n + sum(weight(p, q) for f in fragments for p, q in zip(f, f[1:]))
    m = len(fragments)
    dummy = m
    budget = target - fixed
    if budget < m - 1:
        return SearchResult("none", m, 0)
    model = cp_model.CpModel()
    arc = {}
    terms = []
    for i, f in enumerate(fragments):
        for j, g in enumerate(fragments):
            if i != j:
                w = weight(f[-1], g[0])
                if w <= max_join and w <= budget - (m - 2):
                    arc[i, j] = model.NewBoolVar(f"a{i}_{j}")
                    terms.append(w * arc[i, j])
        arc[dummy, i] = model.NewBoolVar(f"start{i}")
        arc[i, dummy] = model.NewBoolVar(f"end{i}")
    model.AddCircuit([(i, j, lit) for (i, j), lit in arc.items()])
    model.Add(sum(terms) <= budget)
    solver = cp_model.CpSolver()
    solver.parameters.num_workers = 1
    count = 0
    while True:
        remaining = seconds - (monotonic() - t0)
        if remaining <= 0:
            return SearchResult("time", m, count)
        solver.parameters.max_time_in_seconds = remaining
        status = solver.Solve(model)
        if status == cp_model.INFEASIBLE:
            return SearchResult("none", m, count)
        if status == cp_model.UNKNOWN:
            return SearchResult("time", m, count)
        if status not in (cp_model.FEASIBLE, cp_model.OPTIMAL):
            raise RuntimeError(f"unexpected CP-SAT status {solver.StatusName(status)}")
        chosen = [(i, j) for (i, j), lit in arc.items() if solver.Value(lit)]
        succ = dict(chosen)
        order = []
        i = succ[dummy]
        while i != dummy:
            order.append(i)
            i = succ[i]
        if len(order) != m or len(set(order)) != m:
            raise RuntimeError("solver returned an incomplete tour")
        route = tuple(p for i in order for p in fragments[i])
        word = render(route)
        if len(word) > target:
            raise RuntimeError("solver returned an over-budget word")
        first_route(word, n)  # explicit coverage check, even under python -O
        if canonical(word) not in archived:
            return SearchResult("novel", m, count, word)
        model.AddBoolOr([arc[e].Not() for e in chosen])
        count += 1
