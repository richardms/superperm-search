"""Every main path that walks one unit of rows R times in a row (compiled).

A unit of M rows is walked from a fixed permutation.  After it comes a join (a connector) and the same unit again,
from wherever the connector leads: the same rows and joins, on other 1-cycles.  With R = 2 the text of the main
path is a square, UJU; the R - 1 connectors may all differ.  The main path is kept if the R copies never meet a
1-cycle twice.  Nothing here asks for a symmetry: a closed chain with a turn, cut open at the end of its unit, is
the special case in which every connector is the same join and the renaming from one copy to the next has order R
(`experiments/long_rings`).

The value is R times the value of the unit (its 1-cycles less 5 for every row and for every letter of an inner
join beyond three) less 5 for every letter of a connector beyond three.  A main path is written only if it passes
the first test: every 1-cycle off it lies in a whole 2-cycle that has at most one 1-cycle on it.

    python experiments/powers/powers.py R MMAX VMIN JOINS ROWS CONNECTORS OUT.jsonl [PART NPARTS] [all]

R copies, units of at most MMAX rows, VMIN the least value of the main path (15 -> 5,905), JOINS the joins inside
the unit, ROWS e.g. 643, CONNECTORS the joins between copies (e.g. 321,4321 or all3 or all4 or all3,4321).
"""
from __future__ import annotations

import itertools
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
SPLIT = 8
THREE = ["321", "312", "231", "132", "213"]


def join_codes(spec: str) -> list[str]:
    """321,4321 or all3 (the five joins of three letters) or all4 (those and the 23 of four), also mixed"""
    out = []
    for word in spec.split(","):
        more = [word]
        if word in ("all3", "all4"):
            more = list(THREE)
        if word == "all4":
            more += ["".join(c) for c in itertools.permutations("1234") if "".join(c) != "1234"]
        out += [j for j in more if j not in out]
    return out


def renamings():
    """act[x, c]: where the renaming that takes permutation 0 to permutation x takes the 1-cycle c;
    comp[x, y]: where it takes the permutation y."""
    perms, place, index = _perm(N)
    lo = int(perms.min())
    cyc = loop_tables()[0]
    P = len(perms)
    act = np.zeros((P, int(cyc.max()) + 1), np.int16)
    comp = np.zeros((P, P), np.int16)
    for x in range(P):
        p = np.zeros(N + lo, np.int64)
        p[perms[0]] = perms[x]
        comp[x] = index[p[perms] @ place]
        act[x, cyc] = cyc[comp[x]]
    return act, comp


@njit(cache=True)
def _run(r, joins, rows, conn, mmax, vmin, jt, cost, cyc, w1i, w2, through, act, comp, part, nparts, keep_all,
         out, hist):
    """Depth-first over the units; for each unit, depth-first over the connectors.
    out[i] = rows of the unit, value of the main path, passes, the R - 1 connectors, then row, (join, row), ...
    hist[rows of the unit, value / 5] = (main paths, pass the first test).  Returns (written, nodes, overflow)."""
    nj, nr, ncn = len(joins), len(rows), len(conn)
    nc, nq = through.shape[0], int(through.max()) + 1
    seen = np.zeros(nc, np.uint8)                      # the unit
    used = np.zeros(nc, np.uint8)                      # its later copies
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
    csel = np.zeros(r + 1, np.int32)                   # the connector into copy t
    cent = np.zeros(r + 1, np.int32)                   # the permutation copy t is entered at
    cop = np.zeros(r + 1, np.uint8)                    # is copy t laid?
    cmin = cost[conn[0]]
    for i in range(ncn):
        cmin = min(cmin, cost[conn[i]])
    depth, n, nodes, split, over = 0, 0, 0, 0, False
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
        if r * (vv + left) - (r - 1) * cmin < vmin:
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
            if r * vv - (r - 1) * cmin >= vmin and (720 - r * pp) % 5 == 0 and r * pp <= 720:
                # Copy t is entered at the permutation cent[t]; the renaming that takes permutation 0 there takes
                # the unit to the copy.  Depth-first over the connectors.
                t, spent = 1, 0
                cent[0], csel[1], cop[1] = 0, -1, 0
                while t >= 1:
                    if cop[t]:                         # take copy t back
                        spent -= cost[conn[csel[t]]]
                        for a in range(m):
                            for i in range(nl[a]):
                                used[act[cent[t], laid[a, i]]] = 0
                        cop[t] = 0
                    csel[t] += 1
                    if csel[t] >= ncn:
                        t -= 1
                        continue
                    cj = conn[csel[t]]
                    if r * vv - spent - cost[cj] - (r - 1 - t) * cmin < vmin:
                        continue
                    e = jt[cj, comp[cent[t - 1], xx]]
                    clash = False
                    for a in range(m):
                        for i in range(nl[a]):
                            c = act[e, laid[a, i]]
                            if seen[c] or used[c]:
                                clash = True
                                break
                        if clash:
                            break
                    if clash:
                        continue
                    cent[t] = e
                    spent += cost[cj]
                    for a in range(m):
                        for i in range(nl[a]):
                            used[act[e, laid[a, i]]] = 1
                    cop[t] = 1
                    if t < r - 1:
                        t += 1
                        csel[t], cop[t] = -1, 0
                        continue
                    total = r * vv - spent             # all R copies are laid
                    for c in range(nc):
                        if seen[c] or used[c]:
                            for i in range(through.shape[1]):
                                hits[through[c, i]] += 1
                    good = True
                    for c in range(nc):
                        if not (seen[c] or used[c]):
                            alive = False
                            for i in range(through.shape[1]):
                                if hits[through[c, i]] <= 1:
                                    alive = True
                                    break
                            if not alive:
                                good = False
                                break
                    hits[:] = 0
                    hist[m, total // 5, 0] += 1
                    hist[m, total // 5, 1] += good
                    if good or keep_all:
                        if n < out.shape[0]:
                            out[n, 0], out[n, 1], out[n, 2] = m, total, good
                            for i in range(1, r):
                                out[n, 2 + i] = conn[csel[i]]
                            for i in range(m):
                                out[n, 2 + r + 2 * i], out[n, 3 + r + 2 * i] = jsel[i], dsel[i]
                            n += 1
                        else:
                            over = True
        if left:
            depth += 1
            xs[depth], vs[depth], ps[depth], ji[depth], di[depth], nl[depth] = xx, vv, pp, 0, -1, 0
    return n, nodes, over


def tag(j):
    return "" if j == "321" else "[" + j + "]"


def grow(r, mmax, vmin, joins, rows, connectors, part=0, nparts=1, keep_all=False, room=4_000_000):
    """[(unit text, connectors, main path text, value, rows, passes)], histogram {(rows, value): [listed,
    passing]}, nodes."""
    cyc, w1i, w2, through = loop_tables()
    act, comp = renamings()
    names = sorted(set(joins) | set(connectors), key=lambda j: (len(j), j != "321", j))
    idx = {j: i for i, j in enumerate(names)}
    jt = np.array([join_table(N, j) for j in names], np.int32)
    cost = np.array([5 * (len(j) - 3) for j in names], np.int32)
    assert min(rows) >= 2, "a row of one 1-cycle bars its own 2-cycle: the first test here does not know that"
    out = np.zeros((room, 3 + r + 2 * mmax), np.int16)
    hist = np.zeros((mmax + 1, 60, 2), np.int64)
    n, nodes, over = _run(r, np.array([idx[j] for j in joins], np.int32),
                          np.array(sorted(rows, reverse=True), np.int32),
                          np.array([idx[j] for j in connectors], np.int32), mmax, vmin, jt, cost, cyc, w1i, w2,
                          through, act, comp, part, nparts, keep_all, out, hist)
    assert not over, "more main paths than room"
    found = []
    for i in range(n):
        m = int(out[i, 0])
        con = [names[int(out[i, 2 + t])] for t in range(1, r)]
        unit = "".join((tag(names[int(out[i, 2 + r + 2 * a])]) if a else "") + str(int(out[i, 3 + r + 2 * a]))
                       for a in range(m))
        text = unit + "".join(tag(c) + unit for c in con)
        found.append((unit, con, text, int(out[i, 1]), r * m, bool(out[i, 2])))
    counts = {(r * int(m), 5 * int(v)): [int(hist[m, v, 0]), int(hist[m, v, 1])]
              for m, v in zip(*np.nonzero(hist[:, :, 0]))}
    return found, counts, nodes


if __name__ == "__main__":
    r, mmax, vmin = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    joins, rows, connectors, out = join_codes(sys.argv[4]), [int(c) for c in sys.argv[5]], join_codes(sys.argv[6]), \
        sys.argv[7]
    rest = sys.argv[8:]
    keep_all = "all" in rest
    rest = [a for a in rest if a != "all"]
    part, nparts = (int(rest[0]), int(rest[1])) if rest else (0, 1)
    t0 = time.time()
    found, hist, nodes = grow(r, mmax, vmin, joins, rows, connectors, part, nparts, keep_all)
    with open(out, "w") as fh:
        for unit, con, text, value, nrows, good in found:
            fh.write(json.dumps({"unit": unit, "copies": r, "connectors": con, "route": text, "rows": nrows,
                                 "value": value, "first_test": good}) + "\n")
    with open(out + ".counts.json", "w") as fh:
        json.dump({"copies": r, "mmax": mmax, "vmin": vmin, "joins": joins, "rows": rows, "connectors": connectors,
                   "part": part, "nparts": nparts, "nodes": nodes, "seconds": round(time.time() - t0, 1),
                   "counts": [[a, v, x, y] for (a, v), (x, y) in sorted(hist.items())]}, fh)
    print(f"part {part} of {nparts}: {nodes} nodes, {sum(a for a, b in hist.values())} main paths, "
          f"{sum(b for a, b in hist.values())} pass the first test, {time.time() - t0:.0f} s", flush=True)
