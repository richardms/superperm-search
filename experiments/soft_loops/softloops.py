"""Soft loops (issue 53): a weight in [0, 1] on every usable loop of a main path, chosen to maximise log det of
the grounded Laplacian (Kirchhoff's theorem: a weighted count of spanning trees).

For a main path, x_P is the weight of usable loop P, with sum x_P = (off-path 1-cycles) / 5, the number of loops
a finish has.  Lambda(x) = sum x_P L_P, where L_P is the Laplacian of the six 1-cycles of P joined to each other,
and all 1-cycles of the main path are merged into one vertex, which is removed.  log det Lambda is concave in x;
its gradient in x_P is tr(Lambda^-1 L_P).  `soft` runs projected gradient ascent with a quadratic penalty for
every off-path 1-cycle that the weights cover less than once, projecting each step onto the weights with that
sum (`project`).  The penalty does not make the cover exact.

    python experiments/soft_loops/softloops.py OUT.jsonl [COUNT 91]
    python experiments/soft_loops/softloops.py --random OUT.jsonl [ORDERS 50]

The first scores the weights on the known main paths of 5,905 (data/cross_finish/every_finish_5905.jsonl): the AUC
for "this loop is in a known finish", against simple rules, and the steps that our exact search (fast_settle's)
needs for a first finish when it tries the options of high weight first.  The second gives the same steps for
ORDERS random orders of each main path, as a baseline.  numpy should run on one thread (OPENBLAS_NUM_THREADS=1):
with several, a busy machine makes it many times slower.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
for sub in ("", "experiments/never_hop", "experiments/mid_lengths"):
    sys.path.insert(0, str(ROOT / sub))
from whole import problem  # noqa: E402


def project(y, total, rounds=100):
    """Euclidean projection of y onto {x : 0 <= x <= 1, sum(x) = total}: x = clip(y - tau, 0, 1), with the one
    tau (found by bisection) that gives the sum.  Needs 0 <= total <= len(y)."""
    lo, hi = float(y.min()) - 1.0, float(y.max())               # sum len(y) at lo, 0 at hi
    for _ in range(rounds):
        tau = 0.5 * (lo + hi)
        if np.clip(y - tau, 0.0, 1.0).sum() > total:
            lo = tau
        else:
            hi = tau
    return np.clip(y - 0.5 * (lo + hi), 0.0, 1.0)


def soft(text, iters=400, lr=0.05, mu=20.0):
    """-> (usable loop numbers, their weights, the cover of every off-path 1-cycle)."""
    use, hm, on = problem(text)
    off = np.flatnonzero(~on)
    idx = -np.ones(len(on), np.int64)
    idx[off] = np.arange(len(off))
    m, nl = len(off), len(use)
    B = m / 5.0
    M = np.zeros((nl, m))                       # M[p, c] = 1: loop p holds off-path 1-cycle c
    for p, row in enumerate(idx[hm]):
        M[p, row[row >= 0]] = 1.0
    x = np.full(nl, B / nl)
    for _ in range(iters):
        lam = 6.0 * np.diag(M.T @ x) - (M.T * x) @ M
        inv = np.linalg.inv(lam)
        g = 6.0 * (M @ np.diag(inv)) - ((M @ inv) * M).sum(axis=1)
        short = np.minimum(M.T @ x - 1.0, 0.0)
        g -= 2.0 * mu * (M @ short)
        x = project(x + lr * g / (np.abs(g).max() + 1e-12), B)
    return use, x, M.T @ x


def auc(score, pos):
    """Chance that a positive outranks a negative (ties count one half)."""
    from collections import defaultdict
    order = np.argsort(score, kind="stable")
    ranks = np.empty(len(score))
    ranks[order] = np.arange(len(score), dtype=float)
    by = defaultdict(list)
    for i, v in enumerate(score):
        by[v].append(i)
    for same in by.values():
        ranks[same] = ranks[same].mean()
    npos, nneg = int(pos.sum()), int((~pos).sum())
    return float((ranks[pos].sum() - npos * (npos - 1) / 2) / (npos * nneg))


def first_finish(text, weight, cap=1e7):
    """Steps of fast_settle's search to its first finish, trying options in order of weight (None: its own)."""
    import fast_settle as fs
    from superperm.forest import _search
    from superperm.routes import lay
    k = lay(text, fs.N, 0)
    on = np.zeros(fs.NR, bool)
    on[k.cycles] = True
    hits = on[fs.TC].sum(axis=1)
    hits[sorted(k.forbidden)] = 99
    sel = np.flatnonzero((hits <= 1)[fs.OPT_Q] & ((hits[fs.OPT_Q] == 0) | on[fs.OPT_HANG]))
    if weight is not None:
        sel = sel[np.argsort(-weight[fs.OPT_Q[sel]], kind="stable")]
    hang = np.ascontiguousarray(fs.OPT_HANG[sel])
    brings = np.ascontiguousarray(fs.OPT_BRINGS[sel])
    flat = brings.reshape(-1)
    order = np.argsort(flat, kind="stable")
    rn = np.bincount(flat, minlength=fs.NR).astype(np.int32)
    ro = np.full((fs.NR, max(int(rn.max()), 1)), -1, np.int32)
    starts = np.concatenate(([0], np.cumsum(rn)[:-1]))
    cs = flat[order]
    ro[cs, np.arange(len(order)) - starts[cs]] = (order // fs.NB).astype(np.int32)
    sol = np.zeros(fs.NR, np.int32)
    d, nodes = _search(hang, brings, ro, rn, on, fs.PRIO, cap, sol, fs.NB)
    return ("works" if d >= 0 else "open" if d == -2 else "dead"), int(nodes)


def score(route, finishes, orders=True):
    """AUC of the soft weights and of simple rules for the loops of the known finishes, and the order test."""
    t0 = time.time()
    use, hm, on = problem(route)
    deg = np.zeros(len(on))
    for row in hm:
        deg[row] += 1
    rare = np.array([sum(1.0 / deg[c] for c in row if not on[c]) for row in hm])
    rarest = np.array([max(1.0 / deg[c] for c in row if not on[c]) for row in hm])
    free = np.array([float((~on[row]).sum()) for row in hm])
    _, x, cov = soft(route)
    pos = np.isin(use, sorted(set().union(*map(set, finishes))))
    out = dict(route=route, loops=len(use), finish_loops=int(pos.sum()), min_cover=round(float(cov.min()), 3),
               auc=dict(soft=auc(x, pos), rare=auc(rare, pos), rarest=auc(rarest, pos), free=auc(free, pos)))
    if orders:
        w_soft, w_rare = np.zeros(840), np.zeros(840)
        w_soft[use], w_rare[use] = x, rare
        out["first_finish"] = {name: first_finish(route, w) for name, w in
                               (("usual", None), ("soft", w_soft), ("rare", w_rare))}
    out["seconds"] = round(time.time() - t0, 1)
    return out


def random_orders(route, index, count=50):
    """first_finish with `count` random orders; order k of the main path numbered `index` has seed [index, k]."""
    return [first_finish(route, np.random.default_rng([index, k]).random(840)) for k in range(count)]


if __name__ == "__main__":
    rows = [json.loads(v) for v in open(ROOT / "data" / "cross_finish" / "every_finish_5905.jsonl")]
    if sys.argv[1] == "--random":
        orders = int(sys.argv[3]) if len(sys.argv) > 3 else 50
        with open(sys.argv[2], "w") as fh:
            for i, r in enumerate(rows):
                t0 = time.time()
                res = random_orders(r["route"], i, orders)
                fh.write(json.dumps(dict(route=r["route"], index=i, random=res,
                                         seconds=round(time.time() - t0, 2))) + "\n")
                fh.flush()
    else:
        count = int(sys.argv[2]) if len(sys.argv) > 2 else len(rows)
        with open(sys.argv[1], "w") as fh:
            for r in rows[:count]:
                fh.write(json.dumps(score(r["route"], r["finishes"])) + "\n")
                fh.flush()
