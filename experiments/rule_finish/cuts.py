"""Finish a main path with CP-SAT on the cover model, adding a cut for every floating piece (needs ortools).

Model: one yes/no per (loop, the 1-cycle it hangs from); every 1-cycle off the main path is brought in
exactly once.  A solution may contain pieces that hang from themselves in a ring.  For every such piece S a
cut is added: some loop must bring a 1-cycle of S in while hanging from outside S.  Solve again until no
piece floats.  "works" comes with loops that build a checked string; "dead" is CP-SAT's proof that the
model with the cuts so far has no solution (every cut is valid for every finish).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import time

import numpy as np
from ortools.sat.python import cp_model

from superperm.routes import build_string
from grow import Problem


def cut_finish(text: str, n: int = 7, start=0, seconds: float = 300.0, workers: int = 4, seed: int = 0, verbose=False):
    """-> ("works", loops, rounds) / ("dead", None, rounds) / ("open", None, rounds)."""
    p = Problem(text, n, start)
    if not p.ok:
        return "dead", None, 0
    if p.B == 0:
        return ("works", [], 0) if build_string(text, [], n, start) else ("dead", None, 0)
    m = cp_model.CpModel()
    y = [m.NewBoolVar("") for _ in range(len(p.oq))]
    off = np.flatnonzero(~p.on)
    for v in off:
        m.AddExactlyOne([y[o] for o in p.lists[v]])
    t0, rounds = time.time(), 0
    while True:
        left = seconds - (time.time() - t0)
        if left <= 0:
            return "open", None, rounds
        s = cp_model.CpSolver()
        s.parameters.max_time_in_seconds = left
        s.parameters.num_search_workers = workers
        s.parameters.random_seed = seed + rounds
        r = s.Solve(m)
        rounds += 1
        if r == cp_model.INFEASIBLE:
            return "dead", None, rounds
        if r not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return "open", None, rounds
        chosen = [o for o in range(len(y)) if s.Value(y[o])]
        hang = {}
        for o in chosen:
            for c in p.orr[o]:
                hang[int(c)] = int(p.oa[o])
        state = np.zeros(p.nr, np.int8)
        state[p.on] = 1
        for v in off:
            path, x = [], int(v)
            while state[x] == 0 and x not in path:
                path.append(x)
                x = hang[x]
            state[path] = 1 if state[x] == 1 else 2
        floating = np.flatnonzero(state == 2)
        if verbose:
            print("  round", rounds, "floating 1-cycles", len(floating), round(time.time() - t0, 1), "s", flush=True)
        if not len(floating):
            loops = sorted(int(p.use[p.oq[o]]) for o in chosen)
            assert build_string(text, loops, n, start), text
            return "works", loops, rounds
        # pieces: 1-cycles that float together (joined through the chosen loops)
        piece = {int(v): int(v) for v in floating}

        def find(a):
            while piece[a] != a:
                piece[a] = piece[piece[a]]
                a = piece[a]
            return a

        for o in chosen:
            a = int(p.oa[o])
            if a in piece:
                for c in p.orr[o]:
                    piece[find(int(c))] = find(a)
        groups = {}
        for v in piece:
            groups.setdefault(find(v), set()).add(v)
        for S in groups.values():
            cut = {o for v in S for o in p.lists[v] if int(p.oa[o]) not in S}
            m.AddBoolOr([y[o] for o in cut])


if __name__ == "__main__":
    text = sys.argv[1]
    seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 300.0
    t0 = time.time()
    res, loops, rounds = cut_finish(text, 7, 0, seconds, int(sys.argv[3]) if len(sys.argv) > 3 else 4, verbose=True)
    print(text, res, None if loops is None else len(loops), "rounds", rounds, round(time.time() - t0, 1), "s", flush=True)
