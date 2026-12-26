"""Finish a main path by letting every 1-cycle choose the loop that brings it in (needs numba).

Every 1-cycle off the main path names one of the (at most seven) usable loops through it.  A loop is right
when it is named by nobody, or by all of its 1-cycles but the one it hangs from.  The penalty of a loop named
by c of its 1-cycles is min(c, 5 - c) (and 1 for all six).  One move renames one 1-cycle; annealing on the
total penalty.  At penalty 0 the loops are read off and checked for closed rings of loops that hang from
each other; a state with such a ring is annealed on.

"works" comes with loops that build a checked string.  Running out of moves proves nothing.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
from numba import njit

from superperm.routes import build_string
from repair import setup


@njit(cache=True)
def _anneal(vh, vn, offv, pen, kind, col, cnt, seed, moves, t_hi, t_lo):
    """Anneal from the given state until the penalty is 0 or the moves run out; -> (penalty, lowest, moves)."""
    np.random.seed(seed)
    nv = offv.shape[0]
    E = 0
    for b in range(cnt.shape[0]):
        E += pen[kind[b], cnt[b]]
    best = E
    it = 0
    ratio = (t_lo / t_hi) ** (1.0 / max(1, moves))
    T = t_hi
    while it < moves and E > 0:
        it += 1
        T *= ratio
        v = offv[np.random.randint(nv)]
        k = vn[v]
        if k < 2:
            continue
        j = np.random.randint(k - 1)
        if j >= col[v]:
            j += 1
        b1 = vh[v, col[v]]
        b2 = vh[v, j]
        d = pen[kind[b1], cnt[b1] - 1] - pen[kind[b1], cnt[b1]] + pen[kind[b2], cnt[b2] + 1] - pen[kind[b2], cnt[b2]]
        if d <= 0 or np.random.random() < np.exp(-d / T):
            cnt[b1] -= 1
            cnt[b2] += 1
            col[v] = j
            E += d
            if E < best:
                best = E
    return E, best, it


def read_off(hm, vh, on, col):
    """At penalty 0: -> (loops as indices of hm, number of 1-cycles on closed rings)."""
    nr = len(on)
    brings = np.full(nr, -1, np.int64)
    for v in np.flatnonzero(~on):
        brings[v] = vh[v, col[v]]
    chosen = sorted(set(int(b) for b in brings if b >= 0))
    hang = {}
    for b in chosen:
        rest = [int(c) for c in hm[b] if brings[c] != b]
        assert len(rest) == 1, (b, rest)
        hang[b] = rest[0]
    state = np.zeros(nr, np.int8)  # 1 = reaches the main path, 2 = on or below a closed ring
    state[on] = 1
    for v in np.flatnonzero(~on):
        path, x = [], int(v)
        while state[x] == 0 and x not in path:
            path.append(x)
            x = hang[int(brings[x])]
        state[path] = 1 if state[x] == 1 else 2
    return chosen, int((state == 2).sum())


def finish(text: str, n: int = 7, start=0, moves: int = 200_000_000, seed: int = 0, t_hi: float = 0.9,
           t_lo: float = 0.12, t_again: float = 0.3, tries: int = 50, verbose: bool = False):
    """-> ("works", loops, moves used) / ("dead", None, 0) / ("open", lowest penalty, moves used)."""
    s = setup(text, n, start)
    if s is None:
        return "dead", None, 0
    hm, use, vh, vn, on, B = s
    if B == 0:
        return ("works", [], 0) if build_string(text, [], n, start) else ("dead", None, 0)
    if not len(use) or (vn[~on] == 0).any():
        return "dead", None, 0
    S = hm.shape[1]
    kind = on[hm].sum(axis=1).astype(np.int64)  # 0: all 1-cycles off the main path, 1: one on it
    pen = np.zeros((2, S + 1), np.int64)
    for c in range(S + 1):
        pen[0, c] = min(c, S - 1 - c) if c < S else 1
        pen[1, c] = min(c, S - 1 - c) if c < S else 99
    rng = np.random.default_rng(seed)
    offv = np.flatnonzero(~on).astype(np.int32)
    col = np.zeros(len(on), np.int32)
    cnt = np.zeros(len(use), np.int32)
    for v in offv:
        col[v] = rng.integers(vn[v])
        cnt[vh[v, col[v]]] += 1
    E, best, used = _anneal(vh, vn, offv, pen, kind, col, cnt, int(rng.integers(1 << 30)), moves, t_hi, t_lo)
    total, low = used, best
    for t in range(tries):
        if E > 0:
            break
        chosen, ring = read_off(hm, vh, on, col)
        if verbose:
            print("  penalty 0 after", total, "moves; 1-cycles on or below closed rings:", ring, flush=True)
        if ring == 0:
            loops = sorted(int(use[b]) for b in chosen)
            assert len(loops) == B and build_string(text, loops, n, start), text
            return "works", loops, total
        for _ in range(3 * len(offv)):  # shake, then anneal again from a low temperature
            v = int(offv[rng.integers(len(offv))])
            if vn[v] > 1 and rng.random() < 0.02:
                cnt[vh[v, col[v]]] -= 1
                col[v] = rng.integers(vn[v])
                cnt[vh[v, col[v]]] += 1
        E, best, used = _anneal(vh, vn, offv, pen, kind, col, cnt, int(rng.integers(1 << 30)), moves // 10, t_again, t_lo)
        total += used
    return "open", int(low if E > 0 else 0), total


if __name__ == "__main__":
    import time

    text = sys.argv[1]
    moves = int(float(sys.argv[2])) if len(sys.argv) > 2 else 200_000_000
    for seed in range(int(sys.argv[3]) if len(sys.argv) > 3 else 1):
        t0 = time.time()
        res, loops, used = finish(text, 7, 0, moves, seed, verbose=True)
        print(seed, res, loops if res != "works" else len(loops), used, round(time.time() - t0, 1), "s", flush=True)
