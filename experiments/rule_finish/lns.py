"""Random repair, then exact re-solving of small regions, to finish a main path (needs numba).

The state is a forest of loops as in repair.py.  One step takes out the loops around a 1-cycle that is not
yet brought in, and lets the exact search of superperm/forest.py (same branching rule) put loops back from
there, with a node cap.  The deepest state it reaches replaces the current one if it has at least as many
loops.  "works" comes with loops that build a checked string; running out of time proves nothing.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import time

import numpy as np
from numba import njit

from superperm.routes import build_string
from repair import _repair, setup


@njit(cache=True)
def _search_from(oa, orr, ro, rn, onk, prio, cap, init, ninit, sol, NB):
    """Exact search starting from the loops init[:ninit]; -> (most loops reached, nodes); sol = that state."""
    NR = onk.shape[0]
    no = oa.shape[0]
    cov = onk.copy()
    kill = np.zeros(no, np.int32)
    cn = np.zeros(NR, np.int32)
    par = np.full(NR, -1, np.int32)
    rem = 0
    for r in range(NR):
        if not onk[r]:
            rem += 1
            cn[r] = rn[r]
    for q in range(ninit):
        o = init[q]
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
        rem -= NB
        sol[q] = o
    D = rem // NB + 2
    sr = np.zeros(D, np.int32)
    si = np.zeros(D, np.int32)
    so = np.zeros(D, np.int32)
    dep = 0
    nodes = 0
    sel = True
    bestdep = 0
    while True:
        if sel:
            if dep > bestdep:
                bestdep = dep
                for i in range(dep):
                    sol[ninit + i] = so[i]
            if rem == 0:
                return ninit + dep, nodes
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
                return ninit + bestdep, nodes
            o = so[dep]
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
            return ninit + bestdep, nodes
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
        rem -= NB
        so[dep] = o
        dep += 1
        sel = True


def finish(text: str, n: int = 7, start=0, seconds: float = 60.0, seed: int = 0, moves: int = 10_000_000,
           temp: float = 0.2, cap: int = 3000, verbose: bool = False):
    """-> ("works", loops, steps) / ("dead", None, 0) / ("open", most loops reached, steps)."""
    s = setup(text, n, start)
    if s is None:
        return "dead", None, 0
    hm, use, vh, vn, on, B = s
    if B == 0:
        return ("works", [], 0) if build_string(text, [], n, start) else ("dead", None, 0)
    if not len(use) or (vn[~on] == 0).any():
        return "dead", None, 0
    nr, S = len(on), hm.shape[1]
    rng = np.random.default_rng(seed)
    sol, sola = np.zeros(len(use), np.int32), np.zeros(len(use), np.int32)
    nF, best, used = _repair(hm, vh, vn, on, B, seed, moves, temp, 0.05, 10, sol, sola)
    # options: (loop, the 1-cycle it hangs from)
    oq, oa, orr, index = [], [], [], {}
    for q in range(len(use)):
        members = [int(c) for c in hm[q]]
        for a in [c for c in members if on[c]] or members:
            index[(q, a)] = len(oq)
            oq.append(q)
            oa.append(a)
            orr.append([c for c in members if c != a])
    oq, oa, orr = np.array(oq, np.int32), np.array(oa, np.int32), np.array(orr, np.int32)
    lists = [[] for _ in range(nr)]
    for o, row in enumerate(orr):
        for c in row:
            lists[int(c)].append(o)
    rn = np.array([len(x) for x in lists], np.int32)
    ro = np.full((nr, rn.max()), -1, np.int32)
    cur = np.array([index[(int(sol[i]), int(sola[i]))] for i in range(nF)], np.int32)
    near = [sorted({int(c) for q in vh[v, :vn[v]] for c in hm[q]}) for v in range(nr)]
    out = np.zeros(B + 2, np.int32)
    t0, steps = time.time(), 0
    while len(cur) < B and time.time() - t0 < seconds:
        steps += 1
        brought = np.zeros(nr, bool)
        brought[orr[cur].ravel()] = True
        free = np.flatnonzero(~brought & ~on)
        x = int(rng.choice(free))
        region = set(near[x])
        for _ in range(int(rng.integers(0, 3))):
            region |= set(near[int(rng.choice(sorted(region)))])
        reg = np.zeros(nr, bool)
        reg[sorted(region)] = True
        keep = cur[~reg[orr[cur]].any(axis=1)]
        for c in range(nr):
            ro[c, :rn[c]] = rng.permutation(np.array(lists[c], np.int32))
        got, nodes = _search_from(oa, orr, ro, rn, on, rng.permutation(nr).astype(np.int32), cap, keep, len(keep), out, S - 1)
        if got >= len(cur):
            if verbose and got > len(cur):
                print("  step", steps, "loops", got, "of", B, round(time.time() - t0, 1), "s", flush=True)
            cur = out[:got].copy()
    if len(cur) < B:
        return "open", int(len(cur)), steps
    loops = sorted(int(use[oq[o]]) for o in cur)
    assert build_string(text, loops, n, start), text
    return "works", loops, steps


if __name__ == "__main__":
    text = sys.argv[1]
    seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0
    for seed in range(int(sys.argv[3]) if len(sys.argv) > 3 else 1):
        t0 = time.time()
        res, loops, steps = finish(text, 7, 0, seconds, seed, verbose=True)
        print(seed, res, loops if res != "works" else len(loops), steps, round(time.time() - t0, 1), "s", flush=True)
