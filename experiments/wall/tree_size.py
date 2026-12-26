"""Knuth's estimate of how many steps our exact search needs on a main path (issue 151).

D. E. Knuth, "Estimating the efficiency of backtrack programs", Mathematics of Computation 29 (1975) 121-136.
A dive starts at the root of the search of `fast_settle` (the search of `settle`, superperm/forest.py) and follows
its rule: the uncovered 1-cycle with the fewest live options, ties broken by the fixed order PRIO. At each level it
counts the d_k options that pass the tree check, takes one of them at random and goes on, until a 1-cycle has no
option left (or a finish is found). Then d_1 + d_1 d_2 + d_1 d_2 d_3 + ... is an unbiased estimate of the number
of steps the full search takes (one step per option placed), because the search visits every node of the tree.
The mean over many dives is the estimate. Heavy-tailed trees make it low more often than high.

    python experiments/wall/tree_size.py IN.jsonl OUT.jsonl DIVES [SEED]

IN has one main path per line (`route`, `rows`); OUT gets `est` (the mean), `se` (its standard error), `deepest`
(levels of the deepest dive), `need` (loops a finish needs), `finishes` (dives that ended in a finish).
Main paths already in OUT are skipped.
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "mid_lengths"))
import fast_settle as fs  # noqa: E402
from superperm.routes import lay  # noqa: E402


def options(text):
    """The options of fast_settle for this main path: (hang, brings, ro, rn, on), or None if no finish can fit."""
    k = lay(text, fs.N, 0)
    on = np.zeros(fs.NR, bool)
    on[k.cycles] = True
    if (fs.NR - len(k.cycles)) % fs.NB:
        return None
    hits = on[fs.TC].sum(axis=1)
    hits[sorted(k.forbidden)] = 99
    sel = (hits <= 1)[fs.OPT_Q] & ((hits[fs.OPT_Q] == 0) | on[fs.OPT_HANG])
    if not sel.any():
        return None
    hang = np.ascontiguousarray(fs.OPT_HANG[sel])
    brings = np.ascontiguousarray(fs.OPT_BRINGS[sel])
    flat = brings.reshape(-1)
    order = np.argsort(flat, kind="stable")
    rn = np.bincount(flat, minlength=fs.NR).astype(np.int32)
    ro = np.full((fs.NR, max(int(rn.max()), 1)), -1, np.int32)
    starts = np.concatenate(([0], np.cumsum(rn)[:-1]))
    cs = flat[order]
    ro[cs, np.arange(len(order)) - starts[cs]] = (order // fs.NB).astype(np.int32)
    return hang, brings, ro, rn, on


@njit(cache=True)
def _dives(oa, orr, ro, rn, onk, prio, NB, ndives, seed):
    np.random.seed(seed)
    NR = onk.shape[0]
    no = oa.shape[0]
    ests = np.zeros(ndives)
    depths = np.zeros(ndives, np.int32)
    cand = np.zeros(ro.shape[1] + 1, np.int32)
    finishes = 0
    for p in range(ndives):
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
        dep = 0
        while True:
            if rem == 0:
                finishes += 1
                break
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
            r = best
            d = 0
            for i in range(rn[r]):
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
                        cand[d] = o
                        d += 1
            if d == 0:
                break
            prod *= d
            est += prod
            o = cand[np.random.randint(d)]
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
            dep += 1
        ests[p] = est
        depths[p] = dep
    return ests, depths, finishes


def estimate(text, dives=2000, seed=1):
    """-> dict(est, se, deepest, need, finishes), or None when the main path has no option at all."""
    s = options(text)
    if s is None:
        return None
    hang, brings, ro, rn, on = s
    ests, depths, finishes = _dives(hang, brings, ro, rn, on, fs.PRIO, fs.NB, dives, seed)
    return dict(est=float(ests.mean()), se=float(ests.std() / np.sqrt(dives)), deepest=int(depths.max()),
                need=int((fs.NR - int(on.sum())) // fs.NB), finishes=int(finishes))


if __name__ == "__main__":
    inp, outp, dives = sys.argv[1], sys.argv[2], int(sys.argv[3])
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    done = {json.loads(x)["route"] for x in open(outp)} if os.path.exists(outp) else set()
    t0 = time.time()
    with open(outp, "a") as fh:
        for r in map(json.loads, open(inp)):
            if r["route"] in done:
                continue
            e = estimate(r["route"], dives, seed) or {}
            fh.write(json.dumps(dict(route=r["route"], rows=r["rows"], **e)) + "\n")
            fh.flush()
    print("done", round(time.time() - t0), "s", flush=True)
