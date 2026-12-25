"""Main paths that share all but one stretch with a given main path (compiled).

    python experiments/mixed_finish/neighbours.py PATHS.jsonl OUT.jsonl VMIN OLD NEW [PART NPARTS] [all] [--record]

Up to OLD consecutive rows of a given main path are taken out, anywhere, its ends included, and any other rows (6, 5,
4, 3) with any joins of three letters or [4321] are put in their place, up to NEW rows, such that the rest of the main
path stays where it is, no 1-cycle is walked twice and the whole has value VMIN or more.  At an end the new stretch
has no second end to meet.  PATHS: lines with route.

With --record only rows of 6, 4 and 3 and joins 321 and [4321] are tried for the replacement. The unchanged
part of the given path can still include other rows such as a central 2. Keep outputs from different settings
separate and check rows and joins in OUT.counts.json before combining parts.

OUT: one line for every different text (a text and its mirror image count once) that passes the first test (every
1-cycle off the path lies in a loop that meets the path at most once; mixed_run.py says why this is also the first
test with whole 3-cycles) and every number b of whole 3-cycles that would make it a string of 5,905 or 5,904 letters:
route, value, rows, count (b), and the given main path and the first row that was taken out (`source`, `at`).  With
`all` the texts that fail are written too, with first_test false.  OUT.counts.json: for every (rows, value) the
different texts listed and passing.  The given main paths in this part are left out.

Why values that are no multiples of 5 count: a whole 3-cycle hung on the path costs 1 (mixed.py), so a main path of
value 16 with one 3-cycle is a string of 5,905 like one of value 15 with loops alone.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from superperm.kernel import tables  # noqa: E402
from superperm.routes import join_table, lay, mirror, parse, unparse  # noqa: E402

JOINS = ["321", "213", "132", "312", "231", "4321"]
ROWS = [6, 5, 4, 3]
LEVEL = 15


@njit(cache=True)
def _best(i, nrows, old, new, value, row_of, entry_at, cut_value, ends_only, jt, cost, rows, row_cycles, row_exit,
          best):
    """best[r, x]: no stretch that goes on from the exit x with at most r more rows gives the whole a higher value
    (1-cycles that the stretch itself has used are not looked at)."""
    nj, nd, np_ = len(jt), len(rows), best.shape[1]
    most = i + old
    free = np.zeros((np_, nd), np.uint8)
    for e in range(np_):
        for k in range(nd):
            ok = 1
            for q in range(rows[k]):
                r = row_of[row_cycles[e, k, q]]
                if r >= 0 and (r < i or r >= most):
                    ok = 0
                    break
            free[e, k] = ok
    for x in range(np_):
        b = value - cut_value[nrows] if most >= nrows else -10_000
        if not ends_only:
            for j in range(nj):
                a = entry_at[jt[j, x]]
                if a >= i and a <= most:
                    b = max(b, value - cut_value[a] - cost[j])
        best[0, x] = b
    for r in range(1, new + 1):
        for x in range(np_):
            b = best[r - 1, x]
            for j in range(nj):
                e = jt[j, x]
                for k in range(nd):
                    if free[e, k]:
                        b = max(b, rows[k] - 5 - cost[j] + best[r - 1, row_exit[e, k]])
            best[r, x] = b


@njit(cache=True)
def _passes(row_of, i, a, laid, nl, depth, through, on, hits):
    """The first test for the given path with rows i .. a - 1 replaced by the rows laid."""
    hits[:] = 0
    for c in range(len(row_of)):
        r = row_of[c]
        on[c] = r >= 0 and (r < i or r >= a)
    for k in range(depth):
        for q in range(nl[k]):
            on[laid[k, q]] = True
    for c in range(len(row_of)):
        if on[c]:
            for q in range(through.shape[1]):
                hits[through[c, q]] += 1
    for c in range(len(row_of)):
        if not on[c]:
            alive = False
            for q in range(through.shape[1]):
                if hits[through[c, q]] <= 1:
                    alive = True
                    break
            if not alive:
                return False
    return True


@njit(cache=True)
def _dfs(x0, i, nrows, old, new, value, vmin, row_of, entry_at, cut_value, ends_only, jt, cost, rows, row_cycles,
         row_exit, best, through, out):
    """New stretches that leave the exit x0 of row i - 1.
    row_of[c] = the row of the given path that walks the 1-cycle c, or -1.  entry_at[p] = the row entered at p, or -1.
    cut_value[a] = value of rows i .. a - 1 with the joins in front of rows i .. a (what is lost by coming back at a).
    out[n] = came back at row (nrows: ended), value of the whole, number of new rows, passes, then join, row, ... and
    the last join."""
    nj, nd = len(jt), len(rows)
    seen = np.zeros(len(row_of), np.uint8)
    on, hits = np.zeros(len(row_of), np.uint8), np.zeros(int(through.max()) + 1, np.int32)
    xs, vs, ji, di = np.zeros(new + 2, np.int32), np.zeros(new + 2, np.int32), np.zeros(new + 2, np.int32), \
        np.zeros(new + 2, np.int32)
    far = np.zeros(new + 2, np.int32)                          # the last given row whose 1-cycles are used again
    laid, nl = np.zeros((new + 2, 6), np.int32), np.zeros(new + 2, np.int32)
    js, ds = np.zeros(new + 2, np.int32), np.zeros(new + 2, np.int32)
    n = nodes = 0
    most = i + old                                             # rows i .. most - 1 may be taken out
    xs[0], far[0] = x0, i - 1
    depth = 0
    fresh = True
    while depth >= 0:
        if fresh:
            nodes += 1
            x = xs[depth]
            for j in range(-1, nj):
                if j < 0:                                      # end here
                    if most < nrows:
                        continue
                    a, v = nrows, value - cut_value[nrows] + vs[depth]
                else:                                          # come back to the given path
                    a = entry_at[jt[j, x]]
                    if ends_only or a < i or a <= far[depth] or a > most or (depth == 0 and a == i):
                        continue
                    v = value - cut_value[a] + vs[depth] - cost[j]
                if v < vmin:
                    continue
                if n < len(out):
                    out[n, 0], out[n, 1], out[n, 2] = a, v, depth
                    out[n, 3] = _passes(row_of, i, a, laid, nl, depth, through, on, hits)
                    for k in range(depth):
                        out[n, 4 + 2 * k], out[n, 5 + 2 * k] = js[k], ds[k]
                    out[n, 4 + 2 * depth] = j
                n += 1
            fresh = False
            ji[depth], di[depth] = 0, -1
            nl[depth] = 0
        for k in range(nl[depth]):
            seen[laid[depth, k]] = 0
        nl[depth] = 0
        di[depth] += 1
        if di[depth] == nd:
            di[depth] = 0
            ji[depth] += 1
        if ji[depth] >= nj or depth >= new:
            depth -= 1
            continue
        j, d = ji[depth], rows[di[depth]]
        e, ok, f = jt[j, xs[depth]], True, far[depth]
        xx = row_exit[e, di[depth]]
        if vs[depth] + d - 5 - cost[j] + best[new - depth - 1, xx] < vmin:
            continue
        for q in range(d):
            c = row_cycles[e, di[depth], q]
            r = row_of[c]
            if seen[c] or (r >= 0 and (r < i or r >= most)):
                ok = False
                break
            f = max(f, r)
            seen[c] = 1
            laid[depth, nl[depth]] = c
            nl[depth] += 1
        if not ok:
            continue
        js[depth], ds[depth] = j, d
        depth += 1
        xs[depth], vs[depth], far[depth] = xx, vs[depth - 1] + d - 5 - cost[j], f
        nl[depth] = 0
        fresh = True
    return n, nodes


_T = None


def _tables():
    """join_table of every join, cost of a join, rows, the 1-cycles and the exit of each row entered at each
    permutation, the seven loops through each 1-cycle"""
    global _T
    if _T is None:
        t = tables(7)
        n = len(t.cyc)
        row_cycles, row_exit = np.zeros((n, len(ROWS), 6), np.int32), np.zeros((n, len(ROWS)), np.int32)
        for k, d in enumerate(ROWS):
            e = np.arange(n)
            for q in range(d):
                row_cycles[:, k, q] = t.cyc[e]
                x = t.w1_inv[e]
                e = t.w2[x]
            row_exit[:, k] = x
        through = [[] for _ in range(n // 7)]
        for q, members in enumerate(t.tc_cycles):
            for c in members:
                through[int(c)].append(q)
        _T = (np.array([join_table(7, j) for j in JOINS], np.int32),
              np.array([5 * (len(j) - 3) for j in JOINS], np.int32), np.array(ROWS, np.int32), row_cycles, row_exit,
              np.array(through, np.int32))
    return _T


def stretches(text: str, vmin: int, old: int, new: int, ends_only: bool = False, room: int = 2_000_000,
              halve: bool = True):
    """[(text, value, first row taken out, passes the first test)] and the number of steps.  The stretch may lie
    anywhere but at the start; for that use the mirror image of the text with ends_only (only stretches at the end).
    For a text that is its own mirror image only one stretch of each mirror pair is taken (with halve; without, all)."""
    jt, cost, rows, row_cycles, row_exit, through = _tables()
    nperm = row_exit.shape[0]
    k = lay(text, 7, 0)
    given = [(d, j or "321") for d, j in parse(text)]
    m = len(given)
    row_of = np.full(nperm // 7, -1, np.int32)
    for a, r in enumerate(k.rows):
        row_of[np.array(r)] = a
    entry_at = np.full(nperm, -1, np.int32)
    entry_at[np.array(k.entries)] = np.arange(m)
    exits = {a: x for a, x in enumerate(k.joins)}              # the exit of row a, for every row but the last
    exits[m - 1] = k.end
    out = np.zeros((room, 5 + 2 * new), np.int8)
    best = np.zeros((new + 1, nperm), np.int32)
    found, nodes = [], 0
    first = 1
    if ends_only:
        first = max(1, m - old)
    elif halve and text == mirror(text):                       # a stretch in the first half has a twin in the second
        first = max(1, (m - old) // 2)
    for i in range(first, m + 1):
        cut = np.zeros(m + 2, np.int32)
        lost = 0
        for a in range(i, m + 1):                              # join in front of row a, then row a
            if a < m:
                lost -= 5 * (len(given[a - 1][1]) - 3)
                cut[a] = lost
                lost += given[a][0] - 5
            else:
                cut[a] = lost
        _best(i, m, old, new, int(k.score), row_of, entry_at, cut, ends_only, jt, cost, rows, row_cycles, row_exit,
              best)
        if best[new, int(exits[i - 1])] < vmin:
            continue
        n, steps = _dfs(int(exits[i - 1]), i, m, old, new, int(k.score), vmin, row_of, entry_at, cut, ends_only, jt,
                        cost, rows, row_cycles, row_exit, best, through, out)
        if n > room:
            raise ValueError("more neighbours than room")
        nodes += steps
        for s in out[:n].tolist():
            back, v, c = s[0], s[1], s[2]
            mid = [(s[5 + 2 * a], JOINS[s[6 + 2 * a]] if s[6 + 2 * a] >= 0 else "") for a in range(c)]
            first = JOINS[s[4]] if s[4] >= 0 else ""
            whole = given[:i - 1] + [(given[i - 1][0], first)] + mid + given[back:]
            whole[-1] = (whole[-1][0], "")
            found.append((unparse(whole), v, i, bool(s[3])))
    return found, nodes


def around(texts, vmin, old, new, everything=False, halve=True):
    """{text (the smaller of it and its mirror image): (value, rows, source, first row taken out, passes)}, with
    `everything` also those that fail the first test; {(rows, value): [listed, passing]}; steps"""
    given = {min(t, mirror(t)) for t in texts}
    seen, kept, hist, steps = set(given), {}, {}, 0
    for text in texts:
        for t, ends_only in ((text, False), (mirror(text), True))[:1 if halve and text == mirror(text) else 2]:
            found, n = stretches(t, vmin, old, new, ends_only, halve=halve)
            steps += n
            for r, v, i, good in found:
                c = min(r, mirror(r))
                if c in seen:
                    continue
                seen.add(c)
                nrows = len(parse(c))
                h = hist.setdefault((nrows, v), [0, 0])
                h[0] += 1
                h[1] += good
                if good or everything:
                    kept[c] = (v, nrows, t, i, good)
    return kept, hist, steps


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "all"]
    if "--record" in args:
        args.remove("--record")
        JOINS = ["321", "4321"]
        ROWS = [6, 4, 3]
    paths, out, vmin, old, new = args[0], args[1], *map(int, args[2:5])
    part, nparts = (int(args[5]), int(args[6])) if len(args) > 5 else (0, 1)
    texts = [json.loads(x)["route"] for x in open(paths)][part::nparts]
    t0 = time.time()
    kept, hist, steps = around(texts, vmin, old, new, "all" in sys.argv)
    lines = 0
    with open(out, "w") as fh:
        for c, (v, nrows, t, i, good) in kept.items():
            for b in range(v % 5, v - LEVEL + 1, 5):
                fh.write(json.dumps(dict(route=c, value=v, rows=nrows, count=b, source=t, at=i, first_test=good))
                         + "\n")
                lines += 1
    with open(out + ".counts.json", "w") as fh:
        json.dump(dict(paths=len(texts), vmin=vmin, old=old, new=new, joins=JOINS, rows=ROWS, part=part,
                       nparts=nparts, steps=steps, lines=lines, seconds=round(time.time() - t0, 1),
                       counts=[[*k, *v] for k, v in sorted(hist.items())]), fh)
    print(f"part {part} of {nparts}: {len(texts)} main paths, {steps} steps, {sum(a for a, _ in hist.values())} "
          f"neighbours, {sum(b for _, b in hist.values())} pass, {time.time() - t0:.0f} s", flush=True)
