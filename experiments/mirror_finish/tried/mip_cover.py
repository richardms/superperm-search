"""Integer programming on the cover model (HiGHS, SCIP or CBC through OR-tools), with cuts for floating pieces.

One 0/1 variable per (loop, the 1-cycle it hangs from); every 1-cycle off the path is brought in exactly once.
A solution whose loops do not all reach the main path gets one cut per floating piece ("some loop must enter
this piece from outside") and the model is solved again.

Result: on Egan's main path `666646664466646666` in mirror pairs (310 pairs of 1-cycles, 1,558 variables) neither
HiGHS nor SCIP finds even a first cover in 150 seconds.
"""
from __future__ import annotations

import time

import numpy as np
from ortools.linear_solver import pywraplp


def solve_cover(hm, on, B, seconds, solver_name="HIGHS", threads=4, log=print, cuts0=()):
    """-> ("works", [(hyperedge, hang vertex)]) / ("dead", None) / ("open", None)"""
    t0 = time.time()
    U, S = hm.shape
    s = pywraplp.Solver.CreateSolver(solver_name)
    s.SetNumThreads(threads)
    x = {}
    covers = {int(c): [] for c in np.flatnonzero(~on)}
    opts = []
    for u in range(U):
        mem = [int(c) for c in hm[u]]
        hangs = [c for c in mem if on[c]] or mem
        row = []
        for a in hangs:
            v = s.BoolVar(f"x{u}_{a}")
            x[u, a] = v
            row.append(v)
            opts.append((u, a))
            for c in mem:
                if c != a:
                    covers[c].append(v)
        if len(row) > 1:
            s.Add(sum(row) <= 1)
    for c, vs in covers.items():
        if not vs:
            return "dead", None, 0
        s.Add(sum(vs) == 1)
    s.Minimize(0)
    cuts = 0
    rounds = 0
    while True:
        left = seconds - (time.time() - t0)
        if left <= 1:
            return "open", None, rounds
        s.SetTimeLimit(int(left * 1000))
        st = s.Solve()
        rounds += 1
        if st == pywraplp.Solver.INFEASIBLE:
            return "dead", None, rounds
        if st not in (pywraplp.Solver.OPTIMAL, pywraplp.Solver.FEASIBLE):
            return "open", None, rounds
        chosen = [(u, a) for (u, a), v in x.items() if v.solution_value() > 0.5]
        par = {}
        for u, a in chosen:
            for c in hm[u]:
                c = int(c)
                if c != a:
                    par[c] = a
        # which vertices reach the path
        state = {}
        def reach(c):
            chain = []
            while True:
                if on[c]:
                    r = True; break
                if c in state:
                    r = state[c]; break
                if c in chain:
                    r = False; break
                chain.append(c)
                c = par[c]
            for d in chain:
                state[d] = r
            return r
        floating = [c for c in par if not reach(c)]
        if not floating:
            return "works", chosen, rounds
        fl = set(floating)
        # one cut per ring with everything that leads into it, and one for all floating 1-cycles together
        basins = {}
        for c in floating:
            d = c
            seen = []
            while d not in seen:
                seen.append(d); d = par[d]
            key = min(seen[seen.index(d):])
            basins.setdefault(key, set()).add(c)
        for Sset in list(basins.values()) + [fl]:
            terms = [v for (u, a), v in x.items() if a not in Sset and any(int(c) in Sset for c in hm[u] if int(c) != a)]
            s.Add(sum(terms) >= 1)
            cuts += 1
        log(f"   round {rounds}: {len(floating)} float in {len(basins)} pieces, cuts {cuts}, {time.time() - t0:.0f}s")
