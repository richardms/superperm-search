"""The evaluator: does a string contain every permutation, and how long is it?"""
from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass, field

import numpy as np

from .perms import parse, perm_index_table, perm_to_str, window_codes


@dataclass(frozen=True)
class Evaluation:
    n: int
    length: int                 # characters in the string
    total: int                  # n!
    found: int                  # distinct permutations present
    repeats: int                # windows that are a permutation already seen earlier
    wasted: int                 # windows that are not a permutation at all
    missing: tuple[int, ...] = field(repr=False, default=())  # indices of absent permutations

    @property
    def valid(self) -> bool:
        return self.found == self.total

    def summary(self) -> str:
        verdict = "VALID" if self.valid else f"INVALID ({self.total - self.found} missing)"
        text = (f"n={self.n}  length={self.length}  permutations={self.found}/{self.total}  "
                f"repeat windows={self.repeats}  non-permutation windows={self.wasted}  {verdict}")
        if self.missing:
            shown = ", ".join(perm_to_str(i, self.n) for i in self.missing[:5])
            text += f"\nfirst missing: {shown}"
        return text


def evaluate(string: str, n: int = 7) -> Evaluation:
    """Check a candidate string and report its length and coverage.

    Raises ValueError if the string holds characters outside "1".."n" (whitespace is ignored).
    """
    symbols = parse(string, n)
    idx = perm_index_table(n)[window_codes(symbols, n)]
    hits = idx[idx >= 0]
    seen = np.zeros(math.factorial(n), dtype=bool)
    seen[hits] = True
    found = int(seen.sum())
    return Evaluation(
        n=n,
        length=len(symbols),
        total=len(seen),
        found=found,
        repeats=len(hits) - found,
        wasted=len(idx) - len(hits),
        missing=tuple(int(i) for i in np.flatnonzero(~seen)),
    )


def is_superpermutation(string: str, n: int = 7) -> bool:
    return evaluate(string, n).valid


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Verify a candidate superpermutation.")
    ap.add_argument("file", help="text file; each non-empty line is one candidate ('-' for stdin)")
    ap.add_argument("-n", type=int, default=7)
    args = ap.parse_args(argv)
    text = sys.stdin.read() if args.file == "-" else open(args.file).read()
    ok = True
    for line in filter(None, (l.strip() for l in text.splitlines())):
        ev = evaluate(line, args.n)
        print(ev.summary())
        ok &= ev.valid
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
