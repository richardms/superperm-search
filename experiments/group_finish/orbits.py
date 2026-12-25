"""Finishes with a prescribed symmetry group: the finishing problem on the orbits of the group.

A finish depends only on the set of 1-cycles that the main path visits.  `mirror_finish/symmetries.py` lists
the maps (a renaming of the symbols, with or without reversal) that keep that set; they form a group G.  For a
subgroup K, a finish that K maps to itself consists of whole K-orbits of loops.  If K moves every 1-cycle
(every orbit of 1-cycles has |K| members), such a finish is exactly a finish of the quotient problem:

  nodes  the orbits of 1-cycles (an orbit is on the main path or off it as a whole);
  loops  the orbits of usable loops whose six 1-cycles lie in six different orbits (then the |K| loops of the
         orbit are disjoint, and none is mapped to itself);
  a loop orbit hangs from one of its six node orbits and brings in the other five.

A tree of the quotient lifts to a tree, and a K-invariant tree projects to one.  The mirror pairs of
`mirror_finish/mirror.py` are the case |K| = 2.  This is the method of Kramer and Mesner for designs with a
prescribed automorphism group, applied to finishes.

A map that keeps a 1-cycle in place (a renaming of order 7, or a reflection of type 2+2+2+1 with reversal)
cannot be in K here: such a finish would need loops that are mapped to themselves, which this tool leaves out.

usage: orbits.py ROUTE [CAP 20000000] [MOST 100000]     every subgroup of the maps of ROUTE, every finish
"""
from __future__ import annotations

import itertools
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
for sub in ("mirror_finish", "cross_finish"):
    sys.path.insert(0, str(ROOT / "experiments" / sub))

from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.routes import build_string, lay  # noqa: E402
from symmetries import T, maps, symmetries  # noqa: E402

N = 7
TC = np.asarray(T.tc_cycles)
KEY = {tuple(sorted(int(c) for c in row)): q for q, row in enumerate(TC)}
_TABLE = None


def table():
    global _TABLE
    if _TABLE is None:
        _TABLE = maps()
    return _TABLE


def group(text: str):
    """The maps that keep the set of 1-cycles of the main path: (their rows of the table as arrays, names)."""
    tab, names = table()
    found = symmetries(text, tab, names)
    rows = [np.asarray(tab[names.index(s)], np.int64) for s in found]
    return rows, found


def subgroups(rows):
    """Every subgroup of the group given by its maps, as sorted tuples of positions in `rows`."""
    index = {r.tobytes(): i for i, r in enumerate(rows)}
    ident = index[np.arange(len(rows[0]), dtype=np.int64).tobytes()]
    mult = [[index[rows[a][rows[b]].tobytes()] for b in range(len(rows))] for a in range(len(rows))]

    def closure(gens):
        have, new = {ident}, set(gens)
        while new:
            have |= new
            new = {mult[a][b] for a in have for b in have} - have
        return tuple(sorted(have))

    found = {closure(())}
    todo = list(found)
    while todo:                                   # add one generator at a time: reaches every subgroup
        H = todo.pop()
        for g in range(len(rows)):
            if g not in H:
                K = closure(H + (g,))
                if K not in found:
                    found.add(K)
                    todo.append(K)
    return sorted(found, key=lambda K: (len(K), K)), mult


def _classes(subs, mult, order: int):
    """The subgroups grouped under conjugation by the whole group: [(representative, the class)]."""
    ident = [i for i in range(order) if all(mult[i][j] == j for j in range(order))][0]
    inv = [row.index(ident) for row in mult]
    seen, out = set(), []
    for K in subs:
        if K in seen:
            continue
        cls = {tuple(sorted(mult[mult[g][k]][inv[g]] for k in K)) for g in range(order)}
        seen |= cls
        out.append((K, cls))
    return out


def conjugacy_classes(subs, mult, order: int):
    """Group the subgroups into classes under conjugation by the whole group; one representative each."""
    return [(K, len(cls)) for K, cls in _classes(subs, mult, order)]


def class_representative(subs, mult, order: int) -> dict:
    """{subgroup: the representative of its class}, the representatives being those of conjugacy_classes."""
    return {S: K for K, cls in _classes(subs, mult, order) for S in cls}


HOP = np.array([int(x[0]) for x in T.tc_names])
HOP -= HOP.min()                                  # the symbol (0 to 6) that hops in each loop


def loop_maps(rows):
    """Each map (given on the 1-cycles) as a map on the 840 loops."""
    return [np.array([KEY[tuple(sorted(int(m[c]) for c in row))] for row in TC], np.int64) for m in rows]


def own_group(loops, lmaps) -> list[int]:
    """The positions of the maps that keep this set of loops."""
    have = np.zeros(len(TC), bool)
    have[list(loops)] = True
    idx = np.asarray(sorted(loops))
    return [i for i, lm in enumerate(lmaps) if have[lm[idx]].all()]


def first_image(loops, lmaps) -> tuple:
    """The smallest of the images of this set of loops under the maps: the same for a whole class of finishes."""
    idx = np.asarray(sorted(loops))
    return min(tuple(sorted(int(x) for x in lm[idx])) for lm in lmaps)


def quotient(text: str, maps_of_K, barred=()):
    """-> (hm, use, on_q, orbit, why).  hm: the six node orbits of every usable loop orbit; use: one loop of
    each; on_q: which node orbits are on the main path; orbit: the orbit of every 1-cycle.  hm is None when K
    keeps a 1-cycle in place or the count of loops is not a multiple of |K| (why says which).
    barred: symbols (0 to 6) that may not hop; the set must be kept by K (it is checked on the loops)."""
    k = len(maps_of_K)
    L = lay(text, N, 0)
    on = np.zeros(T.n_cycles, bool)
    on[L.cycles] = True
    orbit = np.full(T.n_cycles, -1, np.int64)
    count = 0
    for c in range(T.n_cycles):
        if orbit[c] < 0:
            members = {int(m[c]) for m in maps_of_K}
            if len(members) != k:
                return None, None, None, None, "a map keeps a 1-cycle in place"
            orbit[list(members)] = count
            count += 1
    off = T.n_cycles - int(on.sum())
    if off % (5 * k):
        return None, None, None, orbit, f"{off // 5} loops are not a multiple of {k}"
    hits = on[TC].sum(axis=1)
    hits[sorted(L.forbidden)] = 99
    usable = set(int(q) for q in np.flatnonzero(hits <= 1) if int(HOP[q]) not in barred)
    loop_map = loop_maps(maps_of_K)
    use, hm, seen = [], [], set()
    for q in sorted(usable):
        if q in seen:
            continue
        images = {int(lm[q]) for lm in loop_map}
        seen |= images
        nodes = [int(orbit[c]) for c in TC[q]]
        if barred and any(int(HOP[i]) in barred for i in images):
            raise ValueError("the barred symbols are not kept by the group")
        if len(set(nodes)) != 6 or not images <= usable:
            continue
        use.append(q)
        hm.append(nodes)
    on_q = np.zeros(count, bool)
    on_q[orbit[L.cycles]] = True
    return np.array(hm, np.int32).reshape(-1, 6), np.array(use, np.int64), on_q, (orbit, loop_map), None


def lift(chosen, use, loop_map):
    return sorted({int(lm[use[o]]) for o in chosen for lm in loop_map})


def invariant_finishes(text: str, maps_of_K, cap: int = 20_000_000, most: int = 100_000, seed: int = 0) -> dict:
    """Every finish of the main path that all maps of K keep.  -> dict(result "complete" | "stopped at MOST" |
    "step limit" | why not, finishes (lists of loops), strings, steps)."""
    from every import enumerate_trees
    hm, use, on_q, extra, why = quotient(text, maps_of_K)
    if hm is None:
        return dict(result=why, finishes=[], strings=[], steps=0)
    how, found, steps = enumerate_trees(hm, on_q, cap, most, seed)
    finishes, strings = [], []
    for rows_ in found:
        loops = lift(rows_, use, extra[1])
        w = build_string(text, loops, N, 0)
        assert w and is_superpermutation(w, N)
        have = set(loops)
        assert all({int(lm[q]) for q in loops} == have for lm in extra[1])
        finishes.append(loops)
        strings.append(w)
    return dict(result=("complete", "stopped at MOST", "step limit")[how], finishes=finishes, strings=strings,
                steps=steps, loop_orbits=int(len(use)), node_orbits_off=int((~on_q).sum()))


def first_finish(text: str, maps_of_K, barred=(), cap: int = 3_000_000, seed: int = 0) -> dict:
    """One finish that K keeps, by the search of `mirror.search_pairs` on the orbits (random order `seed`).
    -> dict(result "works" | "dead" | "open" | why not, loops, string, steps)"""
    from mirror import search_pairs
    hm, use, on_q, extra, why = quotient(text, maps_of_K, barred)
    if hm is None:
        return dict(result=why, steps=0)
    res, chosen, steps = search_pairs(hm, on_q, int(cap), seed)
    out = dict(result=res, steps=int(steps))
    if res == "works":
        loops = lift(chosen, use, extra[1])
        w = build_string(text, loops, N, 0)
        assert w and is_superpermutation(w, N)
        out.update(loops=loops, string=w)
    return out


def describe(names_of_K):
    """order, how many maps reverse, and the cycle types of the renamings"""
    def ctype(name):
        p = [int(ch) - 1 for ch in name]
        seen, out = set(), []
        for i in range(len(p)):
            if i not in seen:
                n, j = 0, i
                while j not in seen:
                    seen.add(j)
                    j = p[j]
                    n += 1
                out.append(n)
        return "+".join(str(x) for x in sorted(out, reverse=True))
    return dict(order=len(names_of_K), reversing=sum(r for _, r in names_of_K),
                maps=[[nm, r, ctype(nm)] for nm, r in names_of_K])


if __name__ == "__main__":
    text = sys.argv[1]
    cap = int(float(sys.argv[2])) if len(sys.argv) > 2 else 20_000_000
    most = int(sys.argv[3]) if len(sys.argv) > 3 else 100_000
    rows, names = group(text)
    subs, mult = subgroups(rows)
    reps = conjugacy_classes(subs, mult, len(rows))
    print(f"{text}: {len(rows)} maps, {len(subs)} subgroups in {len(reps)} classes")
    for K, size in reps:
        if len(K) == 1:
            continue
        t0 = time.time()
        r = invariant_finishes(text, [rows[i] for i in K], cap, most)
        d = describe([names[i] for i in K])
        print(json.dumps(dict(order=d["order"], reversing=d["reversing"], conjugates=size, result=r["result"],
                              finishes=len(r["finishes"]), strings=len(set(r["strings"])), steps=r["steps"],
                              loop_orbits=r.get("loop_orbits"), seconds=round(time.time() - t0, 1),
                              maps=[f"{nm}{'r' if rev else ''}" for nm, rev, _ in d["maps"]][:4])), flush=True)
