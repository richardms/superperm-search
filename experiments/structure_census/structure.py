"""The structure of a string, and how much of it two strings share.

The structure of a string is read off the string alone: for every 2-cycle, how many of its six two-letter steps
the string takes.  A loop takes 6, a row of 6 of the main path 5, a row of 5 takes 4.  The 2-cycles with at
least 4 are the ones the string walks whole or nearly whole: `walked`.  This set does not change when a loop is
read as a last row of 5 or back (issue 75), and it does not depend on where the main path is said to end.

Two strings are compared under the 5,040 renamings of the symbols and both directions of reading:
`shared[i, j]` is the largest number of walked 2-cycles the two can be made to have in common.

usage: structure.py STRING_FILE [STRING_FILE]     prints the walked 2-cycles of each string and what they share
       each file: strings of seven symbols, one per line (other words on a line are ignored)
"""
from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "mirror_finish"))
from relatives import loop_maps  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.perms import parse, perm_index_table, window_codes  # noqa: E402

N = 7


def steps2(w: str, n: int = N) -> np.ndarray:
    """For every 2-cycle, the number of its two-letter steps that the string takes (0 to n-1)."""
    t = tables(n)
    idx = perm_index_table(n)[window_codes(parse(w, n), n)]
    pos = np.flatnonzero(idx >= 0)
    two = idx[pos][:-1][np.diff(pos) == 2]
    return np.bincount(np.asarray(t.tc)[two], minlength=t.n_two_cycles)


def walked(w: str, least: int = 4, n: int = N) -> np.ndarray:
    """The 2-cycles the string walks whole or nearly whole, as a boolean vector."""
    return steps2(w, n) >= least


@lru_cache(maxsize=1)
def maps() -> np.ndarray:
    """(10,080 x 840): the map on 2-cycles of every renaming, read forwards and backwards."""
    return loop_maps()


def shared(X: np.ndarray, Y: np.ndarray | None = None, show: bool = False) -> np.ndarray:
    """X: (a x 840) boolean, Y: (b x 840) boolean (default X).  -> (a x b) integers: the most 2-cycles that
    row i of X and row j of Y have in common under any renaming and direction."""
    M = maps()
    Y = X if Y is None else Y
    B = np.ascontiguousarray(Y.T.astype(np.float32))
    out = np.zeros((len(X), len(Y)), np.int32)
    A = np.zeros(M.shape, np.float32)
    for i, x in enumerate(X):
        A[:] = 0
        np.put_along_axis(A, M, np.broadcast_to(x.astype(np.float32), M.shape), axis=1)
        out[i] = np.rint((A @ B).max(axis=0)).astype(np.int32)
        if show and i % 50 == 0:
            print(i, "of", len(X), flush=True)
    return out


def classes(S: np.ndarray, sizes: np.ndarray, apart: int | None = None, part: float | None = None) -> np.ndarray:
    """Group strings: two belong together if they are linked by a chain of strings in which neighbours differ
    in at most `apart` walked 2-cycles each (or share at least `part` of the larger set).  -> class number per
    string."""
    n = len(S)
    big = np.maximum(sizes[:, None], sizes[None, :])
    link = (big - S <= apart) if apart is not None else (S >= part * big)
    label = np.full(n, -1)
    c = 0
    for i in range(n):
        if label[i] >= 0:
            continue
        stack, label[i] = [i], c
        while stack:
            a = stack.pop()
            for b in np.flatnonzero(link[a] & (label < 0)):
                label[b] = c
                stack.append(int(b))
        c += 1
    return label


def strings_in(files) -> list[str]:
    """The strings of seven symbols in these files: every word of more than 5,000 digits, wherever it stands on its
    line (a harvest line of tsp_chain/hv_an.py begins with the length and a distance)."""
    ws = [w for f in files for line in open(f) for w in line.split() if len(w) > 5000 and w.isdigit()]
    if not ws:
        raise SystemExit("no string of seven symbols in these files")
    return ws


if __name__ == "__main__":
    ws = strings_in(sys.argv[1:])
    X = np.array([walked(w) for w in ws])
    S = shared(X)
    for i, w in enumerate(ws):
        print(len(w), "walked 2-cycles:", int(X[i].sum()), "shared with the others:", S[i].tolist())
