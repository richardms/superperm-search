"""Finish a main path with a clause-learning (SAT) solver instead of our own search.

The model.  An option is a loop together with the 1-cycle it hangs from; it brings in the loop's other
1-cycles.  A loop that touches the main path has one option, a free loop one per member.
  - every 1-cycle off the path is brought in by exactly one option (a clause and pairwise exclusions);
  - two options that would hang on each other (a ring of two loops) exclude each other;
  - the tree condition is added only when needed: if the solver's answer has a ring, every set U of 1-cycles
    cut off from the main path gives the clause "some option that brings a member of U hangs outside U",
    and the solver goes on (it keeps what it has learned).
"dead" is a proof that the main path has no finish (in the family asked for: all finishes, or with `pairs`
only finishes that are their own mirror image).

Needs the PySAT package (`pip install python-sat`, MIT licence; it carries the solvers CaDiCaL, Glucose,
Kissat and others).  Nothing else in the repository depends on it.

usage: satfin.py ROUTE [full|pairs] [SECONDS 600] [SOLVER cadical195]
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "never_hop"))
sys.path.insert(0, str(ROOT / "experiments" / "mirror_finish"))


def options(hm, on):
    """-> (the 1-cycle each option hangs from, the 1-cycles it brings in, its row of hm)."""
    hang, brings, who = [], [], []
    for o, row in enumerate(hm):
        members = [int(c) for c in row]
        for a in [c for c in members if on[c]] or members:
            hang.append(a)
            brings.append([c for c in members if c != a])
            who.append(o)
    return hang, brings, who


def clauses(hm, on):
    """The cover model.  -> (clauses, hang, brings, who, options that bring each 1-cycle), or None if some
    1-cycle off the path cannot be brought in at all."""
    hang, brings, who = options(hm, on)
    lists = [[] for _ in range(len(on))]
    for o, row in enumerate(brings):
        for c in row:
            lists[c].append(o)
    off = [c for c in range(len(on)) if not on[c]]
    if any(not lists[c] for c in off):
        return None
    out, seen = [], set()
    for c in off:
        out.append([o + 1 for o in lists[c]])
        for i, a in enumerate(lists[c]):
            for b in lists[c][i + 1:]:
                if (a, b) not in seen:
                    seen.add((a, b))
                    out.append([-(a + 1), -(b + 1)])
    inside = [set(b) for b in brings]
    for o in range(len(hang)):                    # rings of two loops
        if not on[hang[o]]:
            for o2 in lists[hang[o]]:
                if o2 > o and hang[o2] in inside[o]:
                    out.append([-(o + 1), -(o2 + 1)])
    return out, hang, brings, who, lists


def rings(chosen, hang, brings, on):
    """The sets of 1-cycles that the chosen options leave cut off from the main path: for every ring the
    1-cycles on it, and the ring with everything that hangs on it."""
    no = len(on)
    parent = np.full(no, -1, np.int64)
    for o in chosen:
        for c in brings[o]:
            parent[c] = hang[o]
    state = np.where(on, 1, 0).astype(np.int8)     # 1 reaches the path, 2 does not, 3 on the chain being walked
    found = []
    for c in np.flatnonzero(~on):
        if state[c]:
            continue
        chain, x = [], int(c)
        while state[x] == 0:
            state[x] = 3
            chain.append(x)
            x = int(parent[x])
        if state[x] == 3:
            found.append(chain[chain.index(x):])
            state[chain] = 2
        else:
            state[chain] = state[x]
    if not found:
        return []
    root = np.full(no, -1, np.int64)
    for k, ring in enumerate(found):
        root[ring] = k
    whole = [list(r) for r in found]
    for c in np.flatnonzero(state == 2):
        chain, x = [], int(c)
        while root[x] < 0:
            chain.append(x)
            x = int(parent[x])
        for y in chain:
            root[y] = root[x]
            whole[root[x]].append(y)
    return [U for k, ring in enumerate(found) for U in ([ring] if len(whole[k]) == len(ring) else [ring, whole[k]])]


def sat_finish(hm, on, seconds: float = 600.0, name: str = "cadical195", chunk: int = 50_000) -> dict:
    """hm: the 1-cycles of every usable loop (rows), on: which 1-cycles are on the main path.
    -> dict(result "works" | "dead" | "open", chosen rows of hm, solves, cuts, conflicts, seconds)"""
    from pysat.solvers import Solver
    t0 = time.time()
    no, size = len(on), hm.shape[1]
    done = lambda res, **kw: dict(result=res, seconds=round(time.time() - t0, 1), **kw)  # noqa: E731
    if (no - int(on.sum())) % (size - 1):
        return done("dead", solves=0, cuts=0, conflicts=0)
    model = clauses(hm, on)
    if model is None:
        return done("dead", solves=0, cuts=0, conflicts=0)
    cls, hang, brings, who, lists = model
    s = Solver(name=name, bootstrap_with=cls)
    solves = cuts = 0
    try:
        while True:
            while True:
                s.conf_budget(chunk)
                r = s.solve_limited()
                if r is not None or time.time() - t0 > seconds:
                    break
            solves += 1
            conflicts = s.accum_stats().get("conflicts", 0)
            if r is None:
                return done("open", solves=solves, cuts=cuts, conflicts=conflicts)
            if r is False:
                return done("dead", solves=solves, cuts=cuts, conflicts=conflicts)
            chosen = [v - 1 for v in s.get_model()[:len(hang)] if v > 0]
            cut_off = rings(chosen, hang, brings, on)
            if not cut_off:
                return done("works", chosen=sorted({who[o] for o in chosen}), solves=solves, cuts=cuts,
                            conflicts=conflicts)
            for U in cut_off:
                inside = set(U)
                s.add_clause(sorted({o + 1 for c in U for o in lists[c] if hang[o] not in inside}))
                cuts += 1
    finally:
        s.delete()


def full(text: str, barred=()):
    """The problem of all finishes of a main path (optionally with symbols barred from hopping)."""
    from whole import problem
    use, hm, on = problem(text, barred)
    return hm, on, use


def pairs(text: str):
    """The half-size problem of the finishes that are their own mirror image."""
    from mirror import pair_problem, setup
    D, why = setup(text)
    if D is None:
        raise ValueError(why)
    hm, use, on = pair_problem(D)
    return hm, on, use


def finish(text: str, mode: str = "full", seconds: float = 600.0, name: str = "cadical195") -> dict:
    """-> the dict of sat_finish plus route, and for "works" the loops and the checked string."""
    from superperm.evaluator import is_superpermutation
    from superperm.routes import build_string
    hm, on, use = full(text) if mode == "full" else pairs(text)
    r = dict(route=text, mode=mode, **sat_finish(hm, on, seconds, name))
    if r["result"] == "works":
        chosen = r.pop("chosen")
        if mode == "full":
            loops = sorted(int(use[o]) for o in chosen)
        else:
            from mirror import setup
            sq = setup(text)[0]["sq"]
            loops = sorted({int(use[o]) for o in chosen} | {int(sq[use[o]]) for o in chosen})
        w = build_string(text, loops, 7, 0)
        assert w and is_superpermutation(w, 7)
        r.update(loops=loops, length=len(w), string=w)
    return r


if __name__ == "__main__":
    r = finish(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "full",
               float(sys.argv[3]) if len(sys.argv) > 3 else 600.0, sys.argv[4] if len(sys.argv) > 4 else "cadical195")
    print({k: v for k, v in r.items() if k not in ("loops", "string")})
