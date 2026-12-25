"""List main paths that are their own mirror image, grown from the centre outwards.

A mirror-symmetric main path has one of two kinds of centre:
  - a join that reads the same backwards (321 or a four-letter join; 312 and 231 also read the same
    backwards, but their renaming keeps 1-cycles in place, so no mirror-symmetric finish exists: see mirror.py);
  - the middle of a row with an even number of 1-cycles (6, 4 or 2).
One half is grown row by row; a 1-cycle is refused if it or its mirror image is already used.  The value of the
whole path is twice the value of the half, plus the centre row, less 5 for a four-letter join in the centre.
Only paths whose value is a multiple of 5 and at least VMIN are written (5 -> 5,907, 10 -> 5,906, 15 -> 5,905).
The same path can be spelled with 132 and 213 at different row boundaries: `unique` keeps one spelling.

usage: list_paths.py KMAX VMIN JOINS OUT.jsonl [ROWS]
       KMAX rows per half; JOINS e.g. 321,312,231,132,213 or "all4" (these and the 23 four-letter joins); ROWS e.g. 6543
"""
from __future__ import annotations

import itertools
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.kernel import tables  # noqa: E402
from superperm.routes import _mirror_code, _perm, join_table, lay, mirror  # noqa: E402

N = 7
T = tables(N)
CYC, W1I, W2 = T.cyc.tolist(), T.w1_inv.tolist(), T.w2.tolist()
perms, place, index = _perm(N)
LO = int(perms.min())


def phi_cycles(first, last):
    """the mirror map on 1-cycles that sends permutation `first` to `last`, or None if it keeps a 1-cycle in place"""
    p = np.full(N + LO, -1, np.int64)
    p[perms[first][::-1]] = perms[last]
    ph = index[p[perms[:, ::-1]] @ place]
    if not (ph[ph] == np.arange(len(ph))).all():
        return None
    sr = np.zeros(T.n_cycles, np.int64)
    sr[T.cyc] = T.cyc[ph]
    if (sr == np.arange(T.n_cycles)).any():
        return None
    return sr.tolist()


def tag(j):
    return "" if j == "321" else "[" + j + "]"


def grow(kmax, vmin, joins, rows, emit):
    JT = {j: join_table(N, j).tolist() for j in set(joins) | {"321", "4321"}}
    cost = {j: 5 * (len(j) - 3) for j in JT}
    nodes = [0]

    def run(sr, seen, x0, first_joins, base_v, wrap):
        """depth-first over the right half; `wrap(half_text)` makes the whole text"""
        out = []

        def rec(x, k, v, js):
            for j in js:
                e = JT[j][x]
                vj = v - cost[j]
                for d in rows:
                    left = k - 1
                    if base_v + 2 * (vj + d - 5 + left) < vmin:
                        continue
                    ee, cs, ok = e, [], True
                    for q in range(d):
                        c = CYC[ee]
                        if seen[c]:
                            ok = False
                            break
                        seen[c] = seen[sr[c]] = 1
                        cs.append(c)
                        xx = W1I[ee]
                        if q < d - 1:
                            ee = W2[xx]
                    if ok:
                        nodes[0] += 1
                        out.append(tag(j) + str(d))
                        vv = vj + d - 5
                        total = base_v + 2 * vv
                        if total >= vmin and total % 5 == 0:
                            emit(wrap("".join(out)), total)
                        if left:
                            rec(xx, left, vv, joins)
                        out.pop()
                    for c in cs:
                        seen[c] = seen[sr[c]] = 0

        rec(x0, kmax, 0, first_joins)

    # centre = a join that is its own mirror image
    for J in [j for j in JT if _mirror_code(j) == j and (j in joins or j == "4321")]:
        p = 0
        q = JT[J][p]
        sr = phi_cycles(p, q)
        if sr is None:
            continue
        seen = bytearray(T.n_cycles)

        def wrap(half, J=J):
            # half starts with tag(J): drop it, mirror the rest
            body = half[len(tag(J)):]
            return mirror(body) + tag(J) + body

        run(sr, seen, p, [J], cost[J], wrap)      # the centre join is counted once, not twice
    # centre = a row of 6, 4 or 2
    for D in (6, 4, 2):
        ee, cs = 0, []
        for q in range(D):
            cs.append(CYC[ee])
            xx = W1I[ee]
            if q < D - 1:
                ee = W2[xx]
        sr = phi_cycles(0, xx)
        if sr is None:
            continue
        seen = bytearray(T.n_cycles)
        for c in cs:
            seen[c] = 1
        assert all(seen[sr[c]] for c in cs)

        def wrap(half, D=D):
            # half = tag(j0) + rows...: whole = mirror("D" + half)[:-1] + half   (the mirror ends with the centre row)
            m = mirror(str(D) + half)
            assert m.endswith(str(D))
            return m + half

        if D - 5 + 2 * kmax >= vmin:
            run(sr, seen, xx, joins, D - 5, wrap)
    return nodes[0]


def unique(texts):
    """one spelling for every path (compared as sequences of 1-cycles laid from the same start)"""
    seen, out = set(), []
    for text in texts:
        L = lay(text, N, 0)
        key = tuple(L.cycles)
        if key not in seen:
            seen.add(key)
            out.append((text, L))
    return out


THREE = ["321", "312", "231", "132", "213"]
ALL4 = THREE + ["".join(c) for c in itertools.permutations("1234") if "".join(c) != "1234"]

if __name__ == "__main__":
    kmax, vmin, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[4]
    joins = ALL4 if sys.argv[3] == "all4" else THREE if sys.argv[3] == "all3" else sys.argv[3].split(",")
    rows = [int(c) for c in (sys.argv[5] if len(sys.argv) > 5 else "6543")]
    t0 = time.time()
    found = {}

    def emit(text, total):
        found[text] = total

    nodes = grow(kmax, vmin, joins, rows, emit)
    paths = unique(sorted(found, key=lambda s: (len(s), s)))
    with open(out, "w") as f:
        for text, L in paths:
            assert L.score == found[text], text
            f.write(json.dumps({"route": text, "V": L.score, "rows": len(L.rows), "cycles": len(L.cycles)}) + "\n")
    print("rows per half <=", kmax, "| value >=", vmin, "| joins", len(joins), "| row lengths", rows, "| nodes", nodes,
          "| spellings", len(found), "| paths", len(paths), "|", round(time.time() - t0, 1), "s")
