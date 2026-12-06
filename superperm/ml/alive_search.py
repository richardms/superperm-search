"""Random depth-first kernel search that keeps kernels "alive".

Adding digits only ever removes usable 2-cycles (new exits forbid theirs, and a
2-cycle with two kernel 1-cycles is lost). So a 1-cycle outside the kernel with
no usable 2-cycle left stays stuck unless a later digit swallows it. We track,
incrementally, how many usable 2-cycles each outside 1-cycle still has, and cut
a branch once more than `slack` outside 1-cycles are stuck. Random long kernels
almost always die this way at n=7, so this is what makes long samples useful.

Optionally a `guide(digits_list) -> scores` callable reorders the children of
each node (higher first), e.g. a trained completion network.
"""
from __future__ import annotations

import random
import time
from functools import lru_cache

import numpy as np

from ..kernel import tables


@lru_cache(maxsize=None)
def _detail(n: int):
    """For each entry perm and digit d: (cycles tuple, exit perms tuple, last exit) or None if it repeats."""
    t = tables(n)
    w1_inv, w2, cyc = t.w1_inv.tolist(), t.w2.tolist(), t.cyc.tolist()
    out = []
    for entry in range(t.n_perms):
        row, cs, exits, e = [None], [], [], entry
        ok = True
        for d in range(1, n):
            c = cyc[e]
            if c in cs:
                ok = False
            cs.append(c)
            x = w1_inv[e]
            row.append((tuple(cs), tuple(exits + [x]), x) if ok else None)
            exits.append(x)
            e = w2[x]
        out.append(row)
    return out


class AliveSearch:
    def __init__(self, n: int = 7, seed: int = 0, guide=None, temperature: float = 0.5):
        """guide: optional callable taking a list of (in_kernel, usable) bool arrays and returning a
        score per kernel (higher = more likely completable). Children are then drawn in order by
        sampling without replacement from softmax(score / temperature)."""
        self.guide, self.temperature = guide, temperature
        t = tables(n)
        self.n, self.t = n, t
        self.detail = _detail(n)
        self.w3 = t.w3.tolist()
        self.tc_of = t.tc.tolist()
        self.tc_cycles = [list(map(int, r)) for r in t.tc_cycles]
        self.cyc_tcs = [[] for _ in range(t.n_cycles)]
        for i, r in enumerate(self.tc_cycles):
            for c in r:
                self.cyc_tcs[c].append(i)
        self.rng = random.Random(seed)

    def reset(self):
        t = self.t
        self.in_k = [False] * t.n_cycles
        self.km = [0] * t.n_two_cycles
        self.usable = [True] * t.n_two_cycles
        self.ucount = [len(x) for x in self.cyc_tcs]
        self.stuck = 0                       # outside 1-cycles with ucount 0

    def _kill(self, tc, log):
        if self.usable[tc]:
            self.usable[tc] = False
            log.append(("u", tc))
            for c in self.tc_cycles[tc]:
                self.ucount[c] -= 1
                if self.ucount[c] == 0 and not self.in_k[c]:
                    self.stuck += 1

    def apply(self, cycles, exits, log):
        for c in cycles:
            self.in_k[c] = True
            log.append(("k", c))
            if self.ucount[c] == 0:
                self.stuck -= 1
            for tc in self.cyc_tcs[c]:
                self.km[tc] += 1
                log.append(("m", tc))
                if self.km[tc] == 2:
                    self._kill(tc, log)
        for x in exits:
            self._kill(self.tc_of[x], log)

    def undo(self, log):
        for kind, v in reversed(log):
            if kind == "u":
                self.usable[v] = True
                for c in self.tc_cycles[v]:
                    if self.ucount[c] == 0 and not self.in_k[c]:
                        self.stuck -= 1
                    self.ucount[c] += 1
            elif kind == "m":
                self.km[v] -= 1
            else:
                self.in_k[v] = False
                if self.ucount[v] == 0:
                    self.stuck += 1

    def _guided_order(self, entry, order):
        live, snaps = [], []
        for d in order:
            det = self.detail[entry][d]
            if det is None or any(self.in_k[c] for c in det[0]):
                continue
            log = []
            self.apply(det[0], det[1], log)
            if self.stuck == 0:
                live.append(d)
                snaps.append((np.array(self.in_k), np.array(self.usable)))
            self.undo(log)
        if len(live) <= 1:
            return live
        z = np.asarray(self.guide(snaps), dtype=np.float64) / self.temperature
        z += np.array([0.5 * (d == self.n - 1) for d in live]) / self.temperature   # mild bias to score
        keys = z + np.array([-np.log(-np.log(self.rng.random() + 1e-12)) for _ in live])   # Gumbel sampling
        return [live[i] for i in np.argsort(-keys)]

    def sample(self, count, min_score, min_digits, max_digits, slack=0, top_first=0.7,
               nodes_per_restart=5000, per_restart=1, max_restarts=10**6, deadline=None):
        """Yield (score, digits) of kernels that pass the stuck test (0 stuck at the end).
        deadline: optional time.time() value after which the search stops (checked per node)."""
        n, seen = self.n, set()
        for _ in range(max_restarts):
            if len(seen) >= count or (deadline is not None and time.time() >= deadline):
                return
            self.reset()
            state = dict(nodes=0, found=0)
            digits = []
            in_mask = [0]

            def rec(entry, score):
                order = list(range(1, n))
                self.rng.shuffle(order)
                if self.guide is not None:
                    order = self._guided_order(entry, order)
                elif self.rng.random() < top_first:
                    order.remove(n - 1)
                    order.insert(0, n - 1)
                for d in order:
                    if state["found"] >= per_restart or state["nodes"] >= nodes_per_restart:
                        return
                    if deadline is not None and time.time() >= deadline:
                        return
                    if score + d - (n - 2) + (max_digits - len(digits) - 1) < min_score:
                        continue
                    det = self.detail[entry][d]
                    if det is None:
                        continue
                    cycles, exits, x = det
                    if any(self.in_k[c] for c in cycles):
                        continue
                    state["nodes"] += 1
                    log = []
                    self.apply(cycles, exits, log)
                    if self.stuck <= slack:
                        digits.append(d)
                        s = score + d - (n - 2)
                        if (len(digits) >= min_digits and s >= min_score and s % (n - 2) == 0
                                and self.stuck == 0):
                            k = "".join(map(str, digits))
                            if k not in seen:
                                seen.add(k)
                                state["found"] += 1
                                yield s, k
                        if len(digits) < max_digits:
                            # the last exit x leaves by weight 3 if we continue: already forbidden above
                            yield from rec(self.w3[x], s)
                        digits.pop()
                    self.undo(log)

            yield from rec(0, 0)
