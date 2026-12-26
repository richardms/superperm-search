"""CP-SAT on the model "every 1-cycle chooses its loop; a used loop has exactly five choosers", rings cut as they appear.

A second CP-SAT model next to cp_route.py of experiments/sym_chains (which has one variable per loop and hanging
point, and level numbers against rings).  Here a ring found in a solution is forbidden by one clause and the
model is solved again.

Result: on Egan's main path `666646664466646666` in mirror pairs no cover at all in 300 seconds with 4 workers
(cp_route.py with the mirror symmetry added as equalities: the same).
"""
from __future__ import annotations

import time

import numpy as np
from ortools.sat.python import cp_model


def cp_choose(hm, on, B, seconds, workers=4, seed=0, log=print):
    t0 = time.time()
    U, S = hm.shape
    m = cp_model.CpModel()
    y = {}
    z = [m.NewBoolVar("") for _ in range(U)]
    per_v = {int(v): [] for v in np.flatnonzero(~on)}
    for u in range(U):
        row = []
        for c in hm[u]:
            c = int(c)
            if not on[c]:
                y[c, u] = m.NewBoolVar("")
                row.append(y[c, u])
                per_v[c].append(y[c, u])
        root = S - len(row)
        if root >= 2:
            m.Add(z[u] == 0)
        m.Add(sum(row) == 5 * z[u])
    for v, vs in per_v.items():
        if not vs:
            return "dead", None, 0
        m.AddExactlyOne(vs)
    m.Add(sum(z) == B)
    rounds = 0
    while True:
        left = seconds - (time.time() - t0)
        if left < 1:
            return "open", None, rounds
        s = cp_model.CpSolver()
        s.parameters.max_time_in_seconds = left
        s.parameters.num_workers = workers
        s.parameters.random_seed = seed + rounds
        st = s.Solve(m)
        rounds += 1
        if st == cp_model.INFEASIBLE:
            return "dead", None, rounds
        if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return "open", None, rounds
        b = {v: u for (v, u), var in y.items() if s.Value(var)}
        hang = {}
        for u in range(U):
            if s.Value(z[u]):
                h = [int(c) for c in hm[u] if on[c] or b.get(int(c)) != u]
                assert len(h) == 1
                hang[u] = h[0]
        state = {}
        ncut = 0
        for v0 in b:
            chain, v = [], v0
            while True:
                if on[v] or state.get(v) == 1:
                    r = 1; break
                if state.get(v) == 0:
                    r = 0; break
                if v in chain:
                    ring = chain[chain.index(v):]
                    # the ring: each of these 1-cycles is where a loop hangs and it chose the next loop
                    m.AddBoolOr([y[w, b[w]].Not() for w in ring])
                    ncut += 1
                    r = 0; break
                chain.append(v)
                v = hang[b[v]]
            for w in chain:
                state[w] = r
        if ncut == 0:
            return "works", sorted(hang.items()), rounds
        log(f"   round {rounds}: {ncut} rings cut, {time.time() - t0:.0f}s")
