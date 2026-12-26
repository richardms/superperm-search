"""Finish a main path with whole 2-cycles by random repair instead of exact search (needs numba).

A finish is a set of loops (whole 2-cycles) that, together with the main path, forms a tree on the 1-cycles:
every loop hangs from one 1-cycle already reached and brings in the others.  Here the loops in hand always
form a forest: the tree of the main path and "floating" trees that hang from nothing yet.  One move adds a
loop through a 1-cycle of a floating tree.  Where two of its 1-cycles are already in one tree, the loops that
brought the deeper ones are taken out (their sub-trees stay whole and float).  A move that takes out more than
one loop is accepted with probability exp(-(taken out - 1) / temp).  The path is finished when nothing floats.

"works" comes with loops that build a checked string.  Running out of moves proves nothing.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
from numba import njit

from superperm.kernel import tables
from superperm.routes import build_string, lay


@njit(cache=True)
def _cost(e, hm, on, pe, att, rt, dp, rem):
    """Loops that must be taken out before loop e can be added: fills rem, returns how many."""
    S = hm.shape[1]
    NR = on.shape[0]
    for i in range(S):
        v = hm[e, i]
        d = 0
        while True:
            if on[v]:
                r = NR
                break
            p = pe[v]
            if p < 0:
                r = v
                break
            v = att[p]
            d += 1
        rt[i] = r
        dp[i] = d
    nrem = 0
    for i in range(S):
        det = False
        for j in range(S):
            if j != i and rt[j] == rt[i] and (dp[j] < dp[i] or (dp[j] == dp[i] and j < i)):
                det = True
                break
        if det:
            f = pe[hm[e, i]]
            new = True
            for q in range(nrem):
                if rem[q] == f:
                    new = False
            if new:
                rem[nrem] = f
                nrem += 1
    return nrem


@njit(cache=True)
def _repair(hm, vh, vn, on, B, seed, moves, temp, noise, tenure, sol, sola):
    np.random.seed(seed)
    NR = on.shape[0]
    U, S = hm.shape
    inF = np.zeros(U, np.bool_)
    att = np.full(U, -1, np.int32)
    pe = np.full(NR, -1, np.int32)
    fl = np.zeros(NR, np.int32)
    pos = np.full(NR, -1, np.int32)
    nfl = 0
    for v in range(NR):
        if not on[v]:
            pos[v] = nfl
            fl[nfl] = v
            nfl += 1
    nF = 0
    best = 0
    rt = np.zeros(S, np.int32)
    dp = np.zeros(S, np.int32)
    rem = np.zeros(S, np.int32)
    tabu = np.zeros(U, np.int64)
    it = 0
    while it < moves and nF < B:
        it += 1
        u = fl[np.random.randint(nfl)]
        while True:  # walk down the floating tree to a random 1-cycle of it
            cnt = 0
            for j in range(vn[u]):
                f = vh[u, j]
                if inF[f] and att[f] == u:
                    cnt += 1
            if cnt == 0 or np.random.random() < 0.5:
                break
            pick = np.random.randint(cnt)
            for j in range(vn[u]):
                f = vh[u, j]
                if inF[f] and att[f] == u:
                    if pick == 0:
                        w = u
                        while w == u:
                            w = hm[f, np.random.randint(S)]
                        u = w
                        break
                    pick -= 1
        e = -1
        bestc = 99
        ties = 0
        rnd = np.random.random() < noise
        for j in range(vn[u]):
            f = vh[u, j]
            if inF[f] or tabu[f] > it:
                continue
            c = 0 if rnd else _cost(f, hm, on, pe, att, rt, dp, rem)
            if c < bestc:
                bestc = c
                ties = 1
                e = f
            elif c == bestc:
                ties += 1
                if np.random.randint(ties) == 0:
                    e = f
        if e < 0:
            continue
        nrem = _cost(e, hm, on, pe, att, rt, dp, rem)
        if nrem > 1 and np.random.random() >= np.exp(-(nrem - 1) / temp):
            continue
        for q in range(nrem):
            f = rem[q]
            inF[f] = False
            tabu[f] = it + 1 + np.random.randint(tenure + 1)
            a = att[f]
            for i in range(S):
                w = hm[f, i]
                if w != a:
                    pe[w] = -1
                    pos[w] = nfl
                    fl[nfl] = w
                    nfl += 1
            att[f] = -1
        nF -= nrem
        a = -1  # the 1-cycle the new loop hangs from: the one in the tree of the main path, if any
        for i in range(S):
            v = hm[e, i]
            while True:
                if on[v]:
                    a = hm[e, i]
                    break
                p = pe[v]
                if p < 0:
                    break
                v = att[p]
            if a >= 0:
                break
        if a < 0:
            a = hm[e, np.random.randint(S)]
        for i in range(S):
            x = hm[e, i]
            if x == a:
                continue
            prev = x  # turn the floating tree of x so that x is its root
            f = pe[x]
            while f >= 0:
                nxt = att[f]
                fn = pe[nxt]
                att[f] = prev
                pe[nxt] = f
                prev = nxt
                f = fn
            q = pos[prev]  # prev is the old root: it no longer floats
            last = fl[nfl - 1]
            fl[q] = last
            pos[last] = q
            nfl -= 1
            pos[prev] = -1
            pe[x] = e
        inF[e] = True
        att[e] = a
        nF += 1
        if nF > best:
            best = nF
    k = 0
    for f in range(U):
        if inF[f]:
            sol[k] = f
            sola[k] = att[f]
            k += 1
    return nF, best, it


def setup(text: str, n: int = 7, start=0):
    """-> (members of each usable 2-cycle, their numbers, lists per 1-cycle, on-path flags, loops needed) or None."""
    k = lay(text, n, start)
    if k is None:
        return None
    t = tables(n)
    nr, nb = t.n_cycles, n - 2
    on = np.zeros(nr, bool)
    on[k.cycles] = True
    if (nr - len(k.cycles)) % nb:
        return None
    hits = on[t.tc_cycles].sum(axis=1)
    hits[sorted(k.forbidden)] = 99
    use = np.flatnonzero(hits <= 1).astype(np.int32)
    hm = t.tc_cycles[use].astype(np.int32)
    lists = [[] for _ in range(nr)]
    for o, row in enumerate(hm):
        for c in row:
            lists[int(c)].append(o)
    vn = np.array([len(x) for x in lists], np.int32)
    vh = np.full((nr, max(1, vn.max())), -1, np.int32)
    for c in range(nr):
        vh[c, :vn[c]] = lists[c]
    return hm, use, vh, vn, on, (nr - len(k.cycles)) // nb


def repair(text: str, n: int = 7, start=0, moves: int = 20_000_000, temp: float = 0.2, seed: int = 0,
           noise: float = 0.1, tenure: int = 10):
    """-> ("works", loops, moves used) / ("dead", None, 0) when the count cannot fit / ("open", best, moves used)."""
    s = setup(text, n, start)
    if s is None:
        return "dead", None, 0
    hm, use, vh, vn, on, B = s
    if B == 0:
        return ("works", [], 0) if build_string(text, [], n, start) else ("dead", None, 0)
    if not len(use) or (vn[~on] == 0).any():
        return "dead", None, 0
    sol, sola = np.zeros(len(use), np.int32), np.zeros(len(use), np.int32)
    nF, best, used = _repair(hm, vh, vn, on, B, seed, moves, temp, noise, tenure, sol, sola)
    if nF < B:
        return "open", int(best), int(used)
    loops = sorted(int(use[o]) for o in sol[:B])
    assert build_string(text, loops, n, start), text
    return "works", loops, int(used)


if __name__ == "__main__":
    import time

    text = sys.argv[1]
    moves = int(float(sys.argv[2])) if len(sys.argv) > 2 else 20_000_000
    temp = float(sys.argv[3]) if len(sys.argv) > 3 else 0.4
    for seed in range(int(sys.argv[4]) if len(sys.argv) > 4 else 1):
        t0 = time.time()
        res, loops, used = repair(text, 7, 0, moves, temp, seed)
        print(seed, res, loops if res != "works" else len(loops), used, round(time.time() - t0, 1), "s", flush=True)
