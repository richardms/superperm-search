"""Every closed chain of rows that a renaming of the symbols turns by one K-th of its length (compiled).

A unit of M rows is walked from a fixed permutation.  If the renaming g that takes the first permutation to the
permutation the unit ends on has order K, and the K copies of the unit (the unit renamed by g, by g twice, ...)
never meet a 1-cycle twice, the unit walked K times is a closed chain that g maps to itself.  Its value is K times
the value of the unit (1-cycles less 5 for every row and for every letter of a join beyond three); cut open at a
join of L letters it is a main path of that value plus 5 * (L - 3).

This is the search of `experiments/sym_chains/chains.py` (issue 48) for a chosen set of rows and joins, with the
first test inside: a chain is written only if every 1-cycle off it lies in a whole 2-cycle that has at most one
1-cycle on the chain.  A closed chain can be walked from any of its rows; a row adds at most 1 to the value, so
there is a start from which every partial sum of the unit's value is at least 1.  Only such units are followed, and
of the turns of one unit that all qualify only the first in dictionary order is written.

    python experiments/long_rings/rings.py K MMAX VUNIT JOINS ROWS OUT.jsonl [PART NPARTS] [all] [any]

K the order of the renaming, MMAX the most rows in a unit, VUNIT the least value of a unit (5 with K = 2: a closed
chain of value 10, which cut at a join of four letters is a main path of value 15, a string of 5,905).
`all` writes the chains that fail the first test too.  Only units whose value is a multiple of 5 are taken, unless
`any` is given (issue 112).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "long_palindromes"))

from lister import loop_tables  # noqa: E402
from superperm.routes import _perm, join_table  # noqa: E402

N = 7
SPLIT = 12


def renamings():
    """order[x]: the order of the renaming that takes permutation 0 to permutation x; act[x, c]: where that
    renaming takes the 1-cycle c."""
    perms, place, index = _perm(N)
    lo = int(perms.min())
    cyc = loop_tables()[0]
    P = len(perms)
    order = np.zeros(P, np.int32)
    act = np.zeros((P, int(cyc.max()) + 1), np.int16)
    for x in range(P):
        p = np.zeros(N + lo, np.int64)
        p[perms[0]] = perms[x]
        act[x, cyc] = cyc[index[p[perms] @ place]]
        q, o = perms[x] - lo, 1
        while (q != np.arange(N)).any():
            q, o = (perms[x] - lo)[q], o + 1
        order[x] = o
    return order, act


@njit(cache=True)
def _first(jsel, dsel, m, cost):
    """Is this unit the first in dictionary order among its turns whose partial sums are all at least 1?"""
    for t in range(1, m):
        v, ok = 0, True
        for i in range(m):
            a = (t + i) % m
            v += dsel[a] - 5 - cost[jsel[a]]
            if v < 1:
                ok = False
                break
        if not ok:
            continue
        for i in range(m):
            a = (t + i) % m
            if jsel[a] != jsel[i]:
                if jsel[a] < jsel[i]:
                    return False
                break
            if dsel[a] != dsel[i]:
                if dsel[a] < dsel[i]:
                    return False
                break
    return True


@njit(cache=True)
def _run(k, joins, rows, mmax, vmin, step, jt, cost, cyc, w1i, w2, through, order, act, part, nparts, keep_all, out,
         hist):
    """Depth-first over the units.  out[i] = rows of the unit, its value, passes, then (join, row) for each row.
    hist[rows of the unit, value / step] = (closed chains, pass the first test); only units whose value is a
    multiple of `step` are taken.  Returns (written, nodes, overflow)."""
    nj, nr = len(joins), len(rows)
    nc, nq = through.shape[0], int(through.max()) + 1
    seen = np.zeros(nc, np.uint8)
    both = np.zeros(nc, np.uint8)
    hits = np.zeros(nq, np.int32)
    xs = np.zeros(mmax + 1, np.int32)
    vs = np.zeros(mmax + 1, np.int32)
    ji = np.zeros(mmax + 1, np.int32)
    di = np.zeros(mmax + 1, np.int32)
    nl = np.zeros(mmax + 1, np.int32)
    laid = np.zeros((mmax + 1, 6), np.int32)
    jsel = np.zeros(mmax + 1, np.int32)
    dsel = np.zeros(mmax + 1, np.int32)
    depth, n, nodes, split, over = 0, 0, 0, 0, False
    xs[0], vs[0], ji[0], di[0] = 0, 0, 0, -1
    while depth >= 0:
        for i in range(nl[depth]):                     # take the row of this level back
            seen[laid[depth, i]] = 0
        nl[depth] = 0
        di[depth] += 1
        if di[depth] == nr:
            di[depth] = 0
            ji[depth] += 1
        if ji[depth] >= nj:
            depth -= 1
            continue
        j, d = joins[ji[depth]], rows[di[depth]]
        left = mmax - depth - 1
        vv = vs[depth] - cost[j] + d - 5
        if vv < 1 or vv + left < vmin:
            continue
        ee, ok, xx = jt[j, xs[depth]], True, 0
        for q in range(d):
            c = cyc[ee]
            if seen[c]:
                ok = False
                break
            seen[c] = 1
            laid[depth, nl[depth]] = c
            nl[depth] += 1
            xx = w1i[ee]
            if q < d - 1:
                ee = w2[xx]
        if not ok:
            continue
        jsel[depth], dsel[depth] = j, d
        if depth == SPLIT - 1:
            split += 1
            if split % nparts != part:
                continue
        if depth >= SPLIT - 1 or part == 0:
            nodes += 1
            m = depth + 1
            if vv >= vmin and vv % step == 0 and order[xx] == k:
                # the copies of the unit: the unit renamed by g, by g twice, ...
                clash, cnt = False, 0
                for a in range(m):
                    for i in range(nl[a]):
                        c = laid[a, i]
                        for t in range(k - 1):
                            c = act[xx, c]
                            if seen[c] or both[c]:
                                clash = True
                                break
                            both[c] = 1
                            cnt += 1
                        if clash:
                            break
                    if clash:
                        break
                if not clash and _first(jsel, dsel, m, cost):
                    for c in range(nc):
                        if seen[c] or both[c]:
                            for i in range(through.shape[1]):
                                hits[through[c, i]] += 1
                    good = True
                    for c in range(nc):
                        if not (seen[c] or both[c]):
                            alive = False
                            for i in range(through.shape[1]):
                                if hits[through[c, i]] <= 1:
                                    alive = True
                                    break
                            if not alive:
                                good = False
                                break
                    hits[:] = 0
                    hist[m, vv // step, 0] += 1
                    hist[m, vv // step, 1] += good
                    if good or keep_all:
                        if n < out.shape[0]:
                            out[n, 0], out[n, 1], out[n, 2] = m, vv, good
                            for i in range(m):
                                out[n, 3 + 2 * i], out[n, 4 + 2 * i] = jsel[i], dsel[i]
                            n += 1
                        else:
                            over = True
                if cnt:
                    both[:] = 0
        if left:
            depth += 1
            xs[depth], vs[depth], ji[depth], di[depth], nl[depth] = xx, vv, 0, -1, 0
    return n, nodes, over


def tag(j):
    return "" if j == "321" else "[" + j + "]"


def texts(pairs, k):
    """(unit text, main path text, letters beyond three of the join it is cut at): the closed chain is cut open at
    its first join of the most letters, so that the main path has the highest value a cut can give."""
    m = len(pairs)
    unit = "".join(str(d) + tag(pairs[(i + 1) % m][0]) for i, (j, d) in enumerate(pairs))
    cut = max(range(m), key=lambda i: (len(pairs[i][0]), -i))
    ring = [pairs[(cut + i) % m] for i in range(k * m)]
    return unit, str(ring[0][1]) + "".join(tag(j) + str(d) for j, d in ring[1:]), len(pairs[cut][0]) - 3


def grow(k, mmax, vmin, joins, rows, part=0, nparts=1, keep_all=False, room=2_000_000, step=5):
    """[(unit text, main path text, value of the main path, rows of the chain, value of the chain, passes)],
    histogram {(rows of the chain, value of the chain): [chains, passing]}, nodes.
    step 5: only units whose value is a multiple of 5 (a chain that loops alone can finish); step 1: every value
    (issue 112: other closed chains beside the ring change the total)."""
    cyc, w1i, w2, through = loop_tables()
    order, act = renamings()
    names = sorted(joins, key=lambda j: (len(j), j != "321", j))
    jt = np.array([join_table(N, j) for j in names], np.int32)
    cost = np.array([5 * (len(j) - 3) for j in names], np.int32)
    assert min(rows) >= 2, "a row of one 1-cycle bars its own 2-cycle: the first test here does not know that"
    out = np.zeros((room, 3 + 2 * mmax), np.int16)
    hist = np.zeros((mmax + 1, 200 // step, 2), np.int64)
    n, nodes, over = _run(k, np.arange(len(names), dtype=np.int32), np.array(sorted(rows, reverse=True), np.int32),
                          mmax, vmin, step, jt, cost, cyc, w1i, w2, through, order, act, part, nparts, keep_all, out,
                          hist)
    assert not over, "more closed chains than room"
    found = []
    for i in range(n):
        m = int(out[i, 0])
        pairs = [(names[int(out[i, 3 + 2 * a])], int(out[i, 4 + 2 * a])) for a in range(m)]
        unit, text, beyond = texts(pairs, k)
        found.append((unit, text, k * int(out[i, 1]) + 5 * beyond, k * m, k * int(out[i, 1]), bool(out[i, 2])))
    counts = {(k * int(m), k * step * int(v)): [int(hist[m, v, 0]), int(hist[m, v, 1])]
              for m, v in zip(*np.nonzero(hist[:, :, 0]))}
    return found, counts, nodes


if __name__ == "__main__":
    k, mmax, vmin = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    joins, rows, out = sys.argv[4].split(","), [int(c) for c in sys.argv[5]], sys.argv[6]
    rest = sys.argv[7:]
    keep_all, step = "all" in rest, 1 if "any" in rest else 5
    rest = [a for a in rest if a not in ("all", "any")]
    part, nparts = (int(rest[0]), int(rest[1])) if rest else (0, 1)
    t0 = time.time()
    found, hist, nodes = grow(k, mmax, vmin, joins, rows, part, nparts, keep_all, step=step)
    with open(out, "w") as fh:
        for unit, text, value, nrows, ring_value, good in found:
            fh.write(json.dumps({"unit": unit, "k": k, "route": text, "rows": nrows, "value": value,
                                 "chain_value": ring_value, "first_test": good}) + "\n")
    with open(out + ".counts.json", "w") as fh:
        json.dump({"k": k, "mmax": mmax, "vmin": vmin, "joins": joins, "rows": rows, "part": part, "nparts": nparts,
                   "nodes": nodes, "seconds": round(time.time() - t0, 1),
                   "counts": [[r, v, a, b] for (r, v), (a, b) in sorted(hist.items())]}, fh)
    print(f"part {part} of {nparts}: {nodes} nodes, {sum(a for a, b in hist.values())} closed chains, "
          f"{sum(b for a, b in hist.values())} pass the first test, {time.time() - t0:.0f} s", flush=True)
