"""Exact kernel completion as a rooted-tree model (OR-Tools CP-SAT).

Every 1-cycle outside the kernel must be brought in by exactly one 2-cycle. A
2-cycle that is used hangs off one of its 1-cycles (its attachment, already
present) and brings in the other n-2. Variables: one boolean per (2-cycle,
attachment). Each outside 1-cycle is the child of exactly one of them; each
2-cycle is used at most once; and a depth number on every 1-cycle, one more
than its attachment's, rules out loops. A 2-cycle containing a kernel 1-cycle
must attach there; one containing two is never usable.

A solution is a tree, so the kernel plus the chosen 2-cycles build a string.
"infeasible" is a proof that the kernel has no completion with trees up to
max_depth deep. Pass max_depth=None to admit all possible depths.
"""
from __future__ import annotations

import time

from ortools.sat.python import cp_model

from .kernel import Kernel, build_route, tables


def complete_tree(kernel: Kernel, seconds: float = 60.0, max_depth: int | None = 40, workers: int = 4, seed: int = 0,
                  log: bool = False, exclude=(), min_diff: int = 1, hint=None, keep=()):
    """Returns (status, route or None, chosen 2-cycle numbers or None, seconds used).

    status is "solved", "infeasible", "timeout" or "route-failed".

    max_depth: the default 40 restricts the search. None uses the number of\n    loops needed, an upper bound on the length of every root-to-leaf path.\n    A timeout remains inconclusive at either setting.\n\n    exclude: earlier answers (each a collection of 2-cycle numbers). The new answer must leave out
    at least min_diff of the 2-cycles of every one of them, so it is a different tree. With
    exclude given, "infeasible" only means there is no further answer that different.

    hint: a set of 2-cycles (for example a known tree for this or a similar kernel) given to the
    solver as a starting guess. keep: 2-cycles that must be used; with keep given, "infeasible"
    only means there is no tree containing all of them.
    """
    n, t = kernel.n, tables(kernel.n)
    in_kernel = set(kernel.cycles.tolist())
    if (t.n_cycles - len(in_kernel)) % (n - 2):
        return "infeasible", None, None, 0.0
    if max_depth is None:
        # Each selected loop brings n-2 distinct new cycles. A path cannot
        # use more loops than the whole tree.
        max_depth = (t.n_cycles - len(in_kernel)) // (n - 2)
    forbidden = set(kernel.forbidden.tolist())
    model = cp_model.CpModel()
    depth = {c: model.NewIntVar(1, max_depth, f"d{c}") for c in range(t.n_cycles) if c not in in_kernel}
    use = {}
    brought_by = {c: [] for c in depth}
    for i in range(t.n_two_cycles):
        if i in forbidden:
            continue
        members = t.tc_cycles[i].tolist()
        kernel_members = [c for c in members if c in in_kernel]
        if len(kernel_members) >= 2:
            continue
        row = []
        for a in (kernel_members or members):
            v = model.NewBoolVar(f"u{i}_{a}")
            use[i, a] = v
            row.append(v)
            for c in members:
                if c == a:
                    continue
                brought_by[c].append(v)
                if a in in_kernel:
                    model.Add(depth[c] == 1).OnlyEnforceIf(v)
                else:
                    model.Add(depth[c] == depth[a] + 1).OnlyEnforceIf(v)
        model.AddAtMostOne(row)
    for c, options in brought_by.items():
        if not options:
            return "infeasible", None, None, 0.0
        model.AddExactlyOne(options)
    rows: dict[int, list] = {}
    for (i, _), v in use.items():
        rows.setdefault(i, []).append(v)
    for i in set(int(x) for x in keep):
        if i not in rows:
            return "infeasible", None, None, 0.0
        model.AddExactlyOne(rows[i])
    if hint is not None:
        reached, left, hinted = set(in_kernel), set(int(x) for x in hint if int(x) in rows), {}
        progress = True
        while progress:                       # work out where each hinted 2-cycle attaches
            progress = False
            for i in sorted(left):
                inside = [c for c in t.tc_cycles[i].tolist() if c in reached]
                if len(inside) == 1 and (i, inside[0]) in use:
                    hinted[i] = inside[0]
                    reached.update(t.tc_cycles[i].tolist())
                    left.discard(i)
                    progress = True
        for (i, a), v in use.items():
            model.AddHint(v, 1 if hinted.get(i) == a else 0)
    for old in exclude:
        old = set(int(x) for x in old)
        model.Add(sum(v for (i, _), v in use.items() if i in old) <= len(old) - min_diff)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = seconds
    solver.parameters.num_workers = workers
    solver.parameters.random_seed = seed
    solver.parameters.log_search_progress = log
    t0 = time.time()
    status = solver.Solve(model)
    used = round(time.time() - t0, 2)
    if status == cp_model.INFEASIBLE:
        return "infeasible", None, None, used
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return "timeout", None, None, used
    chosen = sorted({i for (i, _), v in use.items() if solver.Value(v)})
    route = build_route(kernel, chosen)
    return ("solved" if route is not None else "route-failed"), route, chosen, used
