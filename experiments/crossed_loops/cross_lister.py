"""Every main path that a loop crossed three times could complete (issue 117; compiled).

    python experiments/crossed_loops/cross_lister.py MMAX VMIN JOINS ROWS OUT.jsonl [PART NPARTS] [wider]
                                                     [stranded=N]

The main paths are those of `experiments/every_path/allpaths.py` (rows ROWS, joins JOINS, at most MMAX rows, value
VMIN or more, the same cut by the largest value that m more rows can add), but only those whose number of 1-cycles
fits a finish with one loop crossed three times (value 2 above a multiple of 5), and without the first test on the
bare path.  A main path is kept when at most three 1-cycles off the path are stranded (no whole 2-cycle through
them with at most one 1-cycle on the path) and one 2-cycle with exactly three 1-cycles on the path (`wider`: at
most three) holds all the stranded ones.  With `stranded=N` (N above 3, for two interleaved loops, which bring
eight 1-cycles) every main path with at most N stranded 1-cycles is kept.  OUT: route, rows, value, stranded;
OUT.counts.json: by rows and value the main paths of the right value, those kept, and those with 0, 1, 2, 3 and
more (up to N) stranded 1-cycles.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

HERE = Path(__file__).resolve().parent
for p in (HERE.parents[1], HERE.parent / "every_path", HERE.parent / "long_palindromes", HERE.parent / "powers"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import allpaths                                               # noqa: E402
from powers import join_codes, tag                            # noqa: E402
from superperm.kernel import tables as ktables                # noqa: E402

SPLIT = 8


@njit(cache=True)
def _run3(joins, rows, mmax, vmin, gain, jt, cost, cyc, w1i, w2, through, members, part, nparts, out, hist, wider,
          smax):
    nj, nr = len(joins), len(rows)
    nc, nq = through.shape[0], members.shape[0]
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
    S = np.zeros(smax + 1, np.int32)
    depth, n, nodes, split, over = 0, 0, 0, 0, False
    xs[0], vs[0], ps[0], ji[0], di[0] = 0, 0, 0, 0, -1
    while depth >= 0:
        for i in range(nl[depth]):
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
        if depth == SPLIT - 1:
            split += 1
            if split % nparts != part:
                continue
        if depth >= SPLIT - 1 or part == 0:
            nodes += 1
            m = depth + 1
            if vv >= vmin and (720 - pp - 3) % 5 == 0:
                for c in range(nc):
                    if seen[c]:
                        for i in range(through.shape[1]):
                            hits[through[c, i]] += 1
                ns = 0
                for c in range(nc):
                    if not seen[c]:
                        alive = False
                        for i in range(through.shape[1]):
                            if hits[through[c, i]] <= 1:
                                alive = True
                                break
                        if not alive:
                            if ns <= smax:
                                S[ns] = c
                            ns += 1
                            if ns > smax:
                                break
                good = False
                if smax > 3:
                    good = ns <= smax
                elif ns <= 3:
                    if ns == 0:
                        for q in range(nq):
                            if hits[q] == 3 or (wider and hits[q] < 3):
                                good = True
                                break
                    else:
                        for i in range(through.shape[1]):
                            q = through[S[0], i]
                            if hits[q] > 3 or (hits[q] < 3 and not wider):
                                continue
                            allin = True
                            for a in range(1, ns):
                                inq = False
                                for b in range(6):
                                    if members[q, b] == S[a]:
                                        inq = True
                                if not inq:
                                    allin = False
                            if allin:
                                good = True
                                break
                hits[:] = 0
                if vv - vmin < hist.shape[1]:
                    hist[m, vv - vmin, 0] += 1
                    hist[m, vv - vmin, 1] += good
                    if ns <= 3:
                        hist[m, vv - vmin, 2 + ns] += 1
                    elif ns <= smax:
                        hist[m, vv - vmin, 6] += 1
                if good and out.shape[0]:
                    if n < out.shape[0]:
                        out[n, 0], out[n, 1], out[n, 2] = m, vv, ns
                        for i in range(m):
                            out[n, 3 + 2 * i], out[n, 4 + 2 * i] = jsel[i], dsel[i]
                        n += 1
                    else:
                        over = True
        if left:
            depth += 1
            xs[depth], vs[depth], ps[depth], ji[depth], di[depth], nl[depth] = xx, vv, pp, 0, -1, 0
    return n, nodes, over


def grow(mmax, vmin, joins, rows, part=0, nparts=1, room=2_000_000, gain=None, wider=False, stranded=3):
    """-> ([(text, value, rows, stranded)], {(rows, value): [listed, kept, stranded 0, 1, 2, 3, 4 and more]},
    nodes, gain).  stranded above 3: every main path with at most that many stranded 1-cycles is kept."""
    names, ji, jt, cost, cyc, w1i, w2, through = allpaths.tables(joins)
    gain = gain or allpaths.gains(joins, rows, mmax)
    members = ktables(7).tc_cycles.astype(np.int32)
    out = np.zeros((room, 3 + 2 * mmax), np.int16)
    hist = np.zeros((mmax + 1, 64, 7), np.int64)
    n, nodes, over = _run3(ji, np.array(sorted(rows, reverse=True), np.int32), mmax, vmin, np.array(gain, np.int32),
                           jt, cost, cyc, w1i, w2, through, members, part, nparts, out, hist, wider, stranded)
    assert not over, "more main paths than room"
    found = []
    for i in range(n):
        m = int(out[i, 0])
        text = "".join((tag(names[int(out[i, 3 + 2 * a])]) if a else "") + str(int(out[i, 4 + 2 * a]))
                       for a in range(m))
        found.append((text, int(out[i, 1]), m, int(out[i, 2])))
    counts = {(int(m), vmin + int(v)): [int(x) for x in hist[m, v]] for m, v in zip(*np.nonzero(hist[:, :, 0]))}
    return found, counts, nodes, gain


if __name__ == "__main__":
    mmax, vmin = int(sys.argv[1]), int(sys.argv[2])
    joins, rows, outp = join_codes(sys.argv[3]), [int(c) for c in sys.argv[4]], sys.argv[5]
    rest = [a for a in sys.argv[6:] if a != "wider" and "=" not in a]
    smax = max([int(a.split("=")[1]) for a in sys.argv[6:] if a.startswith("stranded=")] + [3])
    part, nparts = (int(rest[0]), int(rest[1])) if len(rest) > 1 else (0, 1)
    t0 = time.time()
    found, hist, nodes, gain = grow(mmax, vmin, joins, rows, part, nparts, wider="wider" in sys.argv[6:],
                                    stranded=smax)
    with open(outp, "w") as fh:
        for text, value, nrows, ns in found:
            fh.write(json.dumps({"route": text, "rows": nrows, "value": value, "stranded": ns}) + "\n")
    json.dump({"mmax": mmax, "vmin": vmin, "joins": joins, "rows": rows, "part": part, "nparts": nparts,
               "wider": "wider" in sys.argv[6:], "stranded": smax,
               "nodes": int(nodes), "seconds": round(time.time() - t0, 1), "gain": gain,
               "counts (rows, value, listed, kept, stranded 0, 1, 2, 3, 4 to the limit)":
                   [[m, v, *a] for (m, v), a in sorted(hist.items())]},
              open(outp + ".counts.json", "w"))
    print(f"part {part} of {nparts}: {nodes} nodes, {sum(a[0] for a in hist.values())} of the right value, "
          f"{sum(a[1] for a in hist.values())} kept, {time.time() - t0:.0f} s", flush=True)
