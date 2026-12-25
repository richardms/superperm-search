"""Finish a closed chain of rows with whole 2-cycles chosen in orbits of its own symmetry (issue 48).

A unit of rows repeated k times that closes on itself is mapped to itself by a relabelling s of order k.
If the whole 2-cycles are added in whole orbits of s, the finished closed tour has the same symmetry, and
the problem is k times smaller: every orbit of 1-cycles off the chain must be brought in by exactly one
orbit of 2-cycles, with no closed cycle among the orbits.  That is the problem `_search` of
superperm/forest.py solves, so the same search is run on the orbits.  An answer is lifted to all its
images and the string is built and checked by `build_string`.

A 2-cycle with two of its 1-cycles in one orbit can never be part of a symmetric answer (it would be
used twice or close a cycle), so such 2-cycles are left out; nothing else is lost.  "dead" is a proof
that no symmetric answer exists.  It says nothing about answers without the symmetry: see decide.py.

usage: symforest.py UNIT K CAP [SEED] [N]      e.g.  symforest.py 4 5 1e6       (the five-fold 5,909)
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.forest import _search  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import _perm, build_string, lay, parse  # noqa: E402


def setup(unit: str, k: int, n: int = 7):
    """-> (chain, None) or (None, why not).  The chain is the unit laid k times from permutation 0."""
    t = tables(n)
    perms, place, index = _perm(n)
    text = unit * k
    L = lay(text, n, 0)
    if L is None:
        return None, "meets a 1-cycle twice"
    if not L.closes:
        return None, "does not close"
    m = len(parse(unit))
    lo = int(perms.min())
    s = np.zeros(n + lo, np.int64)
    s[perms[L.entries[0]]] = perms[L.entries[m]]
    sp = index[s[perms] @ place]                                       # the relabelling on permutations
    rows = len(L.entries)
    assert all(int(sp[L.entries[i]]) == L.entries[(i + m) % rows] for i in range(rows))
    order, x = 1, sp.copy()
    while not (x == np.arange(len(sp))).all():
        x, order = sp[x], order + 1
    if order != k:
        return None, f"the relabelling has order {order}"
    sr = np.zeros(t.n_cycles, np.int64)
    sr[t.cyc] = t.cyc[sp]                                              # ... on 1-cycles
    sq = np.zeros(len(t.tc_cycles), np.int64)
    sq[t.tc] = t.tc[sp]                                                # ... on 2-cycles
    orbit = np.full(t.n_cycles, -1, np.int64)
    count = 0
    for c in range(t.n_cycles):
        if orbit[c] < 0:
            x = c
            while orbit[x] < 0:
                orbit[x] = count
                x = int(sr[x])
            count += 1
    if count * k != t.n_cycles:
        return None, "the relabelling keeps a 1-cycle in place"
    relabel = "".join(str(int(v) - lo + 1) for v in s[lo:])
    return dict(t=t, text=text, L=L, sr=sr, sq=sq, orbit=orbit, orbits=count, k=k, n=n, relabel=relabel), None


def solve(D, cap: int, seed: int = 0):
    """-> ("works", 2-cycles, nodes, options) / ("dead", None, ...) / ("open", None, ...) at the node cap."""
    t, L, sr, sq, orbit, no, k, n = (D[x] for x in ("t", "L", "sr", "sq", "orbit", "orbits", "k", "n"))
    nb = n - 2
    on = np.zeros(t.n_cycles, bool)
    on[L.cycles] = True
    hits = on[t.tc_cycles].sum(axis=1)
    hits[sorted(L.forbidden)] = 99
    seen, use, hang, brings = set(), [], [], []
    for q in np.flatnonzero(hits <= 1):
        members = [int(c) for c in t.tc_cycles[q]]
        if len({int(orbit[c]) for c in members}) != n - 1:
            continue
        for a in [c for c in members if on[c]] or members:
            key, qq, aa = (int(q), a), int(q), a
            for _ in range(k - 1):
                qq, aa = int(sq[qq]), int(sr[aa])
                key = min(key, (qq, aa))
            if key in seen:
                continue
            seen.add(key)
            use.append(int(q))
            hang.append(int(orbit[a]))
            brings.append([int(orbit[c]) for c in members if c != a])
    on_o = np.zeros(no, bool)
    on_o[orbit[L.cycles]] = True
    if (no - int(on_o.sum())) % nb:
        return "dead", None, 0, len(use)
    if on_o.all():
        return "works", [], 0, len(use)
    lists = [[] for _ in range(no)]
    for o, row in enumerate(brings):
        for c in row:
            lists[c].append(o)
    rn = np.array([len(x) for x in lists], np.int32)
    if (rn[~on_o] == 0).any():
        return "dead", None, 0, len(use)
    ro = np.full((no, rn.max()), -1, np.int32)
    rng = np.random.default_rng(seed)
    for c in range(no):
        ro[c, :rn[c]] = rng.permutation(np.array(lists[c], np.int32))
    sol = np.zeros(no, np.int32)
    d, nodes = _search(np.array(hang, np.int32), np.array(brings, np.int32), ro, rn, on_o,
                       rng.permutation(no).astype(np.int32), cap, sol, nb)
    if d == -2:
        return "open", None, int(nodes), len(use)
    if d == -1:
        return "dead", None, int(nodes), len(use)
    loops = set()
    for o in sol[:d]:
        q = use[o]
        for _ in range(k):
            loops.add(q)
            q = int(sq[q])
    return "works", sorted(loops), int(nodes), len(use)


def symmetric_string(unit: str, k: int, cap: int = 1_000_000, seed: int = 0, n: int = 7):
    """-> (result, string or None, facts)."""
    D, why = setup(unit, k, n)
    if D is None:
        return why, None, {}
    res, loops, nodes, options = solve(D, cap, seed)
    L = D["L"]
    facts = dict(unit=unit, k=k, rows=len(L.rows), classes=len(L.cycles), V=L.score, relabel=D["relabel"],
                 res=res, nodes=nodes, options=options)
    if res != "works":
        return res, None, facts
    w = build_string(D["text"], loops, n, 0)
    assert w is not None, (unit, k)
    facts["length"] = len(w)
    return res, w, facts


if __name__ == "__main__":
    unit, k, cap = sys.argv[1], int(sys.argv[2]), int(float(sys.argv[3]))
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    n = int(sys.argv[5]) if len(sys.argv) > 5 else 7
    t0 = time.time()
    res, w, facts = symmetric_string(unit, k, cap, seed, n)
    print(unit, "x", k, res, {a: b for a, b in facts.items() if a not in ("unit", "k", "res")}, f"{time.time() - t0:.1f}s", flush=True)
    if w:
        print(w)
