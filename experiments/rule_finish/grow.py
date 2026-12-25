"""Carry a finish from one main path to a changed one (needs numba).

A finished string is a main path plus loops.  Change the main path at an end (add, drop or resize a row), keep
every loop that still fits, and let the exact search put back the few that are missing.  If that fails, take
out the loops around the 1-cycles still missing and try again.  "works" comes with loops that build a checked
string; a failure proves nothing about the changed main path.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np

from superperm.kernel import tables
from superperm.routes import build_string, join_table, lay, parse, unparse
from lns import _search_from
from repair import setup


class Problem:
    """The loop choices of one main path, in the arrays the exact search wants."""

    def __init__(self, text: str, n: int = 7, start: int = 0):
        self.text, self.n, self.start = text, n, start
        s = setup(text, n, start)
        self.ok = s is not None
        if not self.ok:
            return
        self.hm, self.use, self.vh, self.vn, self.on, self.B = s
        hm, on = self.hm, self.on
        self.nr, self.S = len(on), hm.shape[1]
        self.ok = self.B == 0 or (len(self.use) > 0 and not (self.vn[~on] == 0).any())
        if not self.ok or self.B == 0:
            return
        self.where = {int(q): i for i, q in enumerate(self.use)}
        oq, oa, orr, index = [], [], [], {}
        for q in range(len(self.use)):
            members = [int(c) for c in hm[q]]
            for a in [c for c in members if on[c]] or members:
                index[(q, a)] = len(oq)
                oq.append(q)
                oa.append(a)
                orr.append([c for c in members if c != a])
        self.index = index
        self.oq, self.oa, self.orr = np.array(oq, np.int32), np.array(oa, np.int32), np.array(orr, np.int32)
        lists = [[] for _ in range(self.nr)]
        for o, row in enumerate(orr):
            for c in row:
                lists[c].append(o)
        self.lists = [np.array(x, np.int32) for x in lists]
        self.rn = np.array([len(x) for x in lists], np.int32)
        self.ro = np.full((self.nr, max(1, self.rn.max())), -1, np.int32)

    def orient(self, loops):
        """Loops (2-cycle numbers) of another finish that still fit here, hung as a forest: -> options."""
        hm, on = self.hm, self.on
        mine = [self.where[q] for q in loops if q in self.where]
        at = [[] for _ in range(self.nr)]
        for b in mine:
            for c in hm[b]:
                at[int(c)].append(b)
        reached = on.copy()
        done, out = set(), []

        def spread(queue):
            while queue:
                v = queue.pop()
                for b in at[v]:
                    if b in done:
                        continue
                    done.add(b)
                    others = [int(c) for c in hm[b] if c != v]
                    if any(reached[c] for c in others):
                        continue  # would close a ring: leave this loop out
                    out.append(self.index[(b, v)])
                    for c in others:
                        reached[c] = True
                        queue.append(c)

        spread([int(v) for v in np.flatnonzero(on)])
        for b in mine:  # what hangs from nothing now: keep it as a floating tree
            if b not in done:
                free = [int(c) for c in hm[b] if not reached[c]]
                if len(free) == self.S:
                    spread([free[0]])
        return np.array(out, np.int32)

    def complete(self, init, rng, cap=20000, reps=4, widest=3):
        """-> (sorted loops of a finish reached from the forest init, how wide the repair was), or None.

        Width w: every loop that brings in a 1-cycle within w loop-steps of a missing 1-cycle is taken out
        before the exact search starts.
        """
        init = np.array(init, np.int32)
        out = np.zeros(self.B + 2, np.int32)
        brought = np.zeros(self.nr, bool)
        if len(init):
            brought[self.orr[init].ravel()] = True
        reg = ~brought & ~self.on
        for wide in range(widest + 1):
            if wide:
                grow = reg.copy()
                for v in np.flatnonzero(reg):
                    grow[self.hm[self.vh[v, :self.vn[v]]].ravel()] = True
                reg = grow & ~self.on
            keep = init[~reg[self.orr[init]].any(axis=1)] if len(init) else init
            for r in range(reps):
                for c in range(self.nr):
                    if self.rn[c]:
                        self.ro[c, :self.rn[c]] = rng.permutation(self.lists[c])
                got, nodes = _search_from(self.oa, self.orr, self.ro, self.rn, self.on,
                                          rng.permutation(self.nr).astype(np.int32), cap, keep, len(keep), out, self.S - 1)
                if got == self.B:
                    loops = sorted(int(self.use[self.oq[o]]) for o in out[:got])
                    assert build_string(self.text, loops, self.n, self.start), self.text
                    return loops, wide
                if nodes <= cap and r == 0 and got < self.B:
                    pass
        return None


def carry(text: str, start: int, loops, rng, n: int = 7, cap: int = 20000, reps: int = 4, widest: int = 3):
    """Finish the main path `text` laid from `start`, starting from the loops of a neighbouring finish."""
    p = Problem(text, n, start)
    if not p.ok:
        return None
    if p.B == 0:
        return ([], 0) if build_string(text, [], n, start) else None
    return p.complete(p.orient(loops), rng, cap, reps, widest)


_inv = {}


def start_before(n: int, start: int, d: int, join: str) -> int:
    """Where a new first row of d 1-cycles followed by `join` must be entered so that it arrives at `start`."""
    t = tables(n)
    if (n, "w2") not in _inv:
        _inv[(n, "w2")] = np.argsort(t.w2)
    if (n, join) not in _inv:
        _inv[(n, join)] = np.argsort(join_table(n, join))
    x = int(_inv[(n, join)][start])
    e = int(t.w1[x])
    for _ in range(d - 1):
        e = int(t.w1[int(_inv[(n, "w2")][e])])
    return e
