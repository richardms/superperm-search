"""Enumerate kernels by score, with no symmetry required.

A kernel is a digit string laid out from a fixed start permutation (all starts
are equivalent under relabelling). Depth-first over digits, pruning when a
1-cycle would repeat or when the remaining length cannot reach the target
score (each further digit adds at most +1, a digit n-1).
"""
from __future__ import annotations

from functools import lru_cache

from .kernel import tables


@lru_cache(maxsize=None)
def _pieces(n: int):
    """For every entry permutation and digit d: (bitmask of 1-cycles covered, last exit permutation)."""
    t = tables(n)
    w1_inv, w2, cyc = t.w1_inv.tolist(), t.w2.tolist(), t.cyc.tolist()
    out = []
    for entry in range(t.n_perms):
        row, mask, e, ok = [None], 0, entry, True
        for d in range(1, n):
            bit = 1 << cyc[e]
            if mask & bit:
                ok = False
            mask |= bit
            x = w1_inv[e]
            row.append((mask, x) if ok else None)
            e = w2[x]
        out.append(row)
    return out, t.w3.tolist()


def search(n: int = 7, min_score: int = 15, max_digits: int = 20, node_limit: int | None = None,
           min_digit: int = 1):
    """Yield (score, digit string) for every kernel with score >= min_score and score divisible by n-2.

    Kernels are listed once per digit string; a kernel and its reverse both appear.
    """
    pieces, w3 = _pieces(n)
    top = n - 1
    nodes = 0
    digits: list[int] = []

    def rec(entry: int, visited: int, score: int):
        nonlocal nodes
        depth = len(digits)
        for d in range(top, min_digit - 1, -1):
            gain = d - (n - 2)
            # after this digit at most max_digits - depth - 1 more, each worth at most +1
            if score + gain + (max_digits - depth - 1) < min_score:
                break
            piece = pieces[entry][d]
            if piece is None:
                break                      # a shorter piece already repeats inside itself
            mask, x = piece
            if mask & visited:
                continue
            nodes += 1
            if node_limit is not None and nodes > node_limit:
                return
            digits.append(d)
            s = score + gain
            if s >= min_score and s % (n - 2) == 0:
                yield s, "".join(map(str, digits))
            if depth + 1 < max_digits:
                yield from rec(w3[x], visited | mask, s)
            digits.pop()

    yield from rec(0, 0, 0)
    search.nodes = nodes
