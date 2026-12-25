"""Every main path that is its own mirror image, grown from the centre outwards (compiled).

The same search as `experiments/mirror_finish/list_paths.py` (see there for the two kinds of centre), written for
numba so that it reaches the 70 rows of the known palindrome of 5,905, and with the first test inside: a main
path is written only if every 1-cycle off it lies in a whole 2-cycle that has at most one 1-cycle on the main path
(without that no set of whole 2-cycles finishes it).

    python experiments/long_palindromes/lister.py KMAX VMIN JOINS ROWS OUT.jsonl [PART NPARTS] [all] [any]
                                                  [ends=JOINS:ROWS:MOST:SPECIAL]

KMAX rows in a half, VMIN least value (15 -> 5,905), JOINS e.g. 321,4321, ROWS e.g. 643.  With PART and NPARTS only
that share of the search is done (split at row 5 of the half).  `all` also writes the main paths that fail the first
test.  Only values that are multiples of 5 are written, because loops alone finish no others; `any` writes every value
(whole 3-cycles finish the others too, experiments/mixed_finish/).  `ends=213,132,312:5:8:2`: each half may close with
an end part of at most 8 rows that begins at the first of these joins, has at most 2 of them, and may use rows of 5 as
well (the ends of the known palindromes of 5,905).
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
sys.path.insert(0, str(ROOT / "experiments" / "mirror_finish"))

from list_paths import phi_cycles, tag  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import _mirror_code, join_table, mirror  # noqa: E402

N = 7
SPLIT = 5


def loop_tables():
    t = tables(N)
    through = [[] for _ in range(t.n_cycles)]
    for q, members in enumerate(t.tc_cycles):
        for c in members:
            through[int(c)].append(q)
    return t.cyc.astype(np.int32), t.w1_inv.astype(np.int32), t.w2.astype(np.int32), np.array(through, np.int32)


@njit(cache=True)
def _mark(c, sr, seen, hits, through, by):
    for a in (c, sr[c]):
        seen[a] = 1 if by > 0 else 0
        for i in range(through.shape[1]):
            hits[through[a, i]] += by


@njit(cache=True)
def _passes(seen, hits, through):
    for c in range(through.shape[0]):
        if not seen[c]:
            alive = False
            for i in range(through.shape[1]):
                if hits[through[c, i]] <= 1:
                    alive = True
                    break
            if not alive:
                return False
    return True


@njit(cache=True)
def _run(sr, seen, hits, x0, first, first_end, joins, rows, ejoins, erows, tmax, smax, base_v, kmax, vmin, step, jt,
         cost, cyc, w1i, w2, through, part, nparts, keep_all, out, hist):
    """Depth-first over one half.  out[i] = rows of the half, value, passes, then (join, row) for each row.
    hist[rows of the half, value / step] = (listed, pass the first test); only values that are multiples of `step`
    are taken.  Returns (written, nodes, overflow).

    The half may close with an end part: it begins at the first join out of `ejoins`, has at most `tmax` rows and at
    most `smax` joins out of `ejoins`, and only there the rows `erows` may be used as well."""
    nj, nr = len(joins), len(rows)
    xs = np.zeros(kmax + 1, np.int32)
    vs = np.zeros(kmax + 1, np.int32)
    ji = np.zeros(kmax + 1, np.int32)
    di = np.zeros(kmax + 1, np.int32)
    nl = np.zeros(kmax + 1, np.int32)
    em = np.zeros(kmax + 1, np.int32)                  # rows of the end part before this level
    sp = np.zeros(kmax + 1, np.int32)                  # joins out of `ejoins` before this level
    laid = np.zeros((kmax + 1, 6), np.int32)
    jsel = np.zeros(kmax + 1, np.int32)
    dsel = np.zeros(kmax + 1, np.int32)
    depth, n, nodes, split, over = 0, 0, 0, 0, False
    xs[0], vs[0], ji[0], di[0] = x0, 0, 0, -1
    while depth >= 0:
        for i in range(nl[depth]):                     # take the row of this level back
            _mark(laid[depth, i], sr, seen, hits, through, -1)
        nl[depth] = 0
        di[depth] += 1
        if di[depth] == nr + len(erows):
            di[depth] = 0
            ji[depth] += 1
        n0 = len(first) if depth == 0 else nj
        if ji[depth] >= n0 + (len(ejoins) if depth > 0 or first_end else 0):
            depth -= 1
            continue
        special = ji[depth] >= n0
        j = ejoins[ji[depth] - n0] if special else (first[ji[depth]] if depth == 0 else joins[ji[depth]])
        d = rows[di[depth]] if di[depth] < nr else erows[di[depth] - nr]
        in_end = special or em[depth] > 0
        if (special and sp[depth] >= smax) or (in_end and em[depth] >= tmax) or (di[depth] >= nr and not in_end):
            continue
        left = kmax - depth - 1
        if in_end:
            left = min(left, tmax - em[depth] - 1)
        vj = vs[depth] - cost[j]
        if base_v + 2 * (vj + d - 5 + left) < vmin:
            continue
        ee, ok, xx = jt[j, xs[depth]], True, 0
        for q in range(d):
            c = cyc[ee]
            if seen[c]:
                ok = False
                break
            _mark(c, sr, seen, hits, through, 1)
            laid[depth, nl[depth]] = c
            nl[depth] += 1
            xx = w1i[ee]
            if q < d - 1:
                ee = w2[xx]
        if not ok:
            continue
        jsel[depth], dsel[depth] = j, d
        vv = vj + d - 5
        if depth == SPLIT - 1:
            split += 1
            if split % nparts != part:
                continue
        if depth >= SPLIT - 1 or part == 0:
            nodes += 1
            total = base_v + 2 * vv
            if total >= vmin and total % step == 0:
                good = _passes(seen, hits, through)
                hist[depth + 1, total // step, 0] += 1
                hist[depth + 1, total // step, 1] += good
                if good or keep_all:
                    if n < out.shape[0]:
                        out[n, 0], out[n, 1], out[n, 2] = depth + 1, total, good
                        for i in range(depth + 1):
                            out[n, 3 + 2 * i], out[n, 4 + 2 * i] = jsel[i], dsel[i]
                        n += 1
                    else:
                        over = True
        if left:
            depth += 1
            xs[depth], vs[depth], ji[depth], di[depth], nl[depth] = xx, vv, 0, -1, 0
            em[depth] = em[depth - 1] + 1 if in_end else 0
            sp[depth] = sp[depth - 1] + (1 if special else 0)
    return n, nodes, over


def grow(kmax, vmin, joins, rows, part=0, nparts=1, keep_all=False, room=2_000_000, end_joins=(), end_rows=(),
         end_most=0, end_special=0, any_value=False):
    """[(text, value, rows, passes the first test)], histogram {(rows, value): [listed, passing]}, nodes.

    end_joins, end_rows, end_most, end_special: each half may close with an end part of at most `end_most` rows that
    begins at the first join out of `end_joins`, has at most `end_special` of them, and may use `end_rows` as well.
    any_value: take every value, not only the multiples of 5."""
    step = 1 if any_value else 5
    cyc, w1i, w2, through = loop_tables()
    names = sorted(set(joins) | set(end_joins) | {"321", "4321"})
    jt = np.array([join_table(N, j) for j in names], np.int32)
    cost = np.array([5 * (len(j) - 3) for j in names], np.int32)
    idx = {j: i for i, j in enumerate(names)}
    J = np.array([idx[j] for j in joins], np.int32)
    R = np.array(rows, np.int32)
    EJ, ER = np.array([idx[j] for j in end_joins], np.int32), np.array(list(end_rows), np.int32)
    assert not set(joins) & set(end_joins) and not set(rows) & set(end_rows)
    assert min(list(rows) + list(end_rows)) >= 2, "a row of one 1-cycle bars its own 2-cycle: the first test here " \
                                                  "does not know that"
    t = tables(N)
    found, hist_all, nodes_all = [], {}, 0
    out = np.zeros((room, 3 + 2 * kmax), np.int16)

    def search(sr, seen, hits, x0, first, first_end, base_v, hist):
        return _run(sr, seen, hits, x0, first, first_end, J, R, EJ, ER, end_most, end_special, base_v, kmax, vmin, step,
                    jt, cost, cyc, w1i, w2, through, part, nparts, keep_all, out, hist)

    def collect(n, wrap, centre_rows, hist):
        for i in range(n):
            k = int(out[i, 0])
            half = "".join(tag(names[int(out[i, 3 + 2 * a])]) + str(int(out[i, 4 + 2 * a])) for a in range(k))
            found.append((wrap(half), int(out[i, 1]), 2 * k + centre_rows, bool(out[i, 2])))
        for k, v in zip(*np.nonzero(hist[:, :, 0])):
            a = hist_all.setdefault((2 * int(k) + centre_rows, step * int(v)), [0, 0])
            a[0] += int(hist[k, v, 0])
            a[1] += int(hist[k, v, 1])

    for name in [j for j in names if _mirror_code(j) == j and (j in joins or j == "4321")]:   # centre = a join
        p = 0
        sr = phi_cycles(p, int(jt[idx[name], p]))
        if sr is None:
            continue
        seen, hits = np.zeros(t.n_cycles, np.uint8), np.zeros(len(t.tc_cycles), np.int32)
        hist = np.zeros((kmax + 1, 200 // step, 2), np.int64)
        n, nodes, over = search(np.array(sr, np.int32), seen, hits, p, np.array([idx[name]], np.int32), False,
                                int(cost[idx[name]]), hist)
        assert not over, "more main paths than room"
        collect(n, lambda half, name=name: mirror(half[len(tag(name)):]) + tag(name) + half[len(tag(name)):], 0, hist)
        nodes_all += nodes
    for D in (6, 4, 2):                                                                    # centre = a row
        ee, cs, xx = 0, [], 0
        for q in range(D):
            cs.append(int(t.cyc[ee]))
            xx = int(t.w1_inv[ee])
            if q < D - 1:
                ee = int(t.w2[xx])
        sr = phi_cycles(0, xx)
        if sr is None or D - 5 + 2 * kmax < vmin:
            continue
        seen, hits = np.zeros(t.n_cycles, np.uint8), np.zeros(len(t.tc_cycles), np.int32)
        for c in cs:
            assert sr[c] in cs
            seen[c] = 1
            hits[through[c]] += 1
        hist = np.zeros((kmax + 1, 200 // step, 2), np.int64)
        n, nodes, over = search(np.array(sr, np.int32), seen, hits, xx, J, True, D - 5, hist)
        assert not over, "more main paths than room"

        def wrap(half, D=D):
            m = mirror(str(D) + half)
            assert m.endswith(str(D))
            return m + half

        collect(n, wrap, 1, hist)
        nodes_all += nodes
    return found, hist_all, nodes_all


if __name__ == "__main__":
    kmax, vmin = int(sys.argv[1]), int(sys.argv[2])
    joins, rows, out = sys.argv[3].split(","), [int(c) for c in sys.argv[4]], sys.argv[5]
    rest = sys.argv[6:]
    keep_all, any_value = "all" in rest, "any" in rest
    ends = [a[5:].split(":") for a in rest if a.startswith("ends=")]
    ends = dict(end_joins=ends[0][0].split(","), end_rows=[int(c) for c in ends[0][1]], end_most=int(ends[0][2]),
                end_special=int(ends[0][3])) if ends else {}
    rest = [a for a in rest if a not in ("all", "any") and not a.startswith("ends=")]
    part, nparts = (int(rest[0]), int(rest[1])) if rest else (0, 1)
    t0 = time.time()
    found, hist, nodes = grow(kmax, vmin, joins, rows, part, nparts, keep_all, any_value=any_value, **ends)
    with open(out, "w") as fh:
        for text, value, nrows, good in found:
            fh.write(json.dumps({"route": text, "rows": nrows, "value": value, "first_test": good}) + "\n")
    with open(out + ".counts.json", "w") as fh:
        json.dump({"kmax": kmax, "vmin": vmin, "joins": joins, "rows": rows, "ends": ends, "any": any_value,
                   "part": part, "nparts": nparts, "nodes": nodes, "seconds": round(time.time() - t0, 1),
                   "counts": [[r, v, a, b] for (r, v), (a, b) in sorted(hist.items())]}, fh)
    print(f"part {part} of {nparts}: {nodes} nodes, {sum(a for a, b in hist.values())} listed, "
          f"{sum(b for a, b in hist.values())} pass the first test, {time.time() - t0:.0f} s", flush=True)
