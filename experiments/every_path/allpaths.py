"""Every main path of a given make, with no symmetry asked for (compiled).

A main path is grown row by row from a fixed permutation: a row of 6, 4 or 3 consecutive 1-cycles of one 2-cycle
(ROWS), then a join (JOINS), then the next row.  It is kept if no 1-cycle is met twice.  Its value is the number of
its 1-cycles less 5 for every row and for every letter of a join beyond three; a main path of value 15 with a
finish gives a string of 5,905 letters, one of value 20 a string of 5,904.

The search is cut where even the best continuation cannot reach VMIN.  The bound: a path of m more rows adds at
most gain[m], the largest value of any main path of this make with at most m rows.  (The rows after a join are a
main path of their own, and the join in front of them costs 0 or more.)  `gains` works these numbers out exactly
with the same search, helped by gain[a + b] <= gain[a] + gain[b].

A main path is written only if it passes the first test: every 1-cycle off it lies in a whole 2-cycle that has at
most one 1-cycle on it.  Every main path comes out in both directions, as its text and as the mirror image of
its text; `collect.py` keeps one of the two.

    python experiments/every_path/allpaths.py MMAX VMIN JOINS ROWS OUT.jsonl [PART NPARTS] [all]

MMAX the most rows, VMIN the least value (15 -> 5,905), JOINS e.g. 321,4321 (or all3, all4 as in
experiments/powers/powers.py), ROWS e.g. 643.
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
sys.path.insert(0, str(ROOT / "experiments" / "powers"))

from lister import loop_tables  # noqa: E402
from powers import join_codes, tag  # noqa: E402
from superperm.routes import join_table  # noqa: E402

N = 7
SPLIT = 8
WIDE = 64                                              # values VMIN .. VMIN + WIDE - 1 are counted


@njit(cache=True)
def _run(joins, rows, mmax, vmin, gain, any_value, stop_first, jt, cost, cyc, w1i, w2, through, part, nparts,
         keep_all, out, hist, split_at=SPLIT):
    """Depth-first over the main paths.
    out[i] = rows, value, passes, then row, (join, row), ...; hist[rows, value - vmin] = (main paths, pass the
    first test).  Returns (written, nodes, overflow, found)."""
    nj, nr = len(joins), len(rows)
    nc, nq = through.shape[0], int(through.max()) + 1
    seen = np.zeros(nc, np.uint8)
    hits = np.zeros(nq, np.int32)
    xs = np.zeros(mmax + 1, np.int32)
    vs = np.zeros(mmax + 1, np.int32)
    ps = np.zeros(mmax + 1, np.int32)
    ji = np.zeros(mmax + 1, np.int32)
    di = np.zeros(mmax + 1, np.int32)
    nl = np.zeros(mmax + 1, np.int32)
    laid = np.zeros((mmax + 1, 6), np.int32)
    jsel = np.zeros(mmax + 1, np.int32)
    dsel = np.zeros(mmax + 1, np.int32)
    depth, n, nodes, split, over, found = 0, 0, 0, 0, False, 0
    xs[0], vs[0], ps[0], ji[0], di[0] = 0, 0, 0, 0, -1
    while depth >= 0:
        for i in range(nl[depth]):                     # take the row of this level back
            seen[laid[depth, i]] = 0
        nl[depth] = 0
        di[depth] += 1
        if di[depth] == nr:
            di[depth] = 0
            ji[depth] += 1
        if ji[depth] >= (1 if depth == 0 else nj):
            depth -= 1
            continue
        j, d = joins[ji[depth]], rows[di[depth]]
        left = mmax - depth - 1
        vv = vs[depth] + d - 5 - (0 if depth == 0 else cost[j])
        if vv + gain[left] < vmin:
            continue
        ee, ok, xx = (0 if depth == 0 else jt[j, xs[depth]]), True, 0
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
        pp = ps[depth] + d
        if depth == split_at - 1:
            split += 1
            if split % nparts != part:
                continue
        if depth >= split_at - 1 or part == 0:
            nodes += 1
            m = depth + 1
            if vv >= vmin and (any_value or (720 - pp) % 5 == 0):
                found += 1
                if stop_first:
                    return n, nodes, over, found
                for c in range(nc):
                    if seen[c]:
                        for i in range(through.shape[1]):
                            hits[through[c, i]] += 1
                good = True
                for c in range(nc):
                    if not seen[c]:
                        alive = False
                        for i in range(through.shape[1]):
                            if hits[through[c, i]] <= 1:
                                alive = True
                                break
                        if not alive:
                            good = False
                            break
                hits[:] = 0
                if vv - vmin < hist.shape[1]:
                    hist[m, vv - vmin, 0] += 1
                    hist[m, vv - vmin, 1] += good
                if (good or keep_all) and out.shape[0]:
                    if n < out.shape[0]:
                        out[n, 0], out[n, 1], out[n, 2] = m, vv, good
                        for i in range(m):
                            out[n, 3 + 2 * i], out[n, 4 + 2 * i] = jsel[i], dsel[i]
                        n += 1
                    else:
                        over = True
        if left:
            depth += 1
            xs[depth], vs[depth], ps[depth], ji[depth], di[depth], nl[depth] = xx, vv, pp, 0, -1, 0
    return n, nodes, over, found


def tables(joins):
    cyc, w1i, w2, through = loop_tables()
    names = sorted(set(joins), key=lambda j: (len(j), j != "321", j))
    idx = {j: i for i, j in enumerate(names)}
    jt = np.array([join_table(N, j) for j in names], np.int32)
    cost = np.array([5 * (len(j) - 3) for j in names], np.int32)
    return names, np.array([idx[j] for j in joins], np.int32), jt, cost, cyc, w1i, w2, through


def gains(joins, rows, mmax, exact_to=None, known=None):
    """gain[m] for m = 0 .. mmax: an upper bound for the value of a main path with at most m rows; exact up to
    `exact_to` rows (all of them if None)."""
    exact_to = mmax if exact_to is None else exact_to
    names, ji, jt, cost, cyc, w1i, w2, through = tables(joins)
    rw = np.array(sorted(rows, reverse=True), np.int32)
    gain = [0] + list(known or [])[1:]
    none = np.zeros((0, 3), np.int16)
    hist = np.zeros((mmax + 2, WIDE, 2), np.int64)
    for k in range(len(gain), mmax + 1):
        top = min(gain[a] + gain[k - a] for a in range(1, k)) if k > 1 else max(rows) - 5
        if k <= exact_to:
            v = top
            while v > gain[k - 1]:
                g = np.array(gain + [top], np.int32)
                if _run(ji, rw, k, v, g, True, True, jt, cost, cyc, w1i, w2, through, 0, 1, False, none, hist)[3]:
                    break
                v -= 1
            top = v
        gain.append(max(top, gain[k - 1]))
    return gain


def grow(mmax, vmin, joins, rows, part=0, nparts=1, keep_all=False, room=2_000_000, gain=None, count_only=False,
         any_value=False, split_at=SPLIT):
    """[(main path text, value, rows, passes)], histogram {(rows, value): [listed, passing]}, nodes.
    Only values that a finish can use (multiples of 5) are listed, unless any_value."""
    assert min(rows) >= 2, "a row of one 1-cycle bars its own 2-cycle: the first test here does not know that"
    names, ji, jt, cost, cyc, w1i, w2, through = tables(joins)
    gain = gain or gains(joins, rows, mmax)
    out = np.zeros((0 if count_only else room, 3 + 2 * mmax), np.int16)
    hist = np.zeros((mmax + 1, WIDE, 2), np.int64)
    n, nodes, over, _ = _run(ji, np.array(sorted(rows, reverse=True), np.int32), mmax, vmin,
                             np.array(gain, np.int32), any_value, False, jt, cost, cyc, w1i, w2, through, part, nparts,
                             keep_all, out, hist, split_at)
    assert not over, "more main paths than room"
    found = []
    for i in range(n):
        m = int(out[i, 0])
        text = "".join((tag(names[int(out[i, 3 + 2 * a])]) if a else "") + str(int(out[i, 4 + 2 * a]))
                       for a in range(m))
        found.append((text, int(out[i, 1]), m, bool(out[i, 2])))
    counts = {(int(m), vmin + int(v)): [int(hist[m, v, 0]), int(hist[m, v, 1])]
              for m, v in zip(*np.nonzero(hist[:, :, 0]))}
    return found, counts, nodes


if __name__ == "__main__":
    mmax, vmin = int(sys.argv[1]), int(sys.argv[2])
    joins, rows, out = join_codes(sys.argv[3]), [int(c) for c in sys.argv[4]], sys.argv[5]
    rest = sys.argv[6:]
    keep_all = "all" in rest
    rest = [a for a in rest if a != "all"]
    part, nparts = (int(rest[0]), int(rest[1])) if rest else (0, 1)
    t0 = time.time()
    gain = gains(joins, rows, mmax)
    found, hist, nodes = grow(mmax, vmin, joins, rows, part, nparts, keep_all, gain=gain)
    with open(out, "w") as fh:
        for text, value, nrows, good in found:
            fh.write(json.dumps({"route": text, "rows": nrows, "value": value, "first_test": good}) + "\n")
    with open(out + ".counts.json", "w") as fh:
        json.dump({"mmax": mmax, "vmin": vmin, "joins": joins, "rows": rows, "part": part, "nparts": nparts,
                   "nodes": int(nodes), "seconds": round(time.time() - t0, 1), "gain": gain,
                   "counts": [[m, v, a, b] for (m, v), (a, b) in sorted(hist.items())]}, fh)
    print(f"part {part} of {nparts}: {nodes} nodes, {sum(a for a, _ in hist.values())} listed, "
          f"{sum(b for _, b in hist.values())} pass the first test, {time.time() - t0:.0f} s", flush=True)
