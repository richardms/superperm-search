"""Kernels, 2-cycle sets, and the strings they build.

Everything is driven by one successor map on permutations. By default a
permutation is followed by its rotation (weight 1). Choosing a whole 2-cycle
switches the n-1 permutations its edges leave from over to their weight-2
successor; this keeps the map a bijection, and merges or splits its cycles. A
kernel adds a chain of weight-2 and weight-3 exits and fixes where the route
starts and ends. The result is a superpermutation exactly when following the
map from the start visits every permutation once.

A kernel is written as digits: digit d means d complete 1-cycles of one 2-cycle
in a row; consecutive digits are joined by a weight-3 edge ("-" marks a weight-4
edge). Given the start permutation the digits determine the kernel completely.
Score = (1-cycles covered) - (n-2) * (digits + weight-4 edges); for n = 7 a
completed kernel gives a string of excess 143 - score/5 (score 10 = 5,906,
score 15 = 5,905).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from .analysis import one_cycle_ids, two_cycle_of_jump
from .perms import all_perms, perm_index_table


@dataclass(frozen=True)
class Tables:
    n: int
    w1: np.ndarray            # weight-1 successor of each permutation (rotation)
    w2: np.ndarray            # weight-2 successor: a2..a(n-1) a1 a0
    w3: np.ndarray            # weight-3 successor: a3..a(n-1) a2 a1 a0
    w4: np.ndarray            # weight-4 successor: a4..a(n-1) a3 a2 a1 a0
    w1_inv: np.ndarray
    cyc: np.ndarray           # 1-cycle number 0..(n-1)!-1 of each permutation
    tc: np.ndarray            # 2-cycle number 0..n(n-2)!-1 of the weight-2 edge leaving each permutation
    tc_exits: np.ndarray      # (2-cycles, n-1): the permutations each 2-cycle's edges leave from
    tc_cycles: np.ndarray     # (2-cycles, n-1): the 1-cycles of each 2-cycle
    tc_names: tuple           # (hop symbol, cyclic order of the rest) for each 2-cycle

    @property
    def n_perms(self) -> int:
        return len(self.w1)

    @property
    def n_cycles(self) -> int:
        return math.factorial(self.n - 1)

    @property
    def n_two_cycles(self) -> int:
        return len(self.tc_exits)


@lru_cache(maxsize=None)
def tables(n: int = 7) -> Tables:
    perms = all_perms(n).astype(np.int64)
    place = n ** np.arange(n - 1, -1, -1, dtype=np.int64)
    index = perm_index_table(n)

    def successor(k: int) -> np.ndarray:
        moved = np.concatenate([perms[:, k:], perms[:, :k][:, ::-1]], axis=1)
        return index[moved @ place].astype(np.int64)

    w1, w2, w3, w4 = successor(1), successor(2), successor(3), successor(min(4, n))
    w1_inv = np.empty_like(w1)
    w1_inv[w1] = np.arange(len(w1))
    raw = one_cycle_ids(n)
    _, cyc = np.unique(raw, return_inverse=True)
    names: dict[tuple, int] = {}
    tc = np.empty(len(perms), dtype=np.int64)
    for p in range(len(perms)):
        tc[p] = names.setdefault(two_cycle_of_jump(perms[p]), len(names))
    order = np.argsort(tc, kind="stable")
    tc_exits = order.reshape(len(names), n - 1)
    for arr in (w1, w2, w3, w4, w1_inv, cyc, tc, tc_exits):
        arr.setflags(write=False)
    return Tables(n, w1, w2, w3, w4, w1_inv, cyc.astype(np.int64), tc, tc_exits, cyc[tc_exits].astype(np.int64),
                  tuple(names))


@dataclass(frozen=True)
class Kernel:
    n: int
    start: int                 # first permutation of the route
    digits: tuple[int, ...]
    end: int                   # last permutation of the route
    w2_exits: np.ndarray       # permutations that leave by a weight-2 edge inside a kernel piece
    w3_exits: np.ndarray       # permutations that leave by a weight-3 edge between pieces
    w4_exits: np.ndarray       # permutations that leave by a weight-4 edge (written "-" in the kernel)
    cycles: np.ndarray         # the 1-cycles the kernel covers, in order
    forbidden: np.ndarray      # 2-cycles that cannot be added whole: they would clash with a kernel exit

    @property
    def score(self) -> int:
        return len(self.cycles) - (self.n - 2) * (len(self.digits) + len(self.w4_exits))


def make_kernel(digits, start: int = 0, n: int = 7) -> Kernel | None:
    """Lay a kernel out from a start permutation. Returns None if it revisits a 1-cycle.

    digits: a string such as "666646664466646666", where "-" (or a space) between two digits means
    they are joined by a weight-4 edge, not the usual weight-3 edge; or a sequence of ints.
    """
    t = tables(n)
    if isinstance(digits, str):
        parsed, heavy = [], set()
        for ch in digits:
            if ch in "- ":
                heavy.add(len(parsed) - 1)             # the join after the previous digit is weight 4
            else:
                parsed.append(int(ch))
        digits = tuple(parsed)
    else:
        digits, heavy = tuple(int(d) for d in digits), set()
    seen: set[int] = set()
    cycles, w2_exits, w3_exits, w4_exits = [], [], [], []
    entry = start
    exit_ = start
    for i, d in enumerate(digits):
        if not 1 <= d <= n - 1:
            raise ValueError("digits must be 1..n-1")
        for k in range(d):
            c = int(t.cyc[entry])
            if c in seen:
                return None
            seen.add(c)
            cycles.append(c)
            exit_ = int(t.w1_inv[entry])            # the rotation just before the entry is visited last
            if k < d - 1:
                w2_exits.append(exit_)
                entry = int(t.w2[exit_])
        if i < len(digits) - 1:
            if i in heavy:
                w4_exits.append(exit_)
                entry = int(t.w4[exit_])
            else:
                w3_exits.append(exit_)
                entry = int(t.w3[exit_])
    forbidden = np.unique(t.tc[np.array(w2_exits + w3_exits + w4_exits + [exit_], dtype=np.int64)])
    as_int = lambda xs: np.array(xs, dtype=np.int64)  # noqa: E731
    return Kernel(n, start, digits, exit_, as_int(w2_exits), as_int(w3_exits), as_int(w4_exits),
                  as_int(cycles), forbidden)


def successor_map(kernel: Kernel, two_cycles) -> np.ndarray:
    """The successor of every permutation, given a kernel and a set of whole 2-cycles (by number)."""
    t = tables(kernel.n)
    two_cycles = np.asarray(sorted(set(int(x) for x in two_cycles)), dtype=np.int64)
    if np.isin(two_cycles, kernel.forbidden).any():
        raise ValueError("a chosen 2-cycle clashes with a kernel exit")
    nxt = t.w1.copy()
    if len(two_cycles):
        exits = t.tc_exits[two_cycles].ravel()
        nxt[exits] = t.w2[exits]
    nxt[kernel.w2_exits] = t.w2[kernel.w2_exits]
    nxt[kernel.w3_exits] = t.w3[kernel.w3_exits]
    nxt[kernel.w4_exits] = t.w4[kernel.w4_exits]
    return nxt


def build_route(kernel: Kernel, two_cycles) -> np.ndarray | None:
    """The route a kernel and a set of 2-cycles produce, or None if it does not visit everything once."""
    t = tables(kernel.n)
    nxt = successor_map(kernel, two_cycles)
    route = np.empty(t.n_perms, dtype=np.int64)
    seen = np.zeros(t.n_perms, dtype=bool)
    cur = kernel.start
    for i in range(t.n_perms):
        if seen[cur]:
            return None
        seen[cur] = True
        route[i] = cur
        if cur == kernel.end:
            return route if i == t.n_perms - 1 else None
        cur = int(nxt[cur])
    return None

def components(kernel: Kernel, two_cycles) -> int:
    """How many separate pieces the 1-cycles fall into: 1 means the kernel and 2-cycles hang together.

    The kernel counts as one piece; each chosen 2-cycle joins the 1-cycles it contains.
    """
    t = tables(kernel.n)
    parent = np.arange(t.n_cycles)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    groups = [kernel.cycles] + [t.tc_cycles[int(x)] for x in two_cycles]
    for g in groups:
        root = find(int(g[0]))
        for c in g[1:]:
            parent[find(int(c))] = root
    return len({find(c) for c in range(t.n_cycles)})

