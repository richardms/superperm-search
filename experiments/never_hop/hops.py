"""Which symbols hop in a superpermutation, read off the string alone (no main path, no loops).

A symbol HOPS at a 2-letter step: the string leaves a permutation that starts with that symbol and the next
permutation starts two letters on (abcdefg -> cdefgba: a has moved one place on in the cyclic order of the
other six).  A symbol that hops nowhere in the string NEVER HOPS.

usage: hops.py N FILE [FILE...]     one line per file: how many strings have 0, 1, 2, ... never-hopping symbols
       hops.py N --less FILE        what is left of each string when a never-hopping symbol is deleted

Files hold one string per line (first word), plain or .xz/.gz, or JSON lines with a "string" field.
"""
from __future__ import annotations

import collections
import gzip
import json
import lzma
import sys

SYMBOLS = "123456789"


def windows(s: str, n: int) -> list[int]:
    """Start positions of the windows of s that are permutations of its n symbols."""
    full = frozenset(SYMBOLS[:n])
    out, last = [], {}
    start = 0  # the longest stretch of different symbols of the n that ends at place i begins here
    for i, c in enumerate(s):
        start = max(start, last.get(c, -1) + 1) if c in full else i + 1
        last[c] = i
        if i - start >= n - 1:
            out.append(i - n + 1)
    return out


def steps(s: str, n: int) -> collections.Counter:
    """How many steps of 1, 2, 3, ... letters lie between neighbouring permutations."""
    pos = windows(s, n)
    return collections.Counter(b - a for a, b in zip(pos, pos[1:]))


def hop_counts(s: str, n: int) -> list[int]:
    """For each symbol, the number of 2-letter steps at which it hops."""
    pos = windows(s, n)
    c = collections.Counter(s[a] for a, b in zip(pos, pos[1:]) if b - a == 2)
    return [c.get(ch, 0) for ch in SYMBOLS[:n]]


def never_hopping(s: str, n: int) -> list[str]:
    return [ch for ch, k in zip(SYMBOLS[:n], hop_counts(s, n)) if k == 0]


def less(s: str, z: str, n: int) -> dict:
    """The string with symbol z deleted: its length, its steps, and how often each permutation of the other
    n-1 symbols occurs in it."""
    t = s.replace(z, "")
    occ = collections.Counter(t[i:i + n - 1] for i in range(len(t) - n + 2) if len(set(t[i:i + n - 1])) == n - 1)
    pos = sorted(i for i in range(len(t) - n + 2) if len(set(t[i:i + n - 1])) == n - 1)
    return dict(symbol=z, count=s.count(z), length=len(t), windows=len(pos),
                steps=dict(sorted(collections.Counter(b - a for a, b in zip(pos, pos[1:])).items())),
                times=dict(sorted(collections.Counter(occ.values()).items())), different=len(occ))


def read(path: str, n: int) -> list[str]:
    op = lzma.open if path.endswith(".xz") else gzip.open if path.endswith(".gz") else open
    out = []
    for line in op(path, "rt"):
        line = line.strip()
        if not line:
            continue
        s = json.loads(line).get("string", "") if line.startswith("{") else line.split()[0]
        if s and set(s) == set(SYMBOLS[:n]):
            out.append(s)
    return out


def census(strings: list[str], n: int) -> dict:
    never, lengths = collections.Counter(), collections.Counter()
    for s in strings:
        never[len(never_hopping(s, n))] += 1
        lengths[len(s)] += 1
    return dict(strings=len(strings), lengths=dict(sorted(lengths.items())), never_hopping=dict(sorted(never.items())))


if __name__ == "__main__":
    n = int(sys.argv[1])
    if sys.argv[2] == "--less":
        seen = collections.Counter()
        for s in read(sys.argv[3], n):
            for z in never_hopping(s, n):
                d = less(s, z, n)
                seen[json.dumps({k: d[k] for k in ("count", "length", "windows", "steps", "times")})] += 1
        for k, v in seen.most_common():
            print(v, k)
    else:
        for path in sys.argv[2:]:
            print(path.split("/")[-1], json.dumps(census(read(path, n), n)))
