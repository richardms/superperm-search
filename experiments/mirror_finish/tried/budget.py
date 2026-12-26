"""A wider family than "one symbol never hops": one symbol hops in at most K mirror pairs of loops.

In the published 5,906 finishes that have no never-hopping symbol, a symbol that the mirror renaming keeps in
place still hops rarely, most often in 4 loops (2 mirror pairs).  This is the search of `forest._search` with a
budget: loops in which the chosen symbol hops may be used at most K times (counted in mirror pairs).  When the
budget is spent, all remaining loops of that kind are closed at once, so the counts that steer the search stay
exact.  K = 0 is the barred family of finish.py.

"dead" is a proof for this family only (mirror pairs, that symbol in at most K pairs of loops).

Result: it does not carry.  On Egan's `666646664466646666`, where his finishes have symbol 5 hopping in 1 or 2
pairs of loops and symbol 1 in 2 to 6, the search stays open at 50 million steps for symbol 1 or 5 with K = 1
and K = 2.  On `666646646636636646646666` with symbol 5 and K = 1 it is open at 6 million, where K = 0 (the
bar) finishes in 3.9 million.  "Rarely" is not a usable restriction; "never" is.

usage: budget.py ROUTE CAP SYMBOL K [SEED] [ALSO_BARRED e.g. 2 or 2,4]
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.routes import build_string  # noqa: E402
from finish import renamed  # noqa: E402
from mirror import pair_problem, setup  # noqa: E402


@njit(cache=True)
def _search_budget(oa, orr, ro, rn, onk, prio, cap, sol, NB, cls, budget):
    """forest._search with a budget on the options of class 1.  -> (depth or -1 dead or -2 open, nodes)"""
    NR = onk.shape[0]
    no = oa.shape[0]
    c1 = np.flatnonzero(cls == 1)
    cov = onk.copy()
    kill = np.zeros(no, np.int32)
    cn = np.zeros(NR, np.int32)
    par = np.full(NR, -1, np.int32)
    rem = 0
    for r in range(NR):
        if not onk[r]:
            rem += 1
            cn[r] = rn[r]
    D = rem // NB + 2
    sr = np.zeros(D, np.int32)
    si = np.zeros(D, np.int32)
    so = np.zeros(D, np.int32)
    dep = 0
    nodes = 0
    used = 0
    sel = True
    while True:
        if sel:
            if rem == 0:
                for i in range(dep):
                    sol[i] = so[i]
                return dep, nodes
            best = -1
            bc = 1 << 30
            bp = 0
            for r in range(NR):
                if cov[r]:
                    continue
                c = cn[r]
                if c < bc or (c == bc and prio[r] < bp):
                    best = r
                    bc = c
                    bp = prio[r]
                    if c == 0:
                        break
            sr[dep] = best
            si[dep] = -1
            sel = False
        r = sr[dep]
        found = -1
        i = si[dep] + 1
        while i < rn[r]:
            o = ro[r, i]
            if kill[o] == 0:
                x = oa[o]
                while (not onk[x]) and cov[x]:
                    x = par[x]
                ok = True
                if not onk[x]:
                    for b in range(NB):
                        if orr[o, b] == x:
                            ok = False
                if ok:
                    found = o
                    break
            i += 1
        si[dep] = i
        if found < 0:
            dep -= 1
            if dep < 0:
                return -1, nodes
            o = so[dep]
            if cls[o] == 1:
                if used == budget:                      # reopen the loops of class 1
                    for k in range(c1.shape[0] - 1, -1, -1):
                        o2 = c1[k]
                        kill[o2] -= 1
                        if kill[o2] == 0:
                            for b2 in range(NB):
                                cn[orr[o2, b2]] += 1
                used -= 1
            for b in range(NB - 1, -1, -1):
                c = orr[o, b]
                for j in range(rn[c]):
                    o2 = ro[c, j]
                    kill[o2] -= 1
                    if kill[o2] == 0:
                        for b2 in range(NB):
                            cn[orr[o2, b2]] += 1
                cov[c] = False
                par[c] = -1
            rem += NB
            continue
        o = found
        nodes += 1
        if nodes > cap:
            return -2, nodes
        for b in range(NB):
            c = orr[o, b]
            cov[c] = True
            par[c] = oa[o]
            for j in range(rn[c]):
                o2 = ro[c, j]
                kill[o2] += 1
                if kill[o2] == 1:
                    for b2 in range(NB):
                        cn[orr[o2, b2]] -= 1
        if cls[o] == 1:
            used += 1
            if used == budget:                          # budget spent: close every loop of class 1
                for k in range(c1.shape[0]):
                    o2 = c1[k]
                    kill[o2] += 1
                    if kill[o2] == 1:
                        for b2 in range(NB):
                            cn[orr[o2, b2]] -= 1
        rem -= NB
        so[dep] = o
        dep += 1
        sel = True


def search_budget(hm, on_p, loop_class, budget: int, cap: int, seed: int = 0):
    """search_pairs of mirror.py with at most `budget` rows of class 1.  -> (result, chosen rows of hm, nodes)"""
    S = hm.shape[1]
    no = len(on_p)
    if (no - int(on_p.sum())) % (S - 1):
        return "dead", None, 0
    if on_p.all():
        return "works", [], 0
    hang, brings, who = [], [], []
    for o, row in enumerate(hm):
        members = [int(c) for c in row]
        for a in [c for c in members if on_p[c]] or members:
            hang.append(a)
            brings.append([c for c in members if c != a])
            who.append(o)
    lists = [[] for _ in range(no)]
    for o, row in enumerate(brings):
        for c in row:
            lists[c].append(o)
    rn = np.array([len(x) for x in lists], np.int32)
    if (rn[~on_p] == 0).any():
        return "dead", None, 0
    ro = np.full((no, rn.max()), -1, np.int32)
    rng = np.random.default_rng(seed)
    for c in range(no):
        ro[c, :rn[c]] = rng.permutation(np.array(lists[c], np.int32))
    sol = np.zeros(no, np.int32)
    cls = np.asarray(loop_class, np.int32)[np.array(who, np.int64)]
    d, nodes = _search_budget(np.array(hang, np.int32), np.array(brings, np.int32), ro, rn, on_p,
                              rng.permutation(no).astype(np.int32), cap, sol, S - 1, cls, budget)
    if d == -2:
        return "open", None, int(nodes)
    if d == -1:
        return "dead", None, int(nodes)
    return "works", [who[o] for o in sol[:d]], int(nodes)


def finish_budget(text: str, symbol: int, budget: int, cap: int, seed: int = 0, barred=(), n: int = 7):
    """One record.  symbol and barred: symbols 0 to n-1.  budget >= 1 (for 0 use finish.py)."""
    D, why = setup(text, n)
    if D is None:
        return dict(route=text, result=why)
    t = D["t"]
    hm, use, on_p = pair_problem(D)
    lo = int(min(int(x[0]) for x in t.tc_names))
    hop = np.array([int(t.tc_names[q][0]) - lo for q in use])
    keep = ~np.isin(hop, list(barred))
    t0 = time.time()
    res, chosen, nodes = search_budget(hm[keep], on_p, (hop[keep] == symbol).astype(np.int32), budget, cap, seed)
    rec = dict(route=text, still=[z + 1 for z in barred], rare=symbol + 1, budget=budget, result=res, nodes=nodes,
               seconds=round(time.time() - t0, 1))
    if res == "works":
        loops = set()
        for o in chosen:
            q = int(use[keep][o])
            loops.add(q)
            loops.add(int(D["sq"][q]))
        loops = sorted(loops)
        w = build_string(text, loops, n, 0)
        assert w is not None and is_superpermutation(w, n), text
        rec.update(length=len(w), mirror=renamed(w) == renamed(w[::-1]), loops=loops, string=w,
                   rare_pairs=int(sum(int(t.tc_names[q][0]) - lo == symbol for q in loops)) // 2)
    return rec


if __name__ == "__main__":
    text, cap, symbol, budget = sys.argv[1], int(float(sys.argv[2])), int(sys.argv[3]) - 1, int(sys.argv[4])
    seed = int(sys.argv[5]) if len(sys.argv) > 5 else 0
    barred = [int(c) - 1 for c in sys.argv[6].split(",")] if len(sys.argv) > 6 else []
    rec = finish_budget(text, symbol, budget, cap, seed, barred)
    print({k: v for k, v in rec.items() if k not in ("loops", "string")}, flush=True)
    if rec.get("string"):
        print(rec["string"])
