"""Filling a gap row by row: states, legal next rows, and beam search, the same for every method compared."""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm import routes as R  # noqa: E402
from superperm.kernel import tables  # noqa: E402

JOINS = ["321", "4321", "312", "4312", "132", "213"]
PEN = [0, 1, 0, 1, 0, 0]


class Board:
    def __init__(self, n):
        t = self.t = tables(n)
        self.n, self.nr, self.nq = n, t.n_cycles, t.n_two_cycles
        self.J = np.stack([R.join_table(n, c) for c in JOINS]).tolist()
        self.cyc, self.back, self.w2, self.tc = t.cyc.tolist(), t.w1_inv.tolist(), t.w2.tolist(), t.tc.tolist()
        self.members = np.array(t.tc_cycles)
        at = [[] for _ in range(self.nr)]
        for q, m in enumerate(self.members):
            for c in m:
                at[int(c)].append(q)
        self.at = np.array(at)


BOARDS = {}


def board(n):
    if n not in BOARDS:
        BOARDS[n] = Board(n)
    return BOARDS[n]


class State:
    """x: permutation left last. used: 1-cycles taken. part: loops the route uses in part. target: entry of the row
    after the gap or -1. rows, need: rows and score still to place (a row scores length - (n-2) * (1 + join penalty))."""
    __slots__ = ("b", "x", "used", "after", "part", "target", "rows", "need", "recent", "done")

    def options(self):
        """[(join, length, 1-cycles, exits)] that can still end with the right number of rows, score and place"""
        b, n, out = self.b, self.b.n, []
        for j in range(6):
            e, rings, exits = b.J[j][self.x], [], []
            for d in range(1, n):
                c = b.cyc[e]
                if c in self.used or c in rings:
                    break
                rings.append(c)
                x = b.back[e]
                exits.append(x)
                left = self.need - (d - (n - 2) * (1 + PEN[j]))
                if self.rows > 1:
                    ok = left <= self.rows - 1
                elif self.target < 0:
                    ok = left == 0
                else:
                    ok = any(b.J[q][x] == self.target and left == -(n - 2) * PEN[q] for q in range(6))
                if ok:
                    out.append((j, d, tuple(rings), tuple(exits)))
                e = b.w2[x]
        return out

    def step(self, o):
        s = State()
        j, d, rings, exits = o
        s.b, s.x, s.target, s.after = self.b, exits[-1], self.target, self.after
        s.used, s.part = self.used | set(rings), self.part | {self.b.tc[self.x]} | {self.b.tc[x] for x in exits}
        s.rows, s.need = self.rows - 1, self.need - (d - (self.b.n - 2) * (1 + PEN[j]))
        s.recent, s.done = (self.recent + [rings])[-3:], self.done + [(j, d)]
        return s


def start(text, i, j, n):
    b, rows, k, s = board(n), R.parse(text), R.lay(text, n), State()
    e = k.entries[i - 1]
    for _ in range(rows[i - 1][0] - 1):
        e = b.w2[b.back[e]]
    s.b, s.x, s.target = b, b.back[e], k.entries[j] if j < len(rows) else -1
    s.after = {c for row in k.rows[j:] for c in row}
    s.used = {c for row in k.rows[:i] for c in row} | s.after
    s.part = set()
    for q in [*range(i), *range(j, len(rows))]:
        e = k.entries[q]
        for r in range(rows[q][0]):
            x = b.back[e]
            if q != i - 1 or r < rows[q][0] - 1:
                s.part.add(b.tc[x])
            e = b.w2[x]
    s.rows, s.recent, s.done = j - i, [tuple(r) for r in k.rows[max(0, i - 3):i]], []
    s.need = sum(d for d, _ in rows[i:j]) - (n - 2) * (j - i) - (n - 2) * sum(len(a) - 3 for _, a in rows[i - 1:j] if a)
    return s


def fill_of(text, i, j):
    """the steps (join into the row, length) that put rows i..j-1 of this route in the gap"""
    rows = R.parse(text)
    return [(JOINS.index(rows[q - 1][1]), rows[q][0]) for q in range(i, j)]


def text_of(text, i, j, s):
    """whole route after a finished fill"""
    rows = R.parse(text)
    head = rows[:i - 1] + [(rows[i - 1][0], JOINS[s.done[0][0]])]
    mid = [(d, JOINS[s.done[k + 1][0]] if k + 1 < len(s.done) else "") for k, (_, d) in enumerate(s.done)]
    if j < len(rows):
        out = next(q for q in range(6) if s.b.J[q][s.x] == s.target)
        mid[-1] = (mid[-1][0], JOINS[out])
    return R.unparse(head + mid + rows[j:])


def beam(s0, score, width, noise=None):
    """Best-first by total log-probability, `width` partial fills kept per row. score(list of (state, options)) ->
    list of log-probability arrays. noise: numpy generator; adds Gumbel noise, so the beam is a random sample
    without repeats. Returns finished states, best first."""
    live = [(0.0, 0.0, s0)]
    for _ in range(s0.rows):
        opts = [s.options() for _, _, s in live]
        keep = [k for k in range(len(live)) if opts[k]]
        if not keep:
            return []
        lp = score([(live[k][2], opts[k]) for k in keep])
        nxt = []
        for k, p in zip(keep, lp):
            total = live[k][0] + np.asarray(p)
            if noise is None:
                rank = total
            else:                                     # stochastic beam search (Kool et al. 2019)
                g = total + noise.gumbel(size=len(total))
                m, z = live[k][1], g.max()
                v = m - g + np.log1p(-np.exp(np.minimum(g - z, -1e-12)))
                rank = m - np.maximum(v, 0) - np.log1p(np.exp(-np.abs(v)))
            nxt += [(float(a), float(r), k, o) for a, r, o in zip(total, rank, opts[k])]
        nxt.sort(key=lambda z: -z[1])
        live = [(a, r, live[k][2].step(o)) for a, r, k, o in nxt[:width]]
    return [s for _, _, s in live]
