"""Knuth's estimate (see tree_size.py) for other rules of which 1-cycle to branch on next (issue 151).

mode 0: the rule of our exact search (the uncovered 1-cycle with the fewest live options, ties by PRIO);
mode 1: the fewest options that also pass the tree check;
mode 2: rule 0, but options after which some 1-cycle next to them has no live option left are dropped (a one-step
        look-ahead, so a smaller tree whose steps cost more);
mode 3: among the 8 uncovered 1-cycles first by rule 0, the one with the fewest options left after that look-ahead.

    python experiments/wall/other_orders.py DIVES ROUTE [ROUTE ...]

prints, for each main path, its rows and for each mode the base-10 logarithm of the estimate and the seconds.
"""
import math
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tree_size import fs, options  # noqa: E402


@njit(cache=True)
def _apply(o, orr, ro, rn, oa, cov, par, kill, cn, NB):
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


@njit(cache=True)
def _undo(o, orr, ro, rn, cov, par, kill, cn, NB):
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


@njit(cache=True)
def _valid(o, oa, orr, onk, cov, par, kill, NB):
    if kill[o] != 0:
        return False
    x = oa[o]
    while (not onk[x]) and cov[x]:
        x = par[x]
    if not onk[x]:
        for b in range(NB):
            if orr[o, b] == x:
                return False
    return True


@njit(cache=True)
def _dead_after(o, oa, orr, ro, rn, onk, cov, par, kill, cn, NB):
    # apply o; is there an uncovered 1-cycle (touching o's killed options) with no live option?
    _apply(o, orr, ro, rn, oa, cov, par, kill, cn, NB)
    bad = False
    for b in range(NB):
        c = orr[o, b]
        for j in range(rn[c]):
            o2 = ro[c, j]
            for b2 in range(NB):
                c2 = orr[o2, b2]
                if (not cov[c2]) and cn[c2] == 0:
                    bad = True
    _undo(o, orr, ro, rn, cov, par, kill, cn, NB)
    return bad


@njit(cache=True)
def probe(oa, orr, ro, rn, onk, prio, NB, nprobe, seed, mode):
    np.random.seed(seed)
    NR = onk.shape[0]
    no = oa.shape[0]
    ests = np.zeros(nprobe)
    cand = np.zeros(ro.shape[1] + 1, np.int32)
    keys = np.zeros(NR, np.int64)
    nfound = 0
    for p in range(nprobe):
        cov = onk.copy()
        kill = np.zeros(no, np.int32)
        cn = np.zeros(NR, np.int32)
        par = np.full(NR, -1, np.int32)
        rem = 0
        for r in range(NR):
            if not onk[r]:
                rem += 1
                cn[r] = rn[r]
        est = 0.0
        prod = 1.0
        while True:
            if rem == 0:
                nfound += 1
                break
            r = -1
            if mode == 1:
                bc = 1 << 30
                bp = 0
                for q in range(NR):
                    if cov[q] or cn[q] > bc:
                        continue
                    t = 0
                    for i in range(rn[q]):
                        if _valid(ro[q, i], oa, orr, onk, cov, par, kill, NB):
                            t += 1
                    if t < bc or (t == bc and prio[q] < bp):
                        r = q
                        bc = t
                        bp = prio[q]
                        if t == 0:
                            break
            elif mode == 3:
                nk = 0
                for q in range(NR):
                    if not cov[q]:
                        keys[nk] = cn[q] * 1000000 + prio[q] * 1000 + 0
                        nk += 1
                # pick the 8 smallest keys
                bestt = 1 << 30
                kk = keys[:nk].copy()
                kk.sort()
                lim = kk[min(7, nk - 1)]
                for q in range(NR):
                    if cov[q]:
                        continue
                    if cn[q] * 1000000 + prio[q] * 1000 > lim:
                        continue
                    t = 0
                    for i in range(rn[q]):
                        o = ro[q, i]
                        if _valid(o, oa, orr, onk, cov, par, kill, NB):
                            if not _dead_after(o, oa, orr, ro, rn, onk, cov, par, kill, cn, NB):
                                t += 1
                    if t < bestt:
                        bestt = t
                        r = q
                        if t == 0:
                            break
            else:
                bc = 1 << 30
                bp = 0
                for q in range(NR):
                    if cov[q]:
                        continue
                    c = cn[q]
                    if c < bc or (c == bc and prio[q] < bp):
                        r = q
                        bc = c
                        bp = prio[q]
                        if c == 0:
                            break
            d = 0
            for i in range(rn[r]):
                o = ro[r, i]
                if _valid(o, oa, orr, onk, cov, par, kill, NB):
                    if mode >= 2 and _dead_after(o, oa, orr, ro, rn, onk, cov, par, kill, cn, NB):
                        continue
                    cand[d] = o
                    d += 1
            if d == 0:
                break
            prod *= d
            est += prod
            o = cand[np.random.randint(d)]
            _apply(o, orr, ro, rn, oa, cov, par, kill, cn, NB)
            rem -= NB
        ests[p] = est
    return ests, nfound


def estimate(text, dives, seed, mode):
    """-> (mean estimate, dives that ended in a finish), or None if no finish can fit."""
    s = options(text)
    if s is None:
        return None
    hang, brings, ro, rn, on = s
    ests, nf = probe(hang, brings, ro, rn, on, fs.PRIO, fs.NB, dives, seed, mode)
    return float(ests.mean()), int(nf)


if __name__ == "__main__":
    dives = int(sys.argv[1])
    for route in sys.argv[2:]:
        line = []
        for mode in (0, 1, 2, 3):
            t0 = time.time()
            m, nf = estimate(route, dives, 1, mode)
            line += [round(math.log10(max(m, 1)), 1), round(time.time() - t0, 1)]
        print(route, *line, flush=True)
