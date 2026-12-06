"""Insertion view of the third level: a string is a short skeleton plus detours.

A detour is one fixed token phrase, (n-2, then n free tokens) said n-2 times and one
more n-2. Inserted after a permutation q that is followed by its rotation, it walks
n-2 fresh 1-cycles and returns to that rotation, adding n(n-2) permutations for n-1
costly tokens. `Grower` holds a permutation sequence and inserts detours anywhere,
in any order, which a left-to-right generator cannot do.
"""
from __future__ import annotations

from functools import lru_cache
from itertools import permutations

from .macrogen import MacroBuilder, parse
from .wordgen import Word

Perm = tuple[int, ...]


def detour(q: Perm) -> list[Perm]:
    """The n(n-2) permutations a detour from q visits, in order."""
    n = len(q)
    out: list[Perm] = []
    cur = q
    for _ in range(n - 2):
        # token n-2 then a free token: a b c .. y z -> c .. y z b a
        cur = cur[2:] + (cur[1], cur[0])
        out.append(cur)
        for _ in range(n - 1):
            cur = cur[1:] + (cur[0],)
            out.append(cur)
    return out


def rot(q: Perm) -> Perm:
    return q[1:] + (q[0],)


def perms_to_string(seq: list[Perm]) -> str:
    n = len(seq[0])
    s = list(seq[0])
    for p in seq[1:]:
        for k in range(1, n + 1):
            if tuple(s[len(s) - (n - k):]) == p[:n - k]:
                s.extend(p[n - k:])
                break
    return "".join(str(v + 1) for v in s)


def string_to_perms(s: str, n: int) -> list[Perm]:
    a = [int(c) - 1 for c in s]
    return [tuple(a[i:i + n]) for i in range(len(a) - n + 1) if len(set(a[i:i + n])) == n]


def split_levels(words: list[Word], n: int, budget: int | None, vocab: list[Word]):
    """Skeleton permutations of a string, and the hosts of its detours.

    Returns (skeleton perm list, list of host permutations in the order the string
    opens their detours) or None if the string cannot be parsed.
    """
    acts = parse(words, n, budget, vocab)
    if acts is None:
        return None
    m = MacroBuilder(n, budget, vocab)
    skeleton: list[Perm] = [tuple(range(n))]
    hosts: list[Perm] = []
    for a in acts:
        before = len(m.b.letters)
        depth = len(m.frames)
        returning = bool(m.frames) and m.frames[-1][0] == 0
        m.push(a)
        level = depth - 1 if returning else depth
        letters = m.b.letters
        for i in range(before, len(letters)):
            w = tuple(letters[i - n + 1:i + 1])
            if len(set(w)) == n and level == 0:
                skeleton.append(w)
        if a[2]:
            hosts.append(tuple(letters[-n:]))
    return skeleton, hosts


class Grower:
    def __init__(self, skeleton: list[Perm]):
        self.n = len(skeleton[0])
        self.seq = list(skeleton)
        self.seen = set(skeleton)
        if len(self.seen) != len(self.seq):
            raise ValueError("skeleton repeats a permutation")
        self.hosts: set[Perm] = set()
        self._refresh_all()

    def _is_host(self, i: int) -> bool:
        return i + 1 < len(self.seq) and self.seq[i + 1] == rot(self.seq[i])

    def _refresh_all(self) -> None:
        self.hosts = {q for i, q in enumerate(self.seq) if self._is_host(i)}

    def free(self, q: Perm) -> bool:
        return q in self.hosts and not any(p in self.seen for p in detour(q))

    def options(self) -> list[Perm]:
        return [q for q in self.hosts if not any(p in self.seen for p in detour(q))]

    def insert(self, q: Perm) -> None:
        d = detour(q)
        i = self.seq.index(q)
        self.seq[i + 1:i + 1] = d
        self.seen.update(d)
        self.hosts.discard(q)
        n = self.n
        for j, p in enumerate(d):
            if j % n != n - 1:              # the last permutation of each new 1-cycle is not followed by its rotation
                self.hosts.add(p)

    def remove(self, q: Perm) -> None:
        """Undo insert(q); only valid if nothing was inserted inside that detour since."""
        d = detour(q)
        i = self.seq.index(q)
        assert self.seq[i + 1:i + 1 + len(d)] == d
        del self.seq[i + 1:i + 1 + len(d)]
        self.seen.difference_update(d)
        self.hosts.difference_update(d)
        self.hosts.add(q)

    @property
    def missing(self) -> int:
        import math
        return math.factorial(self.n) - len(self.seen)

    def string(self) -> str:
        return perms_to_string(self.seq)
