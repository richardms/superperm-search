"""Step profile of every shortest six-symbol string (issue 50).

For each string: the permutations it visits in order, the steps between consecutive visits (a step of w
letters is a "shift of w"), and the permutations visited more than once.  Each profile is then read as a
main path with whole 2-cycles: with R rows, X join letters beyond three, M 1-cycles on the main path and
B = (120 - M) / 4 whole 2-cycles, such a string has

    shifts of one = 600 - B,   shifts of two = M - R + 5 B,   heavier shifts = R - 1,   M = 4 + 4 (R + X).

A repeated permutation is read as a three-letter join written as a 1-step and a 2-step (joins 132, 213).

usage: census6.py STRINGS.txt[.xz] [OUT.csv]
       the complete list is data/known/n6_minimal_872_all45116.txt.xz in the project files
"""
from __future__ import annotations

import collections
import lzma
import sys

N = 6


def profile(s: str, n: int = N):
    """-> ([shifts of 1, 2, 3, 4, 5], repeats)."""
    full = (1 << n) - 1
    pos = []
    for i in range(len(s) - n + 1):
        m = 0
        for c in s[i:i + n]:
            m |= 1 << (ord(c) - 49)
        if m == full:
            pos.append(i)
    perms = {s[i:i + n] for i in pos}
    steps = collections.Counter(b - a for a, b in zip(pos, pos[1:]))
    assert max(steps) <= 5
    return [steps.get(w, 0) for w in range(1, 6)], len(pos) - len(perms), len(perms)


def as_main_path(w1, w2, w3, w4, w5, rep):
    """-> (rows, extra join letters, 1-cycles on the main path, whole 2-cycles, do the counts fit)."""
    e1, e2, e3 = w1 - rep, w2 - rep, w3 + rep
    R, X = e3 + w4 + w5 + 1, w4 + 2 * w5
    M = 4 + 4 * (R + X)
    B = (120 - M) // 4
    return R, X, M, B, e1 == 600 - B and e2 == M - R + 5 * B


if __name__ == "__main__":
    fn = sys.argv[1]
    lines = lzma.open(fn, "rt") if fn.endswith(".xz") else open(fn)
    count = collections.Counter()
    for line in lines:
        s = line.strip()
        if not s:
            continue
        shifts, rep, distinct = profile(s)
        assert distinct == 720 and len(s) == 872
        count[(*shifts, rep)] += 1
    rows = []
    for (w1, w2, w3, w4, w5, rep), c in count.items():
        R, X, M, B, fits = as_main_path(w1, w2, w3, w4, w5, rep)
        rows.append((R, M, w3, w4, rep, w2, w1, c, B, fits))
    rows.sort()
    head = "rows,cycles_on_main_path,shifts_of_three,shifts_of_four,repeats,shifts_of_two,shifts_of_one,strings,whole_2_cycles,counts_fit"
    text = "\n".join([head] + [",".join(str(int(x)) if not isinstance(x, bool) else str(x) for x in r) for r in rows])
    print(text)
    print(sum(count.values()), "strings,", len(count), "profiles; all fit the counts of a main path with whole 2-cycles:",
          all(r[-1] for r in rows))
    if len(sys.argv) > 2:
        open(sys.argv[2], "w").write(text + "\n")
