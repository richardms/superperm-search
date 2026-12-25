"""Whole 3-cycles in place of loops at small n: the scale model of the new strings (issue 112).

    python experiments/chain_parts/small_chains.py N K MMAX NCHAINS [out=FILE.json] [max=M]

Every main path of value exactly K with at most MMAX rows at n = N (rows n-1, n-2, n-3 and every join of three and
four letters; the list of `experiments/crossed_loops/cross_small.py`), every choice of NCHAINS placements of the
whole 3-cycle (n - 2 rows of n - 1) that do not meet each other and either share one 1-cycle with the main path or
are tied on by loops only, then any finish with loops (`parts.tree_problem`, `parts.decide`).  A string that comes
out is built and checked by the evaluator.

At n = 6 a tree of value T has 872 + (4 - T) / 4 letters and a 3-cycle in place of a loop costs 1, as at n = 7:
T = K - NCHAINS.  K = 5 with one 3-cycle and K = 6 with two are the 872 level, K = 1 and K = 2 the 873 level.
"""
from __future__ import annotations

import itertools
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
for p in (HERE.parents[1], HERE, HERE.parent / "sat_finish", HERE.parent / "crossed_loops"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import cross_small  # noqa: E402
import parts  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.routes import lay  # noqa: E402


def run(n: int, K: int, mmax: int, nchains: int, most: int | None = None, cap: float = 2e5, sat: float = 20.0):
    """-> dict: the main paths, the outcomes of every choice of placements, one string for each main path that
    has one"""
    joins, rows = cross_small.make(n, "wide")
    paths, nodes = cross_small.main_paths(n, K, mmax, joins, rows)
    CH = parts.Chains(str(n - 1) * (n - 2), n)
    tot, works, with_string = {}, [], 0
    for text in paths[:most]:
        kM = lay(text, n, 0)
        cand = [(int(i), "touching") for i in parts.touching(kM, CH)]
        cand += [(int(i), "floating") for i in parts.floating(kM, CH)]
        first = True
        for combo in itertools.combinations(cand, nchains):
            idx = [c[0] for c in combo]
            if nchains > 1 and (CH.mask[idx].sum(axis=0) > 1).any():
                continue
            touch = [CH.items[i] for i, m in combo if m == "touching"]
            floats = [CH.items[i] for i, m in combo if m == "floating"]
            pr = parts.tree_problem(kM, touch, floats, n)
            if pr is None:
                tot["first test"] = tot.get("first test", 0) + 1
                continue
            hm, use, on = pr
            res, chosen, tool, steps = parts.decide(hm, on, cap, sat, 1)
            if res == "works":
                loops = sorted(int(use[o]) for o in chosen)
                w = parts.build(text, [CH.items[i][2] for i in idx], loops, n, 0)
                if not (w and is_superpermutation(w, n)):
                    res = "cover, not one walk"
                elif first:
                    works.append(dict(route=text, rows=len(kM.rows), value=K,
                                      chains=[[int(CH.items[i][2].start), m] for i, m in combo], loops=loops,
                                      length=len(w), string=w))
                    first = False
            tot[res] = tot.get(res, 0) + 1
        with_string += not first
    return dict(n=n, K=K, mmax=mmax, chains=nchains, main_paths=len(paths), nodes=int(nodes), counts=tot,
                main_paths_with_a_string=with_string, works=works)


if __name__ == "__main__":
    N, K, MMAX, NCH = (int(a) for a in sys.argv[1:5])
    opt = dict(a.split("=") for a in sys.argv[5:] if "=" in a)
    t0 = time.time()
    res = run(N, K, MMAX, NCH, int(opt["max"]) if "max" in opt else None)
    print(f"n = {N}, value {K}, to {MMAX} rows, {NCH} 3-cycles: {res['main_paths']} main paths, "
          f"{dict(sorted(res['counts'].items()))}, {res['main_paths_with_a_string']} with a string, lengths "
          f"{sorted(set(w['length'] for w in res['works']))}, {time.time() - t0:.0f} s", flush=True)
    if "out" in opt:
        json.dump(res, open(opt["out"], "w"))
