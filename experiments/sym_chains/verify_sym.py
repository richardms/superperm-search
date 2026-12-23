"""Check symmetric strings without any of the repository's code.

For each line of a .jsonl file with "string", "length" and "k": the string holds every permutation of its
symbols exactly once, has the stated length, and one relabelling of order k maps the closed sequence of its
permutations and the cyclic letters to themselves, moved on by the same fraction.

usage: verify_sym.py FILE.jsonl [FILE.jsonl ...]
"""
from __future__ import annotations

import collections
import json
import math
import sys


def permutations_of(w: str, n: int) -> list[str]:
    return [w[i:i + n] for i in range(len(w) - n + 1) if len(set(w[i:i + n])) == n]


def symmetry(w: str, k: int, n: int):
    """-> (places moved, relabelling as the images of 1..n) or None."""
    P = permutations_of(w, n)
    N = len(P)
    if k < 2 or N != math.factorial(n) or len(set(P)) != N or N % k:
        return None
    if w[:n] != P[0] or w[-n:] != P[-1]:
        return None
    # Close the tour with the shortest step from the last permutation to the first.
    overlap = max(i for i in range(n) if w.endswith(w[:i]))
    cycle = w[:len(w) - overlap]
    if len(cycle) % k:
        return None
    for mult in range(1, k):                          # any generator of the group may be the one that fits
        if math.gcd(mult, k) != 1:
            continue
        t = N // k * mult
        m = dict(zip(P[0], P[t]))
        if all("".join(m[c] for c in P[i]) == P[(i + t) % N] for i in range(N)):
            shift = len(cycle) // k * mult
            if cycle.translate(str.maketrans(m)) == cycle[shift:] + cycle[:shift]:
                return t, "".join(m[c] for c in sorted(m))
    return None


def check(rec: dict):
    w, k = rec["string"], rec["k"]
    n = len(set(w))
    P = permutations_of(w, n)
    assert len(w) == rec["length"], "length"
    assert len(P) == math.factorial(n) == len(set(P)), "not every permutation exactly once"
    sym = symmetry(w, k, n)
    assert sym is not None, "no symmetry of this order"
    places = [i for i in range(len(w) - n + 1) if len(set(w[i:i + n])) == n]
    steps = collections.Counter(b - a for a, b in zip(places, places[1:]))
    return len(w), sym, dict(sorted(steps.items()))


if __name__ == "__main__":
    for fn in sys.argv[1:]:
        for line in open(fn):
            r = json.loads(line)
            if "string" not in r:
                continue
            length, sym, steps = check(r)
            print(r["unit"], "x", r["k"], "length", length, "moved by", sym[0], "relabelling", sym[1], "steps", steps)
