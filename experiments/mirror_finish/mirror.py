"""Main paths that are their own mirror image, and the half-size problem of finishing them in mirror pairs.

A main path that reads the same backwards after a renaming p of the symbols is mapped to itself by
phi(permutation) = p(reversed permutation).  phi maps 1-cycles to 1-cycles and loops (whole 2-cycles) to loops.
If the loops are added in pairs {L, phi(L)}, the finished string is its own mirror image too, and the problem
is half the size: every pair of 1-cycles off the path must be brought in by exactly one pair of loops.

When phi keeps a 1-cycle in place (p of cycle type 2+2+2+1) no such finish exists: a kept 1-cycle off the path
would have to be brought in by a loop that is its own mirror image; such a loop holds exactly two kept
1-cycles, hangs from one and brings in the other, so the one it hangs from would have to be on the path, and
the path holds at most its middle one.  There are 48 kept 1-cycles when there is any.  So only main paths whose
middle is the join 321, a four-letter join, or the middle of a row with an even number of 1-cycles are of use.

All 83 strings of 5,906 that Greg Egan published in 2019 are of this kind (tests/test_mirror_finish.py).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.forest import _search  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import _perm, lay  # noqa: E402


def setup(text: str, n: int = 7, start: int = 0):
    """-> (D, None) or (None, why not).  D holds the mirror map on 1-cycles (sr), on 2-cycles (sq) and the pairs."""
    t = tables(n)
    perms, place, index = _perm(n)
    L = lay(text, n, start)
    if L is None:
        return None, "meets a 1-cycle twice"
    lo = int(perms.min())
    first, last = perms[L.start], perms[L.end]
    p = np.full(n + lo, -1, np.int64)
    p[first[::-1]] = last                     # phi(first permutation) = last permutation
    ph = index[p[perms[:, ::-1]] @ place]      # phi on permutations
    if not (ph[ph] == np.arange(len(ph))).all():
        return None, "renaming is not its own inverse"
    sr = np.zeros(t.n_cycles, np.int64)
    sr[t.cyc] = t.cyc[ph]
    cyc = L.cycles
    if any(int(sr[cyc[i]]) != cyc[len(cyc) - 1 - i] for i in range(len(cyc))):
        return None, "path is not its own mirror image"
    if (sr == np.arange(t.n_cycles)).any():
        return None, "keeps a 1-cycle in place"
    key = {tuple(sorted(int(c) for c in row)): q for q, row in enumerate(t.tc_cycles)}
    sq = np.array([key[tuple(sorted(int(sr[c]) for c in row))] for row in t.tc_cycles], np.int64)
    pair = np.full(t.n_cycles, -1, np.int64)
    count = 0
    for c in range(t.n_cycles):
        if pair[c] < 0:
            pair[c] = pair[sr[c]] = count
            count += 1
    relabel = "".join(str(int(v) - lo + 1) for v in p[lo:])
    return dict(t=t, text=text, L=L, sr=sr, sq=sq, pair=pair, pairs=count, n=n, relabel=relabel), None


def kept_symbols(D) -> list[int]:
    """Symbols (0 to n-1) that the renaming keeps in place."""
    return [i for i, ch in enumerate(D["relabel"]) if ch == str(i + 1)]


def pair_problem(D):
    """-> (members of every usable pair of loops as pairs of 1-cycles, one loop of each pair, on-path flags).
    A loop pair is usable when the loop has at most one 1-cycle on the path, the path does not use part of it,
    and its six 1-cycles lie in six different pairs (otherwise it would meet its own mirror image)."""
    t, L, sq, pair, n = D["t"], D["L"], D["sq"], D["pair"], D["n"]
    on = np.zeros(t.n_cycles, bool)
    on[L.cycles] = True
    hits = on[t.tc_cycles].sum(axis=1)
    hits[sorted(L.forbidden)] = 99
    use, hm = [], []
    for q in np.flatnonzero(hits <= 1):
        q = int(q)
        if int(sq[q]) <= q:
            continue
        members = [int(pair[c]) for c in t.tc_cycles[q]]
        if len(set(members)) != n - 1:
            continue
        use.append(q)
        hm.append(members)
    on_p = np.zeros(D["pairs"], bool)
    on_p[pair[L.cycles]] = True
    return np.array(hm, np.int32).reshape(-1, n - 1), np.array(use, np.int64), on_p


def search_pairs(hm, on_p, cap: int, seed: int = 0):
    """The search of `settle` on a problem of pairs.  -> (result, chosen rows of hm, nodes)."""
    S = hm.shape[1]
    no = len(on_p)
    if (no - int(on_p.sum())) % (S - 1):
        return "dead", None, 0
    if on_p.all():
        return "works", [], 0
    hang, brings, who = [], [], []
    for o, row in enumerate(hm):
        members = [int(c) for c in row]
        for a in [c for c in members if on_p[c]] or members:
            hang.append(a)
            brings.append([c for c in members if c != a])
            who.append(o)
    lists = [[] for _ in range(no)]
    for o, row in enumerate(brings):
        for c in row:
            lists[c].append(o)
    rn = np.array([len(x) for x in lists], np.int32)
    if (rn[~on_p] == 0).any():
        return "dead", None, 0
    ro = np.full((no, rn.max()), -1, np.int32)
    rng = np.random.default_rng(seed)
    for c in range(no):
        ro[c, :rn[c]] = rng.permutation(np.array(lists[c], np.int32))
    sol = np.zeros(no, np.int32)
    d, nodes = _search(np.array(hang, np.int32), np.array(brings, np.int32), ro, rn, on_p,
                       rng.permutation(no).astype(np.int32), cap, sol, S - 1)
    if d == -2:
        return "open", None, int(nodes)
    if d == -1:
        return "dead", None, int(nodes)
    return "works", [who[o] for o in sol[:d]], int(nodes)
