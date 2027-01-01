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

They hold for everything below PRE, and they are chosen to be best on average at SAMPLES (each counted up to CAP).
The program is solved in floating point.  `exact` then turns the solution into whole numbers (in units of 1/D) that
meet every inequality exactly, `check` recomputes them all, and the bound is compared in whole numbers from there on.
The file names its table, its prefix and its MMAX and ends with a checksum; `longpaths` refuses it for any other and
when it is damaged.  It does not recompute the inequalities.
(The repair in `exact` was proposed by Codex in the review of this program.)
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
D = 10 ** 9                  # must be PD of longpaths.cpp
MOST = 10 ** 4 * D           # no weight may be larger: every sum stays far inside 64 bits


def fnv(data):
    h = 1469598103934665603
    for b in data:
        h = (h ^ b) * 1099511628211 & (1 << 64) - 1
    return h


def load(path):
    """The tables of tables.py, with the 1-cycles and ends of every row and the 2-cycle it lies in."""
    with open(path, "rb") as fh:
        NP, NC, NQ, NN, NJ, NR, TM = struct.unpack("7i", fh.read(28))

        def rd(*shape):
            return np.frombuffer(fh.read(4 * int(np.prod(shape))), np.int32).reshape(shape)
        cyc, w1i, w2, thr, mem, jt = rd(NP), rd(NP), rd(NP), rd(NC, 7), rd(NQ, 6), rd(NN, NP)
        cost, ji, rows = rd(NN), rd(NJ), rd(NR)
    assert set(rows) <= set(LENS), "rows of 6, 4 and 3 only"
    assert (cost % 5 == 0).all()
    rc, end, e = np.zeros((NP, 6), int), np.zeros((NP, 6), int), np.arange(NP)
    for q in range(6):
        rc[:, q] = cyc[e]
        end[:, q] = w1i[e]
        e = w2[w1i[e]]
    number = {tuple(sorted(m)): i for i, m in enumerate(mem)}
    line = np.array([number[tuple(sorted(r))] for r in rc])
    names = Path(str(path) + ".names").read_text().split()
    key = [fnv(Path(str(path) + s).read_bytes()) for s in ("", ".names")]
    return dict(key=key, NP=NP, NC=NC, NQ=NQ, mem=mem, jt=jt, extra=cost // 5, ji=[int(j) for j in ji], names=names,
                rows=[int(r) for r in rows], rc=rc, end=end, line=line)


def room(d):
    return 1.0 if d > 3 else 0.5


def halves(d):
    return 2 if d > 3 else 1


class State:
    """A partial main path: free 1-cycles, room left in every 2-cycle, state at its end, cost, rows."""

    def __init__(self, T, text):
        self.free = np.ones(T["NC"], bool)
        self.room = np.ones(T["NQ"])
        self.cost = self.rows = 0
        x, self.text, self.steps = None, text, []
        if not re.fullmatch(r"\d(?:(?:\[\d+\])?\d)*", text):
            raise ValueError(f"not a partial main path: {text}")
        for join, d in re.findall(r"(?:\[(\d+)\])?(\d)", text):
            d, j = int(d), T["names"].index(join or "321") if self.rows else 0
            if d not in T["rows"] or (self.rows and j not in T["ji"]):
                raise ValueError("a row or a join this table does not have")
            e = T["jt"][j, x] if self.rows else 0
            cs = T["rc"][e, :d]
            assert self.free[cs].all(), "a 1-cycle twice"
            self.free[cs] = False
            self.room[T["line"][e]] -= room(d)
            self.cost += 1 + (int(T["extra"][j]) if self.rows else 0)
            self.rows += 1
            self.steps.append((j, d))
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
    return y if np.isfinite(y).all() else None


def excess(T, top, w):
    """For every row and every loop that may still come: by how much it is worth more than it costs, and how many
    1-cycles it covers.  Whole numbers in units of 1/D."""
    rows, loops = options(T, top)
    for d, es in rows:
        yield d, (w["lam"][T["rc"][es, :d]].sum(1) + w["pi"][es] + w["mu"][T["line"][es]] * halves(d) + w["kap"]
                  - w["end"][T["end"][es, d - 1]] - D)
    yield 5, np.array([sum(int(w["lam"][c]) for c in T["mem"][q] if c != p) + 2 * int(w["mu"][q]) - D for q, p in loops], np.int64)


def ends(T, pi):
    return np.minimum(0, np.min([int(T["extra"][j]) * D + pi[T["jt"][j]] for j in T["ji"]], axis=0))


def exact(T, top, y):
    """Whole-number weights from the dual solution y.  mu is stored for half the room of a 2-cycle.  What rounding broke
    is repaired by taking the same amount off every free 1-cycle: each must be covered, so its worth may have any sign."""
    F, Q, MORE = T["NC"], T["NC"] + T["NP"], T["NC"] + T["NP"] + T["NQ"]
    if np.abs(y[:MORE + 1]).max() * D > MOST / 2:
        return None
    pi = np.rint(y[F:Q] * D).astype(np.int64)
    w = dict(lam=np.where(top.free, np.rint(y[:F] * D), 0).astype(np.int64), pi=pi, end=ends(T, pi),
             mu=np.minimum(np.floor(y[Q:MORE] * D / 2), 0).astype(np.int64), kap=min(int(np.floor(y[MORE] * D)), 0))
    shift = max([0] + [-(-int(e.max()) // n) for n, e in excess(T, top, w) if len(e)])
    w["lam"][top.free] -= shift
    return w


def check(T, top, w):
    """The largest violation of an inequality the bound rests on, in units of 1/D: 0 when the weights are good."""
    worst = max([0] + [int(e.max()) for _, e in excess(T, top, w) if len(e)])
    worst = max(worst, int((w["end"] - ends(T, w["pi"])).max()), int(w["mu"].max()), int(w["kap"]), int(w["end"].max()))
    return max(worst, int(np.abs(w["lam"][~top.free]).max(initial=0)))


def bound(w, s, mmax):
    """A lower bound, in units of 1/D, on the cost of every finished string below the partial main path s (itself
    below PRE)."""
    return (s.cost * D + int(w["lam"][s.free].sum()) + int((w["mu"] * np.rint(2 * s.room).astype(np.int64)).sum())
            + int(w["kap"]) * (mmax - s.rows) + int(w["end"][s.x]))


def write(T, w, top, mmax, out):
    if not all(np.issubdtype(np.asarray(w[k]).dtype, np.signedinteger) for k in ("lam", "pi", "end", "mu", "kap")):
        raise ValueError("weights must be whole numbers")
    bad = check(T, top, w)
    if bad:
        raise ValueError(f"weights break an inequality by {bad / D}")
    head = [bound(w, top, mmax), int(w["kap"])]
    if max(map(abs, head + [int(np.abs(w[k]).max()) for k in ("lam", "end", "mu")])) > MOST:
        raise ValueError("a weight is out of range")
    data = b"PRICE2\0\0" + struct.pack("<q2Q4q", D, *T["key"], mmax, top.rows, *head)
    data += b"".join(np.asarray(a, "<i8").tobytes() for a in (top.steps, w["lam"], w["end"], w["mu"]))
    Path(out).write_bytes(data + struct.pack("<Q", fnv(data)))


def make(T, pre, texts, out, mmax=74, cap=140.6):
    """Solve, make exact, write; the weights and the bound at every sample, or None when there are no weights."""
    top = State(T, pre)
    samples = [State(T, t) for t in texts]
    y = solve(T, top, samples, mmax, cap) if samples else None
    w = None if y is None else exact(T, top, y)
    if w is None:
        return None
    write(T, w, top, mmax, out)
    return w, [bound(w, s, mmax) / D for s in samples]


if __name__ == "__main__":
    T = load(sys.argv[1])
    texts = [t for t in Path(sys.argv[3]).read_text().split() if t.startswith(sys.argv[2])]
    r = make(T, sys.argv[2], texts[:60], sys.argv[4], *[int(a) for a in sys.argv[5:6]])
    if r is None:
        sys.exit("no weights: no sample below PRE, or the program was not solved")
    print(f"{len(r[1])} samples, mean bound {np.mean(r[1]):.2f}, above 140: {np.mean(np.array(r[1]) > 140):.0%}")
