"""Every main path that fits beside a fixed set of closed chains (issue 112, several chains packed together).

    python experiments/chain_parts/beside.py NCHAINS VALUE MMAX OUT.jsonl [SAT_SECONDS] [free|touch] [wide|record]

With several chains in place of loops the total is T = K + sum(V - 6), K the value of the main path.  The 16-row
chain `4666`x4 (V = 8) gains 2, so six of them beside a main path of value 8 would be T = 20, a string of 5,904,
and beside one of value 3 it would be T = 15.  The chains take most of the 720 1-cycles (88 each), so here the
chains are laid first and the main path is searched in what they leave:

  - `chain_sets` lists the sets of pairwise disjoint placements of a chain, one of each class under the 10,080
    symmetries (two placements of `4666`x4 never share exactly one 1-cycle, so chains do not touch each other);
  - `free_paths` lists every main path of exactly value K with at most MMAX rows whose 1-cycles are free of the
    chains, or (touch) share at most one 1-cycle with a chain, which it leaves from another permutation than the
    chain does.  Rows 6/5/4/3, the five joins of three letters and all 23 of four letters (`wide`), or rows 6/4/3
    with 321 and [4321] (`record`).  The search is cut by "m more rows add at most g(m)", g(m) the largest value
    of a main path of m rows in the same make (`gtable`, exact, by branch and bound);
  - `verdict` builds the finish problem (chains that share a 1-cycle with the main path are touching, the others
    floating), runs the first test, the search and the SAT finisher.

The script does this for every class of sets of NCHAINS placements of `4666`x4 and writes one line a main path.

    python experiments/chain_parts/beside.py only NCHAINS NTHREE OUT.jsonl [SAT_SECONDS]

is the same without a main path: NCHAINS placements and NTHREE whole 3-cycles tied by loops (`chains_only`).
"""
from __future__ import annotations

import collections
import json
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import parts                                                  # noqa: E402
from superperm.kernel import tables                           # noqa: E402
from superperm.routes import join_table, lay                  # noqa: E402

THREE = ["321", "213", "132", "312", "231"]
FOUR = ["4321", "1243", "1324", "1342", "1423", "1432", "2134", "2143", "2314", "2341", "2413", "2431", "3124",
        "3142", "3214", "3241", "3412", "3421", "4123", "4132", "4213", "4231", "4312"]
MAKES = {"wide": (THREE + FOUR, (6, 5, 4, 3)), "record": (["321", "4321"], (6, 4, 3))}
CHAIN = "4666466646664666"


@njit(cache=True)
def _dfs(starts, allowed, chain_exit, nchains, cyc, w1_inv, w2, J, jcost, rowlens, K, mmax, cap,
         o_start, o_len, o_d, o_j, B, first):
    """Depth first over main paths.  allowed[c]: 0 free, i > 0 a 1-cycle of chain i (at most one of them may be
    shared, and not left from chain_exit[c]), -1 barred.  B[m]: the most that m more rows can add.  Records the
    paths of value K (first: stops at the first of value K or more)."""
    seen = np.zeros(allowed.shape[0], np.bool_)
    touched = np.zeros(nchains + 1, np.int64)
    nrow, nj = rowlens.shape[0], J.shape[0]
    E = np.zeros(mmax, np.int64)                  # entry permutation of the row at each depth
    V = np.zeros(mmax, np.int64)                  # value before the row
    V1 = np.zeros(mmax, np.int64)                 # value after the row
    X = np.zeros(mmax, np.int64)                  # permutation the row is left from
    di = np.zeros(mmax, np.int64)
    ji = np.zeros(mmax, np.int64)
    JU = np.zeros(mmax, np.int64)                 # join taken after the row
    laid = np.zeros(mmax, np.bool_)
    RC = np.zeros((mmax, 6), np.int64)
    nout = 0
    nodes = 0
    for s in starts:
        depth = 0
        E[0] = s
        V[0] = 0
        di[0] = -1
        laid[0] = False
        while depth >= 0:
            if not laid[depth]:
                di[depth] += 1
                if di[depth] >= nrow:
                    depth -= 1
                    continue
                d = rowlens[di[depth]]
                e = E[depth]
                ok = True
                q = 0
                x = 0
                while q < d:
                    c = cyc[e]
                    x = w1_inv[e]
                    a = allowed[c]
                    if seen[c] or a < 0:
                        ok = False
                    elif a > 0 and (touched[a] > 0 or chain_exit[c] == x):
                        ok = False
                    if not ok:
                        break
                    seen[c] = True
                    if a > 0:
                        touched[a] += 1
                    RC[depth, q] = c
                    q += 1
                    if q < d:
                        e = w2[x]
                if not ok:
                    for u in range(q):
                        c = RC[depth, u]
                        seen[c] = False
                        if allowed[c] > 0:
                            touched[allowed[c]] -= 1
                    continue
                nodes += 1
                laid[depth] = True
                X[depth] = x
                V1[depth] = V[depth] + d - 5
                ji[depth] = 0
                if V1[depth] == K or (first and V1[depth] > K):
                    if nout < cap:
                        o_start[nout] = s
                        o_len[nout] = depth + 1
                        for u in range(depth + 1):
                            o_d[nout, u] = rowlens[di[u]]
                            o_j[nout, u] = JU[u] if u < depth else -1
                    nout += 1
                    if first:
                        return nout, nodes
            else:
                if depth + 1 >= mmax or ji[depth] >= nj:
                    d = rowlens[di[depth]]
                    for u in range(d):
                        c = RC[depth, u]
                        seen[c] = False
                        if allowed[c] > 0:
                            touched[allowed[c]] -= 1
                    laid[depth] = False
                    continue
                j = ji[depth]
                ji[depth] += 1
                v2 = V1[depth] - 5 * jcost[j]
                if v2 + B[mmax - depth - 1] < K:
                    continue
                e2 = J[j, X[depth]]
                c = cyc[e2]
                if seen[c] or allowed[c] < 0:
                    continue
                JU[depth] = j
                depth += 1
                E[depth] = e2
                V[depth] = v2
                di[depth] = -1
                laid[depth] = False
    return nout, nodes


def _arrays(joins, rows):
    t = tables(7)
    J = np.array([join_table(7, c) for c in joins], np.int64)
    jcost = np.array([len(c) - 3 for c in joins], np.int64)
    return (t.cyc.astype(np.int64), t.w1_inv.astype(np.int64), t.w2.astype(np.int64), J, jcost,
            np.array(rows, np.int64))


_G: dict[tuple, list[int]] = {}


def gtable(mmax: int, joins, rows=(6, 5, 4, 3)) -> np.ndarray:
    """g[m] = the largest value of a main path with at most m rows, by branch and bound on g itself"""
    g = _G.setdefault((tuple(joins), tuple(rows)), [0])
    t = tables(7)
    free = np.zeros(t.n_cycles, np.int64)
    none = np.full(t.n_cycles, -1, np.int64)
    arrays = _arrays(joins, rows)
    while len(g) <= mmax:
        m = len(g)
        z1, z2 = np.zeros(1, np.int64), np.zeros((1, m), np.int8)
        nout, nodes = _dfs(np.zeros(1, np.int64), free, none, 0, *arrays, g[-1] + 1, m, 1, z1, z1.copy(), z2,
                           z2.copy(), np.array(g + [g[-1] + 1], np.int64), True)
        g.append(g[-1] + (1 if nout else 0))
    return np.array(g[:mmax + 1], np.int64)


def free_paths(chains, K: int, mmax: int, joins, rows=(6, 5, 4, 3), touch: bool = False, cap: int = 2_000_000):
    """chains: items of `parts.Chains`.  -> ([(text, start permutation)], number found, nodes)"""
    t = tables(7)
    allowed = np.zeros(t.n_cycles, np.int64)
    chain_exit = np.full(t.n_cycles, -1, np.int64)
    for i, (cy, ex, k) in enumerate(chains):
        if (allowed[cy] != 0).any():
            raise ValueError("the chains must not meet")
        allowed[cy] = (i + 1) if touch else -1
        e = np.array(parts.exits_of(k))
        chain_exit[t.cyc[e]] = e
    starts = np.flatnonzero(allowed[t.cyc] >= 0).astype(np.int64)
    o_start, o_len = np.zeros(cap, np.int64), np.zeros(cap, np.int64)
    o_d, o_j = np.zeros((cap, mmax), np.int8), np.zeros((cap, mmax), np.int8)
    nout, nodes = _dfs(starts, allowed, chain_exit, len(chains), *_arrays(joins, rows), K, mmax, cap, o_start,
                       o_len, o_d, o_j, gtable(mmax, joins, rows), False)
    if nout > cap:
        raise ValueError(f"{nout} main paths, more than cap = {cap}")
    out = []
    for i in range(nout):
        text = ""
        for u in range(o_len[i]):
            text += str(o_d[i, u])
            if u < o_len[i] - 1 and joins[o_j[i, u]] != "321":
                text += "[" + joins[o_j[i, u]] + "]"
        out.append((text, int(o_start[i])))
    return out, int(nout), int(nodes)


_IMG: dict[str, np.ndarray] = {}


def _images(CH: parts.Chains) -> np.ndarray:
    """img[k, b] = the placement that symmetry k maps placement b to"""
    if CH.text not in _IMG:
        G, rev, on1 = parts.actions(CH.n)
        key = {m.tobytes(): i for i, m in enumerate(CH.mask)}
        if len(key) != len(CH.mask):
            raise ValueError("two walks on one set of 1-cycles: not handled here")
        img = np.zeros((len(G), len(CH.mask)), np.int64)
        for k in range(len(G)):
            inv = np.argsort(on1[k])
            for b, m in enumerate(CH.mask[:, inv]):
                img[k, b] = key[m.tobytes()]
        _IMG[CH.text] = img
    return _IMG[CH.text]


def chain_sets(CH: parts.Chains, size: int) -> list[tuple[tuple[int, ...], int]]:
    """sets of `size` pairwise disjoint placements, one of each class under the symmetries: [(set, class size)]"""
    img = _images(CH)
    M = CH.mask.astype(np.int32)
    ov = M @ M.T
    adj = [set(np.flatnonzero(ov[i] == 0).tolist()) for i in range(len(M))]
    sets: list[tuple[int, ...]] = []

    def grow(cur, cand):
        if len(cur) == size:
            sets.append(tuple(cur))
            return
        for v in sorted(cand):
            if v > cur[-1]:
                grow(cur + [v], cand & adj[v])
    for a in range(len(M)):
        grow([a], adj[a])
    seen, reps = set(), []
    for x in sets:
        if x in seen:
            continue
        orbit = {tuple(row) for row in np.sort(img[:, list(x)], axis=1).tolist()}
        seen |= orbit
        reps.append((x, len(orbit)))
    return reps


def problem(walks, n: int = 7):
    """The finish problem of laid walks; the first is the root (a main path, or a closed chain cut open).

    Walks that share a 1-cycle are one part: they share exactly one, leave it from different permutations, and the
    walks joined this way form no ring (`parts.tree_problem` takes touching chains on the root only).  Every other
    part is one vertex.  -> (loops as rows of vertex numbers, their 2-cycles, on), or None when the first test
    fails; ValueError when the walks are no structure."""
    t = tables(n)
    owner = np.full(t.n_cycles, -1, np.int64)
    comp = list(range(len(walks)))

    def find(i):
        while comp[i] != i:
            i = comp[i]
        return i
    exits: list[int] = []
    for i, k in enumerate(walks):
        cy = np.array(k.cycles)
        met = [find(int(o)) for o in owner[cy] if o >= 0]
        if len(set(met)) != len(met):
            raise ValueError("two walks share more than one 1-cycle, or the walks form a ring")
        for c in met:
            comp[c] = i
        owner[cy[owner[cy] < 0]] = i
        exits += parts.exits_of(k)
    if len(set(exits)) != len(exits):
        raise ValueError("two walks leave a 1-cycle from the same permutation")
    part = np.array([find(int(o)) if o >= 0 else -1 for o in owner])
    root = find(0)
    others = sorted(set(part.tolist()) - {-1, root})
    single = np.flatnonzero((part == -1) | (part == root))
    vid = np.full(t.n_cycles, -1, np.int64)
    vid[single] = np.arange(len(single))
    for j, c in enumerate(others):
        vid[part == c] = len(single) + j
    on = np.zeros(len(single) + len(others), bool)
    on[vid[part == root]] = True
    rows = vid[t.tc_cycles]
    srt = np.sort(rows, axis=1)
    ok = (srt[:, 1:] != srt[:, :-1]).all(axis=1) & (on[rows].sum(axis=1) <= 1)
    ok[np.unique(t.tc[np.array(exits)])] = False
    use = np.flatnonzero(ok)
    cover = np.zeros(len(on), bool)
    cover[rows[use].ravel()] = True
    if not cover[~on].all() or (len(on) - int(on.sum())) % (n - 2):
        return None
    return rows[use].astype(np.int32), use, on


def verdict(text: str, start: int, chains, cap: float = 2e5, sat: float = 60.0) -> dict:
    """the finish of a main path laid from `start` with the chains (touching where they share a 1-cycle)"""
    t = tables(7)
    kM = lay(text, 7, start)
    P = np.zeros(t.n_cycles, bool)
    P[kM.cycles] = True
    touch = [it for it in chains if P[it[0]].sum() == 1]
    floats = [it for it in chains if not P[it[0]].any()]
    if len(touch) + len(floats) != len(chains):
        raise ValueError("a chain shares more than one 1-cycle with the main path")
    pr = parts.tree_problem(kM, touch, floats)
    if pr is None:
        return dict(result="fails the first test", touching=len(touch))
    hm, use, on = pr
    res, chosen, tool, steps = parts.decide(hm, on, cap, sat)
    out = dict(result=res, tool=tool, steps=steps, touching=len(touch), loops=(len(on) - int(on.sum())) // 5)
    if res == "works":
        loops = sorted(int(use[o]) for o in chosen)
        w = parts.build(text, [it[2] for it in chains], loops, 7, start)
        out.update(loop_list=loops, length=len(w) if w else None, string=w)
    return out


def run(nchains: int, K: int, mmax: int, out: str, sat: float = 60.0, touch: bool = True, make: str = "wide",
        textC: str = CHAIN) -> dict:
    CH = parts.Chains(textC)
    joins, rows = MAKES[make]
    tot = collections.Counter()
    with open(out, "a", buffering=1) as fh:
        for ci, (members, size) in enumerate(chain_sets(CH, nchains) if nchains > 1 else [((0,), len(CH.items))]):
            items = [CH.items[i] for i in members]
            found, nout, nodes = free_paths(items, K, mmax, joins, rows, touch)
            tot["main paths"] += nout
            tot["nodes"] += nodes
            for text, start in found:
                v = verdict(text, start, items, sat=sat)
                tot[v["result"]] += 1
                if v["result"] == "works":
                    print("WORKS", nchains, text, start, v.get("length"), flush=True)
                fh.write(json.dumps(dict(chain=textC, chains=nchains, chain_class=ci, class_size=size,
                                         chain_starts=[int(it[2].start) for it in items], route=text, start=start,
                                         value=K, T=K + nchains * (CH.value - 6), **v)) + "\n")
            print(nchains, "chains, class", ci, "of size", size, "|", nout, "main paths", dict(tot), flush=True)
    return dict(tot)


def chains_only(nchains: int, nthree: int, out: str, sat: float = 60.0, textC: str = CHAIN) -> dict:
    """NCHAINS placements of the chain and NTHREE whole 3-cycles tied by loops, no main path: T = 6 + sum(V - 6).
    Every class of chain sets with every choice of 3-cycles that makes a structure with them (floating, or
    sharing one 1-cycle with a chain or with another 3-cycle)."""
    import itertools
    CH, C3 = parts.Chains(textC), parts.Chains("66666")
    T = 6 + nchains * (CH.value - 6) + nthree * (C3.value - 6)
    tot = collections.Counter()
    with open(out, "a", buffering=1) as fh:
        for ci, (members, size) in enumerate(chain_sets(CH, nchains) if nchains > 1 else [((0,), len(CH.items))]):
            walks = [CH.items[i][2] for i in members]
            used = CH.mask[list(members)]
            fits = [int(w) for w in np.flatnonzero((C3.mask.astype(np.int32) @ used.T.astype(np.int32)).max(axis=1)
                                                   <= 1)]
            for combo in itertools.combinations(fits, nthree):
                three = [C3.items[w][2] for w in combo]
                try:
                    pr = problem(walks + three)
                except ValueError:
                    continue
                tot["sets"] += 1
                line = dict(chain=textC, chains=nchains, three_cycles=nthree, T=T, chain_class=ci, class_size=size,
                            chain_starts=[int(k.start) for k in walks], three_starts=[int(k.start) for k in three])
                if pr is None:
                    tot["fails the first test"] += 1
                    fh.write(json.dumps(dict(line, result="fails the first test")) + "\n")
                    continue
                hm, use, on = pr
                res, chosen, tool, steps = parts.decide(hm, on, 2e5, sat)
                tot[res] += 1
                line.update(result=res, tool=tool, steps=steps)
                if res == "works":
                    loops = sorted(int(use[o]) for o in chosen)
                    w = parts.build(textC, walks[1:] + three, loops, 7, walks[0].start)
                    line.update(loop_list=loops, length=len(w) if w else None, string=w)
                    print("WORKS", nchains, nthree, line["length"], flush=True)
                fh.write(json.dumps(line) + "\n")
            print(nchains, "chains,", nthree, "3-cycles, class", ci, "of size", size, dict(tot), flush=True)
    return dict(tot)


if __name__ == "__main__":
    a = sys.argv[1:]
    t0 = time.time()
    if a[0] == "only":
        print("done", chains_only(int(a[1]), int(a[2]), a[3], float(a[4]) if len(a) > 4 else 60.0),
              f"{time.time() - t0:.1f} s")
        sys.exit()
    tot = run(int(a[0]), int(a[1]), int(a[2]), a[3], float(a[4]) if len(a) > 4 else 60.0,
              (a[5] if len(a) > 5 else "touch") == "touch", a[6] if len(a) > 6 else "wide")
    print("done", tot, f"{time.time() - t0:.1f} s")
