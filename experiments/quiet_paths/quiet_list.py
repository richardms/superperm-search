"""Every main path in which some symbol never stands in front (compiled), as the known main paths of 5,905 are built.

A symbol stands in front where the main path takes a 2-letter step away from a permutation that starts with it
(it hops along that row), or where a join leaves a permutation that has it first or second.  In each of the 91
known main paths of 5,905 one symbol never stands in front, and it is the symbol that never hops in the strings
(issue #72, `experiments/never_hop/blocked.py`, field `front` of `shape`).  This lister is `allpaths.py` of
issue #109 with that one condition added: a branch is left as soon as every symbol has stood in front.  The
bound is the same kind, taken over this class: gain[m] is the largest value of a main path of at most m rows
in which some symbol never stands in front (the rows after a join are such a main path for the same symbol).

A main path is written if it passes the first test (every 1-cycle off it lies in a whole 2-cycle with at most
one 1-cycle on it); its field `quiet` lists the symbols, counted from 1 as in `blocked.shape`, that never stand
in front.  Every main path comes out in both reading directions, as in allpaths.py.

    python experiments/quiet_paths/quiet_list.py MMAX VMIN JOINS ROWS OUT.jsonl [PART NPARTS [SPLIT]]

JOINS e.g. all3,4321 (the record's main paths use 321, 312, 213, 132 and [4321]), ROWS e.g. 6543.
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
for sub in ("experiments/every_path", "experiments/powers", ""):
    sys.path.insert(0, str(ROOT / sub))

import allpaths  # noqa: E402
from powers import join_codes, tag  # noqa: E402
from superperm.perms import all_perms  # noqa: E402

N = 7
FULL = (1 << N) - 1
SPLIT = 10
WIDE = allpaths.WIDE


@njit(cache=True)
def _run(joins, rows, mmax, vmin, gain, any_value, stop_first, quiet, jt, cost, cyc, w1i, w2, through, first,
         second, part, nparts, out, hist, split_at):
    """Depth-first over the main paths in which some symbol never stands in front (all main paths if not quiet).
    out[i] = rows, value, passes, symbols in front (bit mask), then row, (join, row), ...; hist[rows, value - vmin]
    = (main paths, pass the first test).  Returns (written, nodes, overflow, found)."""
    nj, nr = len(joins), len(rows)
    nc, nq = through.shape[0], int(through.max()) + 1
    seen = np.zeros(nc, np.uint8)
    hits = np.zeros(nq, np.int32)
    xs = np.zeros(mmax + 1, np.int32)
    vs = np.zeros(mmax + 1, np.int32)
    ps = np.zeros(mmax + 1, np.int32)
    mk = np.zeros(mmax + 1, np.int32)
    ji = np.zeros(mmax + 1, np.int32)
    di = np.zeros(mmax + 1, np.int32)
    nl = np.zeros(mmax + 1, np.int32)
    laid = np.zeros((mmax + 1, 6), np.int32)
    jsel = np.zeros(mmax + 1, np.int32)
    dsel = np.zeros(mmax + 1, np.int32)
    depth, n, nodes, split, over, found = 0, 0, 0, 0, False, 0
    xs[0], vs[0], ps[0], mk[0], ji[0], di[0] = 0, 0, 0, 0, 0, -1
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
        mm = mk[depth]
        if depth > 0:                                  # the join leaves the last permutation of the row before
            mm |= (1 << first[xs[depth]]) | (1 << second[xs[depth]])
            if quiet and mm == FULL:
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
                mm |= 1 << first[xx]                   # a 2-letter step: its first symbol hops
                ee = w2[xx]
        if not ok or (quiet and mm == FULL):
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
                if good and out.shape[0]:
                    if n < out.shape[0]:
                        out[n, 0], out[n, 1], out[n, 2], out[n, 3] = m, vv, good, mm
                        for i in range(m):
                            out[n, 4 + 2 * i], out[n, 5 + 2 * i] = jsel[i], dsel[i]
                        n += 1
                    else:
                        over = True
        if left:
            depth += 1
            xs[depth], vs[depth], ps[depth], mk[depth], ji[depth], di[depth], nl[depth] = xx, vv, pp, mm, 0, -1, 0
    return n, nodes, over, found


def symbol_tables():
    P = all_perms(N)
    P = P - P.min()
    return np.ascontiguousarray(P[:, 0], np.int32), np.ascontiguousarray(P[:, 1], np.int32)


def gains(joins, rows, mmax, quiet=True):
    """gain[m], m = 0 .. mmax: the largest value of a main path of at most m rows (in which some symbol never
    stands in front, if quiet), exactly, by the same search."""
    names, ji, jt, cost, cyc, w1i, w2, through = allpaths.tables(joins)
    first, second = symbol_tables()
    rw = np.array(sorted(rows, reverse=True), np.int32)
    gain = [0]
    none = np.zeros((0, 4), np.int16)
    hist = np.zeros((mmax + 2, WIDE, 2), np.int64)
    for k in range(1, mmax + 1):
        top = min(gain[a] + gain[k - a] for a in range(1, k)) if k > 1 else max(rows) - 5
        v = top
        while v > gain[k - 1]:
            g = np.array(gain + [top], np.int32)
            if _run(ji, rw, k, v, g, True, True, quiet, jt, cost, cyc, w1i, w2, through, first, second, 0, 1, none,
                    hist, SPLIT)[3]:
                break
            v -= 1
        gain.append(max(v, gain[k - 1]))
    return gain


def grow(mmax, vmin, joins, rows, part=0, nparts=1, room=2_000_000, gain=None, quiet=True, count_only=False,
         split_at=SPLIT):
    """[(main path text, value, rows, quiet symbols)] of the passers, histogram {(rows, value): [listed,
    passing]}, nodes.  Only values that a finish can use (multiples of 5)."""
    assert min(rows) >= 2, "a row of one 1-cycle bars its own 2-cycle: the first test here does not know that"
    names, ji, jt, cost, cyc, w1i, w2, through = allpaths.tables(joins)
    first, second = symbol_tables()
    gain = gain or gains(joins, rows, mmax, quiet)
    out = np.zeros((0 if count_only else room, 4 + 2 * mmax), np.int16)
    hist = np.zeros((mmax + 1, WIDE, 2), np.int64)
    n, nodes, over, _ = _run(ji, np.array(sorted(rows, reverse=True), np.int32), mmax, vmin,
                             np.array(gain, np.int32), False, False, quiet, jt, cost, cyc, w1i, w2, through, first,
                             second, part, nparts, out, hist, split_at)
    assert not over, "more main paths than room"
    found = []
    for i in range(n):
        m = int(out[i, 0])
        text = "".join((tag(names[int(out[i, 4 + 2 * a])]) if a else "") + str(int(out[i, 5 + 2 * a]))
                       for a in range(m))
        front = int(out[i, 3])
        found.append((text, int(out[i, 1]), m, [z + 1 for z in range(N) if not front >> z & 1]))
    counts = {(int(m), vmin + int(v)): [int(hist[m, v, 0]), int(hist[m, v, 1])]
              for m, v in zip(*np.nonzero(hist[:, :, 0]))}
    return found, counts, nodes


if __name__ == "__main__":
    mmax, vmin = int(sys.argv[1]), int(sys.argv[2])
    joins, rows, out = join_codes(sys.argv[3]), [int(c) for c in sys.argv[4]], sys.argv[5]
    part, nparts = (int(sys.argv[6]), int(sys.argv[7])) if len(sys.argv) > 7 else (0, 1)
    split = int(sys.argv[8]) if len(sys.argv) > 8 else SPLIT
    t0 = time.time()
    gain = gains(joins, rows, mmax)
    found, hist, nodes = grow(mmax, vmin, joins, rows, part, nparts, gain=gain, split_at=split)
    with open(out, "w") as fh:
        for text, value, nrows, q in found:
            fh.write(json.dumps({"route": text, "rows": nrows, "value": value, "quiet": q}) + "\n")
    with open(out + ".counts.json", "w") as fh:
        json.dump({"mmax": mmax, "vmin": vmin, "joins": joins, "rows": rows, "part": part, "nparts": nparts,
                   "split": split, "nodes": int(nodes), "seconds": round(time.time() - t0, 1), "gain": gain,
                   "counts": [[m, v, a, b] for (m, v), (a, b) in sorted(hist.items())]}, fh)
    print(f"part {part} of {nparts}: {nodes} nodes, {sum(a for a, _ in hist.values())} listed, "
          f"{sum(b for _, b in hist.values())} pass the first test, {time.time() - t0:.0f} s", flush=True)
