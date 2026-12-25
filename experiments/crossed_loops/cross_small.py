"""Loops crossed three times at small n (issue 117): is the structure real, and what can it reach?

    python experiments/crossed_loops/cross_small.py N K MMAX [wide|record] [twice|wider] [max=M] [out=FILE.json]

Every main path of value exactly K with at most MMAX rows at n = N (from one start; rows n-1, n-2, n-3 and every
join of three and four letters for `wide`, rows n-1, n-3, n-4 with 321 and [4321] for `record`), then
`crossed.strict`: every loop that crosses it three times in one walk, and the ordinary finish for the rest.
A string that comes out is checked by the evaluator.  `twice`: `crossed.interleaved` in its place, two loops that
each meet the main path twice.  `wider`: `crossed.wider`, where the crossed loop may cross ordinary loops too.

At n = 6 a tree has length 872 + (4 - T) / 4 with T the value of the main path, and one crossed loop takes 10:
T = K - 10.  So K = 2 is 875 letters, K = 6 is 874, K = 10 is 873 and K = 14 would be 872.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

HERE = Path(__file__).resolve().parent
for p in (HERE.parents[1], HERE, HERE.parent / "chain_parts", HERE.parent / "sat_finish"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import crossed                                                # noqa: E402
from superperm.evaluator import is_superpermutation           # noqa: E402
from superperm.kernel import tables                           # noqa: E402
from superperm.routes import join_table                       # noqa: E402

THREE = ["321", "213", "132", "312", "231"]
FOUR = ["4321", "1243", "1324", "1342", "1423", "1432", "2134", "2143", "2314", "2341", "2413", "2431", "3124",
        "3142", "3214", "3241", "3412", "3421", "4123", "4132", "4213", "4231", "4312"]


def make(n: int, name: str):
    """-> (joins, rows) of the make at n"""
    if name == "wide":
        return THREE + FOUR, (n - 1, n - 2, n - 3)
    return ["321", "4321"], (n - 1, n - 3, n - 4)


@njit(cache=True)
def _paths(cyc, w1_inv, w2, J, jcost, rowlens, per, K, mmax, cap, o_len, o_d, o_j):
    """depth first over main paths from permutation 0; records those of value K (value of a row d - per)"""
    seen = np.zeros(cyc.max() + 1, np.bool_)
    nrow, nj = rowlens.shape[0], J.shape[0]
    E = np.zeros(mmax, np.int64)
    V = np.zeros(mmax, np.int64)
    V1 = np.zeros(mmax, np.int64)
    X = np.zeros(mmax, np.int64)
    di = np.zeros(mmax, np.int64)
    ji = np.zeros(mmax, np.int64)
    JU = np.zeros(mmax, np.int64)
    laid = np.zeros(mmax, np.bool_)
    RC = np.zeros((mmax, 8), np.int64)
    nout, nodes, depth = 0, 0, 0
    di[0] = -1
    while depth >= 0:
        if not laid[depth]:
            di[depth] += 1
            if di[depth] >= nrow:
                depth -= 1
                continue
            d = rowlens[di[depth]]
            e = E[depth]
            ok, q, x = True, 0, 0
            while q < d:
                c = cyc[e]
                x = w1_inv[e]
                if seen[c]:
                    ok = False
                    break
                seen[c] = True
                RC[depth, q] = c
                q += 1
                if q < d:
                    e = w2[x]
            if not ok:
                for u in range(q):
                    seen[RC[depth, u]] = False
                continue
            nodes += 1
            laid[depth] = True
            X[depth] = x
            V1[depth] = V[depth] + d - per
            ji[depth] = 0
            if V1[depth] == K:
                if nout < cap:
                    o_len[nout] = depth + 1
                    for u in range(depth + 1):
                        o_d[nout, u] = rowlens[di[u]]
                        o_j[nout, u] = JU[u] if u < depth else -1
                nout += 1
        else:
            if depth + 1 >= mmax or ji[depth] >= nj:
                for u in range(rowlens[di[depth]]):
                    seen[RC[depth, u]] = False
                laid[depth] = False
                continue
            j = ji[depth]
            ji[depth] += 1
            v2 = V1[depth] - per * jcost[j]
            if v2 + (mmax - depth - 1) < K:
                continue
            e2 = J[j, X[depth]]
            if seen[cyc[e2]]:
                continue
            JU[depth] = j
            depth += 1
            E[depth] = e2
            V[depth] = v2
            di[depth] = -1
            laid[depth] = False
    return nout, nodes


def main_paths(n, K, mmax, joins, rows, cap=3_000_000):
    t = tables(n)
    J = np.array([join_table(n, c) for c in joins], np.int64)
    jcost = np.array([len(c) - 3 for c in joins], np.int64)
    o_len = np.zeros(cap, np.int64)
    o_d, o_j = np.zeros((cap, mmax), np.int8), np.zeros((cap, mmax), np.int8)
    nout, nodes = _paths(t.cyc.astype(np.int64), t.w1_inv.astype(np.int64), t.w2.astype(np.int64), J, jcost,
                         np.array(rows, np.int64), n - 2, K, mmax, cap, o_len, o_d, o_j)
    assert nout <= cap, nout
    out = []
    for i in range(nout):
        text = ""
        for u in range(o_len[i]):
            text += str(o_d[i, u])
            if u < o_len[i] - 1 and joins[o_j[i, u]] != "321":
                text += "[" + joins[o_j[i, u]] + "]"
        out.append(text)
    return out, nodes


def run(n: int, K: int, mmax: int, name: str = "wide", most: int | None = None, cap: float = 2e5, sat: float = 20.0,
        twice: bool = False, wider: bool = False):
    """-> dict: the main paths, the outcomes of every crossing loop (twice: of every pair of interleaved loops;
    wider: of every case of the wider form), the main paths with a string"""
    joins, rows = make(n, name)
    paths, nodes = main_paths(n, K, mmax, joins, rows)
    tot, works = {}, []
    for text in paths[:most]:
        first = True
        if twice or wider:
            cnt, lines = (crossed.interleaved if twice else crossed.wider)(text, cap, sat, n)
            for k, v in cnt.items():
                tot[k] = tot.get(k, 0) + v
            for line in lines:
                if line["result"] == "works" and first:
                    if not is_superpermutation(line["string"], n):
                        raise AssertionError("a string that is no superpermutation: " + text)
                    works.append(line)
                    first = False
            continue
        lines = crossed.strict(text, cap, sat, n)
        tot["not one walk"] = tot.get("not one walk", 0) + lines[0]["not_one_walk"]
        for line in lines:
            tot[line["result"]] = tot.get(line["result"], 0) + 1
            if line["result"] == "works" and first:
                if not (line["string"] and is_superpermutation(line["string"], n)):
                    raise AssertionError("a string that is no superpermutation: " + text)
                works.append(line)
                first = False
    return dict(n=n, K=K, mmax=mmax, make=name, twice=twice, wider=wider, main_paths=len(paths), nodes=int(nodes),
                counts=tot, works=works)


if __name__ == "__main__":
    N, K, MMAX = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    name = "record" if "record" in sys.argv[4:] else "wide"
    opt = dict(a.split("=") for a in sys.argv[4:] if "=" in a)
    t0 = time.time()
    res = run(N, K, MMAX, name, int(opt["max"]) if "max" in opt else None, twice="twice" in sys.argv[4:],
              wider="wider" in sys.argv[4:])
    print(f"n = {N}, value {K}, to {MMAX} rows, {name}: {res['main_paths']} main paths, {res['counts']}, "
          f"{len(res['works'])} with a string, {time.time() - t0:.0f} s", flush=True)
    for line in res["works"][:3]:
        print("WORKS", line["length"], line["route"], flush=True)
    if "out" in opt:
        json.dump(res, open(opt["out"], "w"))
