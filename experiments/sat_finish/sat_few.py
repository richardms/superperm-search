"""The clause-learning finisher with a limit on the loops of one symbol, over a list of main paths (issue 138).

A loop of the symbol z makes z hop six times, so "at most k loops of z" bounds how often z hops outside the main path.
k = 0 is the barred case of sat_bars.py.  "+k" asks for at least k loops of z instead.  The limit is one cardinality
constraint (PySAT's sequential counter) on the options whose loop hops z; the cover clauses and the lazy ring cuts are
those of satfin.py.  A finish of a main path that leaves 5N 1-cycles off it has N loops, so some symbol has at most
N/7 of them and some at least N/7: if every symbol is dead at k = floor(N/7) (or at +ceil(N/7)), so is the main path.
"dead" for (z, k) is a proof only for finishes with at most (at least) k loops of z.
"Kf" (Codex's split, #138) asks for at most k loops of z and at least k + 1 of every symbol before z: when
7(k + 1) > N these seven parts cover every finish, each exactly once (z is the first symbol with at most k loops).

usage: sat_few.py IN.jsonl OUT.jsonl K|+K|Kf SECONDS [PROCS 1] [SYMBOLS 1234567]
OUT: one line per main path and symbol (z counted from 1) with k, least and first; cases already there are skipped.
"""
from __future__ import annotations

import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "experiments" / "never_hop"))
sys.path.insert(0, str(ROOT / "experiments" / "mirror_finish"))
sys.path.insert(0, str(ROOT))
import satfin  # noqa: E402


def problem(text: str):
    """(usable loops, their 1-cycles, 1-cycles on the path, the symbol each usable loop hops, from 0)."""
    from whole import problem as whole_problem, tables
    use, hm, on = whole_problem(text, ())
    hop = np.array([int(x[0]) for x in tables(7).tc_names])
    hop -= hop.min()
    return use, hm, on, hop[use]


def few(text: str, z: int, k: int, seconds: float, least: bool = False, first: bool = False,
        name: str = "cadical195", chunk: int = 50_000) -> dict:
    """z from 0.  -> dict(route, z (from 1), k, least, first, result "works" | "dead" | "open", ...)."""
    from pysat.card import CardEnc, EncType
    from pysat.solvers import Solver
    t0 = time.time()
    use, hm, on, hop = problem(text)
    out = dict(route=text, z=z + 1, k=k, least=least, first=first)
    done = lambda res, **kw: dict(out, result=res, seconds=round(time.time() - t0, 1), **kw)  # noqa: E731
    if (len(on) - int(on.sum())) % (hm.shape[1] - 1):
        return done("dead", solves=0, cuts=0, conflicts=0)
    model = satfin.clauses(hm, on)
    if model is None:
        return done("dead", solves=0, cuts=0, conflicts=0)
    cls, hang, brings, who, lists = model
    of = [[o + 1 for o in range(len(hang)) if hop[who[o]] == y] for y in range(7)]   # options of one loop exclude
    lits = of[z]                                                                     # each other
    if (least and len(lits) < k) or (first and any(len(of[y]) < k + 1 for y in range(z))):
        return done("dead", solves=0, cuts=0, conflicts=0)
    s = Solver(name=name, bootstrap_with=cls)
    try:
        top, extra = len(hang), []
        if least:
            extra = CardEnc.atleast(lits=lits, bound=k, top_id=top, encoding=EncType.seqcounter).clauses
        elif k == 0:
            extra = [[-v] for v in lits]
        elif len(lits) > k:
            extra = CardEnc.atmost(lits=lits, bound=k, top_id=top, encoding=EncType.seqcounter).clauses
        if first:
            for y in range(z):
                top = max([top] + [abs(v) for c in extra for v in c])
                extra = extra + CardEnc.atleast(lits=of[y], bound=k + 1, top_id=top,
                                                encoding=EncType.seqcounter).clauses
        for c in extra:
            s.add_clause(c)
        solves = cuts = 0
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
            cut_off = satfin.rings(chosen, hang, brings, on)
            if not cut_off:
                from superperm.evaluator import is_superpermutation
                from superperm.routes import build_string
                rows = sorted({who[o] for o in chosen})
                loops = sorted(int(use[o]) for o in rows)
                w = build_string(text, loops, 7, 0)
                assert w and is_superpermutation(w, 7)
                return done("works", solves=solves, cuts=cuts, conflicts=conflicts, loops=loops, length=len(w),
                            loops_of_z=sum(1 for o in rows if hop[o] == z), string=w)
            for U in cut_off:
                inside = set(U)
                s.add_clause(sorted({o + 1 for c in U for o in lists[c] if hang[o] not in inside}))
                cuts += 1
    finally:
        s.delete()


def _one(job):
    return few(*job)


if __name__ == "__main__":
    src, out, kk, seconds = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
    least, first, k = kk.startswith("+"), kk.endswith("f"), int(kk.strip("+f"))
    procs = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    syms = [int(c) - 1 for c in sys.argv[6]] if len(sys.argv) > 6 else list(range(7))
    done = set()
    if os.path.exists(out):
        for x in open(out):
            r = json.loads(x)
            done.add((r["route"], r["z"], r["k"], r.get("least", False), r.get("first", False)))
    jobs, seen = [], set()
    for x in open(src):
        text = json.loads(x)["route"]
        for z in syms:
            if (text, z + 1, k, least, first) not in done and (text, z) not in seen:
                seen.add((text, z))
                jobs.append((text, z, k, seconds, least, first))
    t0, tally = time.time(), {}
    with mp.Pool(procs) as pool, open(out, "a") as f:
        for i, r in enumerate(pool.imap_unordered(_one, jobs), 1):
            f.write(json.dumps(r) + "\n")
            f.flush()
            tally[r["result"]] = tally.get(r["result"], 0) + 1
            if r["result"] == "works":
                print("WORKS", r["route"], r["z"], r["k"], r["length"], flush=True)
            print(i, "of", len(jobs), tally, round(time.time() - t0), "s", flush=True)
