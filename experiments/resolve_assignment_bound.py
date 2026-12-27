"""Small reproducible region-bound pilot, not a production search.

python experiments/resolve_assignment_bound.py [STRING_FILE] [--solve-small SECONDS]

Four seeded regions per size, on the given seven-symbol string. Every
negative assignment result is restricted to that region's fixed fragments.
The heavy-arc counts tell whether the four-letter join cap is safe; the
remaining arcs merely survive this lower bound, not necessarily a solver.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from ortools.sat.python import cp_model

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from superperm import evaluate, hamiltonian_route, route_length  # noqa: E402
from superperm.resolve import region_around  # noqa: E402
from superperm.resolve_bounds import assignment_arc_bounds, region_join_costs  # noqa: E402


def path_decision(c, budget, forced, cap, seconds):
    """Optional capped or full circuit decision after exact arc filtering."""
    k = len(c)
    costs = np.zeros((k + 1, k + 1), dtype=int)
    costs[:k, :k] = c
    permitted = (~np.eye(k + 1, dtype=bool)) & (forced <= budget) & (costs <= cap)
    count = int(permitted.sum())
    if not permitted.any(axis=0).all() or not permitted.any(axis=1).all():
        return dict(cap=cap, arcs=count, status="INFEASIBLE", seconds=0.0)
    model = cp_model.CpModel()
    arcs, terms = [], []
    for a, b in zip(*np.nonzero(permitted)):
        v = model.NewBoolVar("")
        arcs.append((int(a), int(b), v))
        terms.append(int(costs[a, b]) * v)
    # Every node is incident and self arcs are forbidden.
    model.AddCircuit(arcs)
    model.Add(sum(terms) <= budget)
    solver = cp_model.CpSolver()
    solver.parameters.num_workers = 1
    solver.parameters.max_time_in_seconds = seconds
    status = solver.Solve(model)
    result = dict(cap=cap, arcs=count, status=solver.StatusName(status), seconds=solver.WallTime())
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        nxt = {a: b for a, b, v in arcs if solver.Value(v)}
        order = []
        node = nxt[k]
        while node != k and len(order) < k:
            order.append(node)
            node = nxt[node]
        assert node == k and sorted(order) == list(range(k))
        val = int(costs[order[:-1], order[1:]].sum())
        assert val <= budget and np.all(costs[order[:-1], order[1:]] <= cap)
        result.update(join_cost=val, node_order=order)
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file", type=Path, nargs="?", default=ROOT / "data/n7_5905_rebuilt_from_teodorescu_kernel.txt")
    ap.add_argument("--solve-small", type=float, default=0,
                    help="seconds per capped/full circuit solve, only sizes 8 and 24; 0 skips")
    args = ap.parse_args()
    if args.solve_small < 0:
        ap.error("--solve-small must be nonnegative")
    file = args.file
    s = "".join(file.read_text().split())
    if not evaluate(s).valid:
        raise ValueError("input is not a superpermutation")
    route = hamiltonian_route(s, 7)
    for size in (8, 24, 80):
        for seed in (0, 1, 2, 90):
            free = region_around(route, seed, size, 7, np.random.default_rng(20261227 + seed))
            c, current = region_join_costs(route, free, 7)
            lower, forced = assignment_arc_bounds(c)
            budget = current - 1
            k = len(c)
            offdiag = ~np.eye(k, dtype=bool)
            heavy = (c > 4) & offdiag
            light = (c <= 4) & offdiag
            survives = forced[:k, :k] <= budget
            row = dict(size=size, seed=seed, route_length=route_length(route, 7),
                                 nodes=k, budget=budget, assignment_lb=lower,
                                 heavy=int(heavy.sum()), heavy_remaining=int((heavy & survives).sum()),
                                 light=int(light.sum()), light_remaining=int((light & survives).sum()),
                                 min_heavy=int(forced[:k, :k][heavy].min()) if heavy.any() else None)
            if args.solve_small and size <= 24 and lower <= budget:
                row["decisions"] = [path_decision(c, budget, forced, cap, args.solve_small) for cap in (4, 7)]
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
