"""Simple known constructions, used as unaided starting points and in tests."""
from __future__ import annotations


def recursive_superperm(n: int) -> str:
    """The classic recursive construction, length 1! + 2! + ... + n! (5,913 for n = 7)."""
    if n == 1:
        return "1"
    prev, out, seen = recursive_superperm(n - 1), "", set()
    for i in range(len(prev) - n + 2):
        w = prev[i:i + n - 1]
        if len(set(w)) == n - 1 and w not in seen:
            seen.add(w)
            piece = w + str(n) + w
            k = next(k for k in range(min(len(out), len(piece)), -1, -1) if out.endswith(piece[:k]))
            out += piece[k:]
    return out
