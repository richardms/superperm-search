"""Check symmetric strings without any of the repository's code.

For each line of a .jsonl file with "string", "length" and "k": the string holds every permutation of its
symbols and has the stated length; read as a closed string (after its last permutation back to the first)
one relabelling of order k maps it to itself, moved on by a k-th of its length.  A string without a
repeated permutation is also checked on its sequence of permutations.  A join written 132 or 213 passes
through a permutation that is visited elsewhere, so such strings repeat permutations, k at a time.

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
    if N != math.factorial(n) or len(set(P)) != N or N % k:
        return None
    for mult in range(1, k):                          # any generator of the group may be the one that fits
        if math.gcd(mult, k) != 1:
            continue
        t = N // k * mult
        m = dict(zip(P[0], P[t]))
        if all("".join(m[c] for c in P[i]) == P[(i + t) % N] for i in range(N)):
            return t, "".join(m[c] for c in sorted(m))
    return None


def closed_symmetry(w: str, k: int, n: int):
    """Letters only: -> (letters of the closed string, letters of the cut step, relabelling) or None."""
    if k < 2:
        return None
    for cut in range(1, n):
        C = len(w) - n + cut                          # the closed string, if the cut step has `cut` letters
        if C % k or w[C:] != w[:len(w) - C]:
            continue
        for mult in range(1, k):
            if math.gcd(mult, k) != 1:
                continue
            t = C // k * mult
            m = {}
            if all(m.setdefault(w[i], w[(i + t) % C]) == w[(i + t) % C] for i in range(C)) and len(set(m.values())) == n:
                # A periodic word can rotate by C/k with a relabelling of smaller order.
                alphabet = "".join(sorted(m))
                table = str.maketrans(m)
                image = alphabet
                for order in range(1, k + 1):
                    image = image.translate(table)
                    if image == alphabet:
                        break
                if image == alphabet and order == k:
                    return C, cut, alphabet.translate(table)
    return None


def check(rec: dict):
    w, k = rec["string"], rec["k"]
    n = len(set(w))
    P = permutations_of(w, n)
    assert len(w) == rec["length"], "length"
    assert len(set(P)) == math.factorial(n), "a permutation is missing"
    repeats = len(P) - len(set(P))
    closed = closed_symmetry(w, k, n)
    assert closed is not None, "no symmetry of this order"
    if repeats == 0:
        assert symmetry(w, k, n) is not None, "no symmetry of this order on the permutations"
    places = [i for i in range(len(w) - n + 1) if len(set(w[i:i + n])) == n]
    steps = collections.Counter(b - a for a, b in zip(places, places[1:]))
    return len(w), closed, dict(sorted(steps.items())), repeats


if __name__ == "__main__":
    for fn in sys.argv[1:]:
        for line in open(fn):
            r = json.loads(line)
            if "string" not in r:
                continue
            length, (C, cut, relabel), steps, repeats = check(r)
            print(r["unit"], "x", r["k"], "length", length, "closed", C, "cut step", cut, "relabelling", relabel,
                  "steps", steps, "repeats", repeats)
