"""Weights for the price bound of `longpaths.cpp` (docs/price_bound.md).

    python experiments/long_paths/weights.py TABLE PRE SAMPLES OUT [MMAX]

TABLE comes from tables.py (joins 321 and [4321] or any other, rows of 6, 4 and 3), PRE is the text of a partial
main path, SAMPLES a file with partial main paths below it (`longpaths` with DUMP writes them), OUT the weights that
`longpaths` reads with PRE and PRICE.  MMAX: the most rows of a main path.

A finished string of 5764 + C letters is a main path and whole 2-cycles ("loops") with C = rows + letters of joins
beyond three + loops.  The weights are a dual solution of a linear program over what may still come below PRE:

    lam[c]   worth of 1-cycle c          (each must be covered once)
    pi[e]    worth of state e            (a row starts where the join before it ended)
    mu[q]    <= 0, room in 2-cycle q     (a loop, a row of 6 or 4, or two rows of 3)
    kap      worth of one more row       (at most MMAX rows), <= 0

They hold for everything below PRE, and they are chosen to be best on average at SAMPLES (each counted up to TOP).
`check` recomputes every inequality they rest on.  Only then is the file written.
"""
from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

import highspy
import numpy as np
import scipy.sparse as sp

LENS = (6, 4, 3)
TOL = 1e-9


def load(path):
    """The tables of tables.py, with the 1-cycles and ends of every row and the 2-cycle it lies in."""
    with open(path, "rb") as fh:
        NP, NC, NQ, NN, NJ, NR, TM = struct.unpack("7i", fh.read(28))

        def rd(*shape):
            return np.frombuffer(fh.read(4 * int(np.prod(shape))), np.int32).reshape(shape)
        cyc, w1i, w2, thr, mem, jt = rd(NP), rd(NP), rd(NP), rd(NC, 7), rd(NQ, 6), rd(NN, NP)
        cost, ji, rows = rd(NN), rd(NJ), rd(NR)
    assert set(rows) <= set(LENS), "rows of 6, 4 and 3 only"
    rc, end, e = np.zeros((NP, 6), int), np.zeros((NP, 6), int), np.arange(NP)
    for q in range(6):
        rc[:, q] = cyc[e]
        end[:, q] = w1i[e]
        e = w2[w1i[e]]
    number = {tuple(sorted(m)): i for i, m in enumerate(mem)}
    line = np.array([number[tuple(sorted(r))] for r in rc])
    names = Path(str(path) + ".names").read_text().split()
    return dict(NP=NP, NC=NC, NQ=NQ, mem=mem, jt=jt, extra=cost // 5, ji=[int(j) for j in ji], names=names,
                rows=[int(r) for r in rows], rc=rc, end=end, line=line)


def room(d):
    return 1.0 if d > 3 else 0.5


class State:
    """A partial main path: free 1-cycles, room left in every 2-cycle, state at its end, cost, rows."""

    def __init__(self, T, text):
        self.free = np.ones(T["NC"], bool)
        self.room = np.ones(T["NQ"])
        self.cost = self.rows = 0
        x = None
        for join, d in re.findall(r"(?:\[(\d+)\])?(\d)", text):
            j, d = T["names"].index(join or "321"), int(d)
            e = T["jt"][j, x] if self.rows else 0
            cs = T["rc"][e, :d]
            assert self.free[cs].all(), "a 1-cycle twice"
            self.free[cs] = False
            self.room[T["line"][e]] -= room(d)
            self.cost += 1 + (int(T["extra"][j]) if self.rows else 0)
            self.rows += 1
            x = T["end"][e, d - 1]
        self.x = x


def options(T, top):
    """Everything that may still come below TOP: rows as (length, starts), loops as (2-cycle, parent or -1)."""
    rows = [(d, np.nonzero(top.free[T["rc"][:, :d]].all(axis=1))[0]) for d in T["rows"]]
    hit = (~top.free[T["mem"]]).sum(1)
    loops = [(q, p) for q in range(T["NQ"]) if hit[q] <= 1 for p in ([-1] if hit[q] else T["mem"][q])]
    return rows, loops


def solve(T, top, samples, mmax, cap, time_limit=100):
    NC, NP, NQ, K = T["NC"], T["NP"], T["NQ"], len(samples)
    F, Q = NC, NC + NP
    MORE, SRC = Q + NQ, Q + NQ + 1
    R, C, V, cost, n = [], [], [], [], 0

    def put(r, c, v):
        R.append(np.atleast_1d(r)), C.append(np.broadcast_to(c, np.shape(R[-1])))
        V.append(np.broadcast_to(np.asarray(v, float), np.shape(R[-1])))
    rows, loops = options(T, top)
    for i, s in enumerate(samples):
        for j in T["ji"]:
            put([F + T["jt"][j, s.x], SRC + i], n, [-1, 1])
            cost.append(T["extra"][j])
            n += 1
    for d, es in rows:
        for j in T["ji"] + [None]:                         # None: the main path ends here
            idx = np.arange(n, n + len(es))
            n += len(es)
            for q in range(d):
                put(T["rc"][es, q], idx, 1)
            put(F + es, idx, 1)
            if j is not None:
                put(F + T["jt"][j, T["end"][es, d - 1]], idx, -1)
            put(Q + T["line"][es], idx, room(d))
            put(np.full(len(es), MORE), idx, 1)
            cost += [1 + (0 if j is None else T["extra"][j])] * len(es)
    for q, p in loops:
        put([c for c in T["mem"][q] if top.free[c] and c != p] + [Q + q], n, 1)
        cost.append(1)
        n += 1
    share, lo, hi = 1 / K, np.zeros(SRC + K), np.zeros(SRC + K)
    for i, s in enumerate(samples):                        # one more column each: this sample counts up to `cap` only
        rhs = np.concatenate([s.free, np.zeros(NP), s.room, [mmax - s.rows]])
        hi[:SRC] += share * rhs
        lo[:SRC] += share * rhs
        nz = np.nonzero(rhs)[0]
        put(nz, n, rhs[nz]), put(SRC + i, n, 1)
        cost.append(cap - s.cost)
        n += 1
    hi[SRC:] = share
    inf = highspy.kHighsInf
    lo[Q:SRC] = -inf
    A = sp.csc_matrix((np.concatenate(V), (np.concatenate(R), np.concatenate(C))), shape=(SRC + K, n))
    lp = highspy.HighsLp()
    lp.num_col_, lp.num_row_ = n, SRC + K
    upper = np.full(n, inf)
    upper[n - K:] = share
    lp.col_cost_, lp.col_lower_, lp.col_upper_ = np.array(cost, float), np.zeros(n), upper
    lp.row_lower_, lp.row_upper_ = lo, hi
    lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    lp.a_matrix_.start_, lp.a_matrix_.index_, lp.a_matrix_.value_ = A.indptr, A.indices, A.data
    h = highspy.Highs()
    for k, v in dict(output_flag=False, time_limit=float(time_limit), solver="ipm", threads=1).items():
        h.setOptionValue(k, v)
    h.passModel(lp)
    h.run()
    if h.getModelStatus() != highspy.HighsModelStatus.kOptimal:
        return None
    y = np.array(h.getSolution().row_dual)
    pi = y[F:Q]
    end = np.minimum(0, np.min([T["extra"][j] + pi[T["jt"][j]] for j in T["ji"]], axis=0))
    return dict(lam=np.where(top.free, y[:NC], 0), pi=pi, mu=np.minimum(y[Q:MORE], 0), kap=float(min(y[MORE], 0)), end=end)


def check(T, top, w):
    """The largest violation of an inequality the bound rests on (0 up to rounding when the weights are good)."""
    rows, loops = options(T, top)
    worst = 0.0
    for d, es in rows:
        slack = (1 - w["lam"][T["rc"][es, :d]].sum(1) - w["pi"][es] - w["mu"][T["line"][es]] * room(d) - w["kap"]
                 + w["end"][T["end"][es, d - 1]])
        worst = max(worst, -slack.min(initial=0))
    for j in T["ji"]:
        worst = max(worst, (w["end"] - T["extra"][j] - w["pi"][T["jt"][j]]).max())
    worst = max(worst, w["end"].max(), w["mu"].max(), w["kap"])
    for q, p in loops:
        worst = max(worst, sum(w["lam"][c] for c in T["mem"][q] if c != p) + w["mu"][q] - 1)
    return float(worst)


def bound(w, s, mmax):
    """A lower bound on the cost of every finished string below the partial main path s (itself below PRE)."""
    return float(s.cost + w["lam"][s.free].sum() + (w["mu"] * s.room).sum() + w["kap"] * (mmax - s.rows) + w["end"][s.x])


def write(w, top, mmax, out):
    with open(out, "wb") as fh:
        fh.write(struct.pack("3d", top.rows, bound(w, top, mmax), w["kap"]))
        for a in (w["lam"], w["end"], w["mu"]):
            fh.write(np.asarray(a, np.float64).tobytes())


def make(T, pre, texts, out, mmax=74, cap=140.6):
    top = State(T, pre)
    samples = [State(T, t) for t in texts]
    w = solve(T, top, samples, mmax, cap)
    if w is None:
        return None
    bad = check(T, top, w)
    if bad > TOL:
        raise ValueError(f"weights break an inequality by {bad}")
    write(w, top, mmax, out)
    return w, [bound(w, s, mmax) for s in samples]


if __name__ == "__main__":
    T = load(sys.argv[1])
    texts = [t for t in Path(sys.argv[3]).read_text().split() if t.startswith(sys.argv[2])]
    more = [int(a) for a in sys.argv[5:]]
    r = make(T, sys.argv[2], texts[:60], sys.argv[4], *more)
    print("no weights" if r is None else f"{len(r[1])} samples, mean bound {np.mean(r[1]):.2f}, above 140: {np.mean(np.array(r[1]) > 140.000001):.0%}")
