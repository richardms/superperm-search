"""Does any string in a list have a rotational symmetry?  Read as closed tours; strings that repeat a
permutation are tested on the closed sequence of all their permutation windows.

usage: optima_symmetry.py FILE [N]      one string per line (the last word of the line), N symbols (default 6)
On the 45,116 shortest strings of six symbols (length 872) the answer is no for every one.
"""
from __future__ import annotations

import collections
import lzma
import sys


def orders(w: str, n: int) -> list[int]:
    """Orders k for which one relabelling maps the closed sequence of permutations to itself, moved on by a k-th."""
    P = [w[i:i + n] for i in range(len(w) - n + 1) if len(set(w[i:i + n])) == n]
    N, out = len(P), []
    if not N:
        return out
    for k in range(2, 13):
        if N % k:
            continue
        t = N // k
        m = dict(zip(P[0], P[t]))
        # A shift can have greater order than its relabelling when windows repeat.
        image = P[0]
        for order in range(1, k + 1):
            image = "".join(m[c] for c in image)
            if image == P[0]:
                break
        if image == P[0] and order == k and all("".join(m[c] for c in P[i]) == P[(i + t) % N] for i in range(N)):
            out.append(k)
    return out


if __name__ == "__main__":
    fn = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    tally = collections.Counter()
    with (lzma.open(fn, "rt") if fn.endswith(".xz") else open(fn)) as f:
        for line in f:
            if line.split():
                w = line.split()[-1]
                tally[(len(w), tuple(orders(w, n)))] += 1
    for (length, ks), count in sorted(tally.items()):
        print(count, "strings of", length, "letters:", "no symmetry" if not ks else f"symmetry of order {ks}")
