"""What a word of digits 1 to 7 shows, read from left to right, quickly: its different permutations, its pure loops and
the gaps between its permutations.  Each window of seven letters is looked up by number (`region_novel.window_numbers`).
"""
from __future__ import annotations

import functools
import itertools
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import region_novel as N  # noqa: E402

ALL = 5040


@functools.lru_cache(maxsize=None)
def jumps() -> tuple:
    """For each permutation by number: the one that its two-letter step leads to, and the number of the 2-cycle
    (the symbol that hops and the cyclic order of the other six) the step belongs to."""
    perms = list(itertools.permutations(range(1, 8)))
    at = {p: i for i, p in enumerate(perms)}
    cycles, to, cycle = {}, np.empty(ALL, dtype=np.int16), np.empty(ALL, dtype=np.int16)
    for i, p in enumerate(perms):
        to[i] = at[p[2:] + (p[1], p[0])]
        rest = p[1:]
        k = rest.index(min(rest))
        cycle[i] = cycles.setdefault((p[0], rest[k:] + rest[:k]), len(cycles))
    return to, cycle


def numbers(w: str) -> np.ndarray:
    """The number of each window of seven letters, 5,040 where it is no permutation."""
    a = np.frombuffer(w.encode(), dtype=np.uint8).astype(np.int32) - 48
    assert len(a) >= 7 and a.min() >= 1 and a.max() <= 7
    m = len(a) - 6
    code = a[:m].copy()
    for i in range(1, 7):
        code <<= 3
        code |= a[i:i + m]
    return N.window_numbers(7)[code]


def reading(w: str) -> tuple:
    """(number of different permutations, pure loops): the permutations in order of first visits, and the 2-cycles all
    six of whose two-letter steps are taken."""
    num = numbers(w)
    first = np.full(ALL + 1, -1, dtype=np.int32)
    first[num[::-1]] = np.arange(len(num) - 1, -1, -1, dtype=np.int32)  # the earliest place is written last
    place = first[:ALL]
    place = np.sort(place[place >= 0])
    seq = num[place]
    to, cycle = jumps()
    step = (place[1:] - place[:-1] == 2) & (to[seq[:-1]] == seq[1:])
    return len(seq), int((np.bincount(cycle[seq[:-1][step]], minlength=1) == 6).sum())


def invariant(w: str) -> bytes:
    """A fingerprint that renaming and reversal keep: the gaps between the windows of seven different letters, in
    order (the smaller of the two readings)."""
    g = np.diff(np.nonzero(numbers(w) < ALL)[0]).astype(np.uint8).tobytes()
    return min(g, g[::-1])
