"""Finishes that are their own mirror image except for a small defect.

Why.  26 of the 91 known main paths of 5,905 are mirror-symmetric as sets of 1-cycles, and none has a finish
that is its own mirror image.  But on each of them one finish F and its mirror image differ in only 10 of the
62 to 74 loops (`measure.py`).  So the known strings of 5,905 are mirror-symmetric apart from a defect of 10
loops.  This tool searches for that kind on any mirror-symmetric main path: all finishes F in which at most
DEFECT loops have no mirror partner in F.  DEFECT 0 is the family of `mirror.py` (pairs), a large DEFECT is
every finish.

The model is the one of `sat_finish/satfin.py` for all finishes, plus one variable per loop ("used"), one per
mirror pair of loops ("exactly one of the two is used") and a counter that allows at most DEFECT such pairs.
"dead" is a proof for that DEFECT only.  Needs PySAT, like satfin.py.

usage: near.py ROUTE [DEFECT 10] [SECONDS 600] [SOLVER cadical195]
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
for sub in ("never_hop", "mirror_finish", "sat_finish"):
    sys.path.insert(0, str(ROOT / "experiments" / sub))


def mirror_map(text: str):
    """The mirror map of a main path on loops, or None.  Uses the text when it is a palindrome, otherwise the
    first map with reversal that keeps the set of 1-cycles (symmetries.py)."""
    from mirror import setup
    D, _ = setup(text)
    if D is not None:
        return D["sq"]
    from symmetries import T, maps, symmetries
    global _TABLE
    try:
        table, names = _TABLE
    except NameError:
        table, names = _TABLE = maps()
    found = [s for s in symmetries(text, table, names) if s[1] == 1]
    if not found:
        return None
    sr = table[names.index(found[0])]
    if (sr == np.arange(len(sr))).any():
        return None
    key = {tuple(sorted(int(c) for c in row)): q for q, row in enumerate(T.tc_cycles)}
    return np.array([key[tuple(sorted(int(sr[c]) for c in row))] for row in T.tc_cycles], np.int64)


def near_clauses(hm, on, use, sq, defect: int):
    """-> (clauses, hang, brings, who, lists, number of option variables), or None if a 1-cycle off the path
    cannot be brought in."""
    from pysat.card import CardEnc, EncType
    from satfin import clauses
    model = clauses(hm, on)
    if model is None:
        return None
    cls, hang, brings, who, lists = model
    top = len(hang)
    of_row: dict[int, list[int]] = {}
    for o, w in enumerate(who):
        of_row.setdefault(w, []).append(o)
    used = {}
    for w, os in of_row.items():
        if len(os) == 1:
            used[w] = os[0] + 1
        else:
            top += 1
            used[w] = top
            cls.append([-top] + [o + 1 for o in os])
            cls.extend([-(o + 1), top] for o in os)
    row_of = {int(q): w for w, q in enumerate(use)}
    odd = []
    for w, q in enumerate(use):
        w2 = row_of.get(int(sq[q]))
        if w2 is None:                      # its mirror image cannot be used at all (a barred symbol)
            odd.append(used[w])
        elif w2 > w:
            top += 1
            cls.append([-used[w], used[w2], top])
            cls.append([used[w], -used[w2], top])
            odd.append(top)
    if defect < len(odd):
        if defect == 0:
            cls.extend([-v] for v in odd)
        else:
            card = CardEnc.atmost(lits=odd, bound=defect, top_id=top, encoding=EncType.seqcounter)
            cls.extend(card.clauses)
    return cls, hang, brings, who, lists


def near_finish(text: str, defect: int = 10, seconds: float = 600.0, name: str = "cadical195", barred=(),
                chunk: int = 50_000) -> dict:
    """-> dict(route, defect, result "works" | "dead" | "open" | "not mirror-symmetric", ...); for "works" the
    loops, how many of them have no mirror partner, and the checked string."""
    from pysat.solvers import Solver
    from satfin import rings
    from whole import problem
    from superperm.evaluator import is_superpermutation
    from superperm.routes import build_string
    t0 = time.time()
    out = dict(route=text, defect=defect)
    done = lambda res, **kw: dict(out, result=res, seconds=round(time.time() - t0, 1), **kw)  # noqa: E731
    sq = mirror_map(text)
    if sq is None:
        return done("not mirror-symmetric")
    use, hm, on = problem(text, barred)
    if (len(on) - int(on.sum())) % (hm.shape[1] - 1):
        return done("dead", solves=0, cuts=0, conflicts=0)
    model = near_clauses(hm, on, use, sq, defect)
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
                loops = sorted({int(use[who[o]]) for o in chosen})
                have = set(loops)
                w = build_string(text, loops, 7, 0)
                assert w and is_superpermutation(w, 7)
                return done("works", solves=solves, cuts=cuts, conflicts=conflicts, loops=loops,
                            unpaired=sum(1 for q in loops if int(sq[q]) not in have), length=len(w), string=w)
            for U in cut_off:
                inside = set(U)
                s.add_clause(sorted({o + 1 for c in U for o in lists[c] if hang[o] not in inside}))
                cuts += 1
    finally:
        s.delete()


if __name__ == "__main__":
    r = near_finish(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 10,
                    float(sys.argv[3]) if len(sys.argv) > 3 else 600.0,
                    sys.argv[4] if len(sys.argv) > 4 else "cadical195")
    print({k: v for k, v in r.items() if k not in ("loops", "string")})
