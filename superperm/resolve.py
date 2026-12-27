"""Region re-solving: large-neighbourhood search over routes with an exact solver.

Take the best known route. Free a region (a set of whole 1-cycles): every
permutation in it may be re-ordered and re-attached in any way. Everything
outside the region keeps its order, as fixed fragments that may themselves be
re-ordered relative to each other. The cheapest route through the freed
permutations and the fragments is then found with OR-Tools CP-SAT (a circuit
constraint over all steps of weight <= max_weight).

Nothing here knows about kernels, trees or 2-cycles: any step of weight 1..4 is
allowed, including the ones the kernel method never uses (other weight-3 and
weight-4 arrangements, and steps that pass over an already-visited permutation).
So an improvement found here may lie outside the kernel family.

If the solver proves optimality with no improvement, the fixed-fragment
neighbourhood is locally optimal within the max_weight join cap. Heavier
joins are not ruled out unless separately proved unnecessary.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
from ortools.sat.python import cp_model

from .graph import overlap_graph
from .kernel import tables
from .route import route_length


@dataclass
class Result:
    status: str                 # "improved", "same" (optimal, no gain), "different" (same length, new route), "timeout"
    route: np.ndarray           # best route known after this call
    length: int
    proved_optimal: bool        # the region cannot do better than `length`
    freed: int                  # permutations freed
    fragments: int
    seconds: float


def region_around(route: np.ndarray, seed_cycle: int, size: int, n: int = 7, rng=None) -> np.ndarray:
    """Pick `size` 1-cycles near a seed: 1-cycles are neighbours when they share a 2-cycle. Returns a perm mask."""
    t = tables(n)
    rng = rng or np.random.default_rng()
    neighbours = [set() for _ in range(t.n_cycles)]
    for row in t.tc_cycles.tolist():
        for c in row:
            neighbours[c].update(row)
    chosen = [seed_cycle]
    seen = {seed_cycle}
    frontier = [seed_cycle]
    while len(chosen) < size and frontier:
        c = frontier.pop(int(rng.integers(len(frontier))))
        for d in rng.permutation(sorted(neighbours[c] - seen)).tolist():
            if len(chosen) >= size:
                break
            seen.add(d)
            chosen.append(d)
            frontier.append(d)
    return np.isin(t.cyc, chosen)


def region_along(route: np.ndarray, start: int, count: int, n: int = 7) -> np.ndarray:
    """Free every 1-cycle touched by `count` consecutive permutations of the route, from position `start`."""
    t = tables(n)
    touched = np.unique(t.cyc[route[start:start + count]])
    return np.isin(t.cyc, touched)


def resolve_region(route: np.ndarray, free: np.ndarray, n: int = 7, max_weight: int = 4, seconds: float = 60.0,
                   workers: int = 4, seed: int = 0, want_different: bool = False) -> Result:
    """Re-solve one region exactly. `free` is a boolean mask over permutations."""
    route = np.asarray(route, dtype=np.int64)
    W = overlap_graph(n)
    t0 = time.time()
    # nodes: each freed permutation, and each maximal fixed fragment of the route
    entries, exits, inner = [], [], 0
    order = []                                   # node index of each item in current route order
    i = 0
    N = len(route)
    while i < N:
        if free[route[i]]:
            entries.append(route[i]); exits.append(route[i]); i += 1
        else:
            j = i
            while j + 1 < N and not free[route[j + 1]]:
                inner += int(W[route[j], route[j + 1]])
                j += 1
            entries.append(route[i]); exits.append(route[j]); i = j + 1
        order.append(len(entries) - 1)
    entries, exits = np.array(entries), np.array(exits)
    k = len(entries)
    depot = k
    cost = W[exits][:, entries].astype(np.int64)             # (k, k) step cost from node a to node b
    np.fill_diagonal(cost, 99)
    a_idx, b_idx = np.nonzero(cost <= max_weight)

    model = cp_model.CpModel()
    arcs, terms = [], []
    lit_of = {}
    for a, b in zip(a_idx.tolist(), b_idx.tolist()):
        v = model.NewBoolVar("")
        arcs.append((a, b, v)); lit_of[a, b] = v
        terms.append(int(cost[a, b]) * v)
    for a in range(k):                                        # the route may start and end anywhere
        v1, v2 = model.NewBoolVar(""), model.NewBoolVar("")
        arcs.append((depot, a, v1)); arcs.append((a, depot, v2))
        lit_of[depot, a] = v1; lit_of[a, depot] = v2
    model.AddCircuit(arcs)
    current = sum(int(cost[order[x], order[x + 1]]) for x in range(k - 1))
    current_arcs = {(order[x], order[x + 1]) for x in range(k - 1)} | {(depot, order[0]), (order[-1], depot)}
    if not all(arc in lit_of for arc in current_arcs):
        raise ValueError("the current route uses a step heavier than max_weight inside the region")
    for arc, v in lit_of.items():
        model.AddHint(v, 1 if arc in current_arcs else 0)
    objective = sum(terms)
    model.Add(objective <= current)
    if want_different:                                        # ask for a route that is not the current one
        inside = [lit_of[arc] for arc in current_arcs if depot not in arc]
        model.Add(sum(inside) <= len(inside) - 1)
    model.Minimize(objective)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = max(1.0, seconds - (time.time() - t0))
    solver.parameters.num_workers = workers
    solver.parameters.random_seed = seed
    status = solver.Solve(model)
    used = round(time.time() - t0, 1)
    base_len = route_length(route, n)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        proved = status == cp_model.INFEASIBLE                # only possible with want_different: nothing else as good
        return Result("same" if proved else "timeout", route, base_len, proved, int(free.sum()), k - int(free.sum()), used)
    nxt = {a: b for (a, b), v in lit_of.items() if solver.Value(v)}
    node, new_order = nxt[depot], []
    while node != depot:
        new_order.append(node); node = nxt[node]
    assert len(new_order) == k
    # expand nodes back into permutations
    spans, i = [], 0
    while i < N:
        if free[route[i]]:
            spans.append(route[i:i + 1]); i += 1
        else:
            j = i
            while j + 1 < N and not free[route[j + 1]]:
                j += 1
            spans.append(route[i:j + 1]); i = j + 1
    new_route = np.concatenate([spans[x] for x in new_order])
    new_len = route_length(new_route, n)
    assert sorted(new_route.tolist()) == list(range(N))
    proved = status == cp_model.OPTIMAL
    if new_len < base_len:
        return Result("improved", new_route, new_len, proved, int(free.sum()), k - int(free.sum()), used)
    changed = not np.array_equal(new_route, route)
    return Result("different" if changed else "same", new_route if changed else route, base_len,
                  proved, int(free.sum()), k - int(free.sum()), used)
