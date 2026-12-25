"""The seven-symbol structure seen from a symbol z that never hops: six sheets over the six-symbol structure.

Delete z from a 1-cycle (a cyclic order of the n symbols) and a cyclic order of the other n-1 is left: a
1-cycle of the smaller problem.  It has n-1 gaps where z can stand, so each smaller 1-cycle C has n-1 1-cycles
above it.  Going round those gaps is exactly the 2-cycle in which z hops through C: call it the RING of C.

Facts checked by check():
  * a 2-cycle of another symbol x holds exactly one pair of 1-cycles from the same ring, and they are
    neighbours on it (x stands just before z in one and just behind z in the other);
  * its other n-3 1-cycles lie on n-3 other rings, and the n-2 rings it touches are the smaller 2-cycle
    "x hops through the order of the other n-2";
  * every neighbouring pair on every ring belongs to exactly one such 2-cycle.
So when z never hops, the loops are in one-to-one correspondence with the edges of the rings.

usage: cover.py [N default 7]      runs the check for every z
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.kernel import tables  # noqa: E402
from superperm.perms import all_perms  # noqa: E402


def sheets(z: int, n: int = 7):
    """For every 1-cycle: (number of the smaller 1-cycle below it, gap of z counted 0..n-2).  z counted from 0."""
    t, P = tables(n), all_perms(n)
    first = {}
    for p in range(len(P)):
        first.setdefault(int(t.cyc[p]), p)
    names, below, gap = {}, np.zeros(t.n_cycles, np.int64), np.zeros(t.n_cycles, np.int64)
    for c, p in first.items():
        order = [int(x) for x in P[p]]
        i = order.index(z)
        rest = order[i + 1:] + order[:i]              # the other symbols, read on from z
        k = rest.index(min(rest))
        canon = tuple(rest[k:] + rest[:k])            # the smaller 1-cycle, written from its smallest symbol
        below[c] = names.setdefault(canon, len(names))
        gap[c] = (len(rest) - k) % len(rest)          # z stands in the gap before canon[gap]
    return below, gap


def check(n: int = 7) -> dict:
    t = tables(n)
    hop = np.array([int(x[0]) for x in t.tc_names])
    hop -= hop.min()
    out = {}
    for z in range(n):
        below, gap = sheets(z, n)
        edges = {}
        for q in range(t.n_two_cycles):
            cyc = [int(c) for c in t.tc_cycles[q]]
            rings = [int(below[c]) for c in cyc]
            if hop[q] == z:
                assert len(set(rings)) == 1 and sorted(int(gap[c]) for c in cyc) == list(range(n - 1))
                continue
            twice = [r for r in set(rings) if rings.count(r) == 2]
            assert len(set(rings)) == n - 2 and len(twice) == 1
            a, b = [int(gap[c]) for c in cyc if below[c] == twice[0]]
            assert (a - b) % (n - 1) in (1, n - 2)
            key = (twice[0], frozenset((a, b)))
            assert key not in edges
            edges[key] = q
        assert len(edges) == (n - 1) * len(set(below.tolist()))
        out[z] = len(edges)
    return out


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    print("loops of the other symbols = ring edges, for each z:", check(n))
