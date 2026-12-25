"""Every palindrome of the record's make with closed chains beside it (compiled; issue 112).

    python experiments/chain_parts/pal_chain.py MODE KMAX VMIN CHAIN OUT.jsonl [PART NPARTS] [ends=...] [centres=...]

The palindromes are those of `experiments/long_palindromes/lister.py` (rows 6/4/3, joins 321 and [4321], KMAX rows
in a half), but of value VMIN, VMIN + 5, ... exactly, and without the first test on the bare path: the chains
change what is on the structure.  `ends=JOINS:ROWS:MOST:SPECIAL` allows the end parts of that lister (the make of
the known palindromes of 5,905).  `centres=2` keeps only the palindromes with a middle row of two 1-cycles (0 a
join in the middle, 6, 4, 2 a middle row; all by default).  At every palindrome all placements of CHAIN are tried:

    touch   one chain that shares exactly one 1-cycle with the path; counted if the first test passes on the union
    float   one chain that does not meet the path (tied to it by loops only)
    pair    a chain and its mirror image, which do not meet each other, both floating or both touching
    all     no chain is tried: every palindrome of the value is written (CHAIN is read but not used)

A palindrome is written when at least one placement is left, with their number.  The exact conditions (the
permutation a touching chain leaves the shared 1-cycle from, the first test with floating chains, the walk of the
mirror image) are applied by `chain_verdicts.py`, which works them out again from the text.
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
for p in (ROOT, HERE, HERE.parent / "long_palindromes", HERE.parent / "mirror_finish"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from lister import N, SPLIT, _mark, _passes, loop_tables     # noqa: E402
from list_paths import phi_cycles, tag                        # noqa: E402
from superperm.kernel import tables                           # noqa: E402
from superperm.routes import _mirror_code, join_table, mirror  # noqa: E402
import parts                                                  # noqa: E402

MODES = {"touch": 0, "float": 1, "pair": 2, "all": 3}
VW = 80


@njit(cache=True)
def _count(mode, seen, hits, through, cm, cl, pm, tot):
    """the placements left beside the path that is marked in `seen`; tot counts them by kind"""
    if mode == 3:                                             # every palindrome of the value
        return 1
    NC = seen.shape[0]
    W = cm.shape[1]
    for w in range(W):
        pm[w] = 0
    for c in range(NC):
        if seen[c]:
            pm[c >> 6] |= np.uint64(1) << np.uint64(c & 63)
    left = 0
    for e in range(cm.shape[0]):
        bits = 0
        for w in range(W):
            x = pm[w] & cm[e, w]
            while x and bits < 3:
                x &= x - np.uint64(1)
                bits += 1
            if bits > 2:
                break
        if mode == 0:
            if bits != 1:
                continue
            tot[0] += 1
            for i in range(cl.shape[1]):
                a = cl[e, i]
                if seen[a] == 0:
                    seen[a] = 2
                    for q in range(through.shape[1]):
                        hits[through[a, q]] += 1
            alive = _passes(seen, hits, through)
            for i in range(cl.shape[1]):
                a = cl[e, i]
                if seen[a] == 2:
                    seen[a] = 0
                    for q in range(through.shape[1]):
                        hits[through[a, q]] -= 1
            if alive:
                tot[1] += 1
                left += 1
        elif mode == 1:
            if bits == 0:
                tot[0] += 1
                left += 1
        elif bits == 0:
            tot[0] += 1
            left += 1
        elif bits == 2:
            tot[1] += 1
            left += 1
    return left


@njit(cache=True)
def _run(mode, sr, seen, hits, x0, first, first_end, joins, rows, ejoins, erows, tmax, smax, base_v, kmax, vmin, jt,
         cost, cyc, w1i, w2, through, part, nparts, out, hist, cm, cl, tot):
    """as `lister._run` (with its end parts), but every palindrome of value vmin, vmin + 5, ... is taken and the
    placements of the chain beside it are counted"""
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
    pm = np.zeros(cm.shape[1], np.uint64)
    depth, n, nodes, split, over = 0, 0, 0, 0, False
    xs[0], vs[0], ji[0], di[0] = x0, 0, 0, -1
    while depth >= 0:
        for i in range(nl[depth]):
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
            if total >= vmin and (total - vmin) % 5 == 0:
                hist[depth + 1, total, 0] += 1
                found = _count(mode, seen, hits, through, cm, cl, pm, tot)
                if found:
                    hist[depth + 1, total, 1] += 1
                    if n < out.shape[0]:
                        out[n, 0], out[n, 1], out[n, 2] = depth + 1, total, min(found, 30000)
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


def grow(mode, kmax, vmin, textC, joins=("321", "4321"), rows=(6, 4, 3), part=0, nparts=1, room=2_000_000,
         end_joins=(), end_rows=(), end_most=0, end_special=0, centres=(0, 6, 4, 2)):
    """-> (palindromes [(text, value, rows, placements left)], {(rows, value): [listed, with a placement]},
    nodes, the two counts of `_count`).  The end parts are those of `lister.grow`.  centres: 0 for a join in the
    middle, 6, 4, 2 for a middle row of that many 1-cycles (all four by default, as the lister)."""
    cyc, w1i, w2, through = loop_tables()
    names = sorted(set(joins) | set(end_joins) | {"321", "4321"})
    jt = np.array([join_table(N, j) for j in names], np.int32)
    cost = np.array([5 * (len(j) - 3) for j in names], np.int32)
    idx = {j: i for i, j in enumerate(names)}
    J = np.array([idx[j] for j in joins], np.int32)
    R = np.array(rows, np.int32)
    EJ, ER = np.array([idx[j] for j in end_joins], np.int32), np.array(list(end_rows), np.int32)
    assert not set(joins) & set(end_joins) and not set(rows) & set(end_rows)
    t = tables(N)
    CH = parts.Chains(textC, mirrored=mode == 2)
    key = {m.tobytes(): i for i, m in enumerate(CH.mask)}
    words = (t.n_cycles + 63) // 64

    def bits_of(flags):
        m = np.zeros(words, np.uint64)
        for c in np.flatnonzero(flags):
            m[int(c) >> 6] |= np.uint64(1) << np.uint64(int(c) & 63)
        return m

    cl = np.array([cy for cy, ex, k in CH.items], np.int32)
    single = np.array([bits_of(m) for m in CH.mask], np.uint64)

    def masks(sr):
        """touch, float: one mask for every placement.  pair: the union of a placement and its mirror image, for
        the pairs that do not meet (a set of 1-cycles with several walks is listed once for every walk)."""
        if mode != 2:
            return single
        m = np.array(sr)
        rows_ = []
        for b_ in range(len(CH.items)):
            img = np.zeros(t.n_cycles, bool)
            img[m[CH.mask[b_]]] = True
            b2 = key.get(img.tobytes())
            if b2 is None or b2 <= b_ or (CH.mask[b_] & img).any():
                continue
            rows_.append(bits_of(CH.mask[b_] | img))
        return np.array(rows_, np.uint64).reshape(-1, words)

    found, hist_all, nodes_all = [], {}, 0
    out = np.zeros((room, 3 + 2 * kmax), np.int16)
    tot = np.zeros(2, np.int64)

    def collect(n, wrap, centre_rows, hist):
        for i in range(n):
            k = int(out[i, 0])
            half = "".join(tag(names[int(out[i, 3 + 2 * a])]) + str(int(out[i, 4 + 2 * a])) for a in range(k))
            found.append((wrap(half), int(out[i, 1]), 2 * k + centre_rows, int(out[i, 2])))
        for k, v in zip(*np.nonzero(hist[:, :, 0])):
            a = hist_all.setdefault((2 * int(k) + centre_rows, int(v)), [0, 0])
            a[0] += int(hist[k, v, 0])
            a[1] += int(hist[k, v, 1])

    for name in [j for j in names if _mirror_code(j) == j and (j in joins or j == "4321") and 0 in centres]:
        p = 0
        sr = phi_cycles(p, int(jt[idx[name], p]))
        if sr is None:
            continue
        seen, hits = np.zeros(t.n_cycles, np.uint8), np.zeros(len(t.tc_cycles), np.int32)
        hist = np.zeros((kmax + 1, VW, 2), np.int64)
        n, nodes, over = _run(mode, np.array(sr, np.int32), seen, hits, p, np.array([idx[name]], np.int32), False, J, R,
                              EJ, ER, end_most, end_special, int(cost[idx[name]]), kmax, vmin, jt, cost, cyc, w1i, w2,
                              through, part, nparts, out, hist, masks(sr), cl, tot)
        assert not over, "more than room"
        collect(n, lambda half, name=name: mirror(half[len(tag(name)):]) + tag(name) + half[len(tag(name)):], 0, hist)
        nodes_all += nodes
    for D in [D for D in (6, 4, 2) if D in centres]:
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
            seen[c] = 1
            hits[through[c]] += 1
        hist = np.zeros((kmax + 1, VW, 2), np.int64)
        n, nodes, over = _run(mode, np.array(sr, np.int32), seen, hits, xx, J, True, J, R, EJ, ER, end_most,
                              end_special, D - 5, kmax, vmin, jt, cost, cyc, w1i, w2, through, part, nparts, out,
                              hist, masks(sr), cl, tot)
        assert not over, "more than room"

        def wrap(half, D=D):
            m = mirror(str(D) + half)
            return m + half

        collect(n, wrap, 1, hist)
        nodes_all += nodes
    return found, hist_all, nodes_all, tot


if __name__ == "__main__":
    mode, kmax, vmin, textC, outp = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]
    rest = sys.argv[6:]
    ends = [a[5:].split(":") for a in rest if a.startswith("ends=")]
    ends = dict(end_joins=ends[0][0].split(","), end_rows=[int(c) for c in ends[0][1]], end_most=int(ends[0][2]),
                end_special=int(ends[0][3])) if ends else {}
    centres = [tuple(int(c) for c in a[8:].split(",")) for a in rest if a.startswith("centres=")]
    if centres:
        ends["centres"] = centres[0]
    rest = [a for a in rest if not a.startswith(("ends=", "centres="))]
    part, nparts = (int(rest[0]), int(rest[1])) if len(rest) > 1 else (0, 1)
    t0 = time.time()
    found, hist, nodes, tot = grow(MODES[mode], kmax, vmin, textC, part=part, nparts=nparts, **ends)
    with open(outp, "w") as fh:
        for text, value, rows, left in found:
            fh.write(json.dumps(dict(route=text, value=value, rows=rows, chain=textC, mode=mode,
                                     placements=left)) + "\n")
    listed = sum(a for a, b in hist.values())
    names = {"touch": ("share one 1-cycle", "pass the first test"), "float": ("float", "unused"),
             "pair": ("floating pairs", "touching pairs"), "all": ("unused 1", "unused 2")}[mode]
    json.dump({"mode": mode, "kmax": kmax, "vmin": vmin, "chain": textC, "options": {k: list(v) if isinstance(v, tuple)
                                                                                     else v for k, v in ends.items()},
               "part": part, "nparts": nparts,
               "nodes": int(nodes), "listed": int(listed), names[0]: int(tot[0]), names[1]: int(tot[1]),
               "seconds": round(time.time() - t0, 1),
               "counts": sorted([m, v, a, b] for (m, v), (a, b) in hist.items())}, open(outp + ".counts.json", "w"))
    print(f"part {part} of {nparts}: {nodes} nodes, {listed} palindromes, {int(tot[0])} {names[0]}, "
          f"{int(tot[1])} {names[1]}, {time.time() - t0:.1f} s", flush=True)
