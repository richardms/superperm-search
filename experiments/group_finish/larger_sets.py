"""Is there a larger symmetric set that a main path of whole 3-cycles can visit?  (No.)

The corpus's main path, four whole 3-cycles joined by four-letter joins, visits exactly the 120 1-cycles in
which four symbols keep one cyclic order; that set has 48 symmetries.  The next larger set of the kind is the
360 1-cycles in which three symbols keep one cyclic order (twelve whole 3-cycles; 288 symmetries).  This lists
every walk `66666[....]66666[....]...` from 1234567 that stays inside such a set and counts those that visit
all of it, for every choice of the symbols.

usage: larger_sets.py
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from superperm.kernel import tables  # noqa: E402
from superperm.routes import _perm, lay  # noqa: E402

N = 7
JOINS = ["".join(p) for p in itertools.permutations("1234") if "".join(p) != "1234"]


def walks(size: int, most: int = 200_000) -> list[dict]:
    """For every set of `size` symbols whose cyclic order the first 3-cycle keeps: the walks of whole 3-cycles
    that visit exactly the 1-cycles with that cyclic order."""
    T = tables(N)
    perms, _, _ = _perm(N)
    perms = perms - int(perms.min())
    rep = {}
    for i, c in enumerate(np.asarray(T.cyc)):
        rep.setdefault(int(c), perms[i])

    def order(c, syms):
        p = [int(x) for x in rep[c] if int(x) in syms]
        k = p.index(min(p))
        return tuple(p[k:] + p[:k])

    first = set(lay("66666", N, 0).cycles)
    out = []
    for syms in itertools.combinations(range(N), size):
        orders = {order(c, set(syms)) for c in first}
        if len(orders) != 1:
            continue                                   # the first 3-cycle does not keep these in one order
        want = orders.pop()
        inside = {c for c in rep if order(c, set(syms)) == want}
        need, found, nodes = len(inside) // 30, [], 0
        stack = [("66666", 1)]
        while stack and nodes < most:
            text, k = stack.pop()
            nodes += 1
            if k == need:
                found.append(text)
                continue
            for j in JOINS:
                t2 = f"{text}[{j}]66666"
                L = lay(t2, N, 0)
                if L is not None and set(L.cycles[-30:]) <= inside:
                    stack.append((t2, k + 1))
        out.append(dict(symbols=[s + 1 for s in syms], one_cycles=len(inside), whole_3_cycles=need,
                        walks_tried=nodes, complete=nodes < most, main_paths=sorted(found)))
    return out


if __name__ == "__main__":
    for size in (4, 3):
        for r in walks(size):
            print(r["symbols"], r["one_cycles"], "1-cycles:", len(r["main_paths"]), "main paths,",
                  r["walks_tried"], "walks tried", r["main_paths"][:1])
