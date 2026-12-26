"""Can this route be finished with whole 2-cycles?  The same question as `settle` of superperm/forest.py,
answered by CP-SAT, for the routes on which the search of `settle` runs out of nodes.  Any joins.

Every 1-cycle off the route is brought in by exactly one 2-cycle, which hangs from one of its own 1-cycles.
A level number on every 1-cycle, one more than the level of the 1-cycle its 2-cycle hangs from, rules out
closed cycles.  Levels run up to the number of 2-cycles needed, which no tree can exceed, so "dead" is a
proof (superperm/complete_tree.py stops at 40 levels by default, which is not).

usage: cp_route.py ROUTE SECONDS [WORKERS]     e.g. cp_route.py '46646664666466466646664666466466646664666' 600
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
from ortools.sat.python import cp_model

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.kernel import tables  # noqa: E402
from superperm.routes import build_string, lay  # noqa: E402


def cp_settle(text: str, n: int = 7, seconds: float = 60.0, workers: int = 4, start=0, max_depth: int | None = None,
              seed: int = 0, symmetry=None):
    """-> ("works", loops, seconds) / ("dead", None, seconds) / ("open", None, seconds) at the time limit.

    A route that visits a 1-cycle twice is dead, as in `settle`.
    An explicit depth must cover every possible tree, so infeasibility remains conclusive.
    symmetry: a chain from symforest.setup.  Then only answers that its relabelling maps to themselves count;
    this is the whole problem with the symmetry added as equalities, an independent check of symforest.solve."""
    t, k = tables(n), lay(text, n, start)
    if k is None:
        return "dead", None, 0.0
    nr, nb = t.n_cycles, n - 2
    on = np.zeros(nr, bool)
    on[k.cycles] = True
    if (nr - len(k.cycles)) % nb:
        return "dead", None, 0.0
    need = (nr - len(k.cycles)) // nb
    if max_depth is not None and max_depth < need:
        raise ValueError(f"max_depth must be at least {need} for a conclusive test")
    if need == 0:
        return ("works", [], 0.0) if build_string(text, [], n, start) else ("dead", None, 0.0)
    hits = on[t.tc_cycles].sum(axis=1)
    hits[sorted(k.forbidden)] = 99
    model = cp_model.CpModel()
    level = {c: model.NewIntVar(1, max_depth or need, "") for c in range(nr) if not on[c]}
    brought = {c: [] for c in level}
    use = {}
    for q in np.flatnonzero(hits <= 1):
        members = [int(c) for c in t.tc_cycles[q]]
        row = []
        for a in [c for c in members if on[c]] or members:
            v = use[int(q), a] = model.NewBoolVar("")
            row.append(v)
            for c in members:
                if c == a:
                    continue
                brought[c].append(v)
                if on[a]:
                    model.Add(level[c] == 1).OnlyEnforceIf(v)
                else:
                    model.Add(level[c] == level[a] + 1).OnlyEnforceIf(v)
        model.AddAtMostOne(row)
    for c, options in brought.items():
        if not options:
            return "dead", None, 0.0
        model.AddExactlyOne(options)
    model.Add(sum(use.values()) == need)
    if symmetry is not None:
        sr, sq = symmetry["sr"], symmetry["sq"]
        for (q, a), v in use.items():
            model.Add(v == use[int(sq[q]), int(sr[a])])
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = seconds
    solver.parameters.num_workers = workers
    solver.parameters.random_seed = seed
    t0 = time.time()
    status = solver.Solve(model)
    used = round(time.time() - t0, 1)
    if status == cp_model.INFEASIBLE:
        return "dead", None, used
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return "open", None, used
    loops = sorted({q for (q, _), v in use.items() if solver.Value(v)})
    assert build_string(text, loops, n, start), text
    return "works", loops, used


if __name__ == "__main__":
    text, seconds = sys.argv[1], float(sys.argv[2])
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    res, loops, used = cp_settle(text, 7, seconds, workers)
    print(text, res, f"{used}s", flush=True)
    if res == "works":
        w = build_string(text, loops, 7, 0)
        print("length", len(w))
        print(w)
