"""A closed chain as the centre, with pairs of smaller closed chains beside it (issue 112).

    python experiments/chain_parts/ring_centre.py RINGS.jsonl OUT.jsonl CAP SEEDS SAT_SECONDS [TARGETS] [MOST]

RINGS: lines of `experiments/long_rings/rings.py ... all any` (closed chains with a half turn, any value).  The ring
is the main path.  For every symmetry of the ring of order two that keeps no 1-cycle in place, every choice of at
most MOST pairs of chains that the symmetry swaps (the 16-row chain `4666`x4 adds 2 a chain, a whole 3-cycle takes
1; floating or touching) that brings the total to one of TARGETS (default 10,15,20) is finished with pairs of loops
that the symmetry swaps: the search up to CAP steps with SEEDS orders, then the SAT finisher if SAT_SECONDS > 0.

The total of a ring written with a four-letter join at its cut is the value of the written main path; a ring that
closes with a three-letter join counts as a chain of that value on its own.
"""
from __future__ import annotations

import collections
import itertools
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
for p in (HERE.parents[1], HERE, HERE.parent / "mirror_finish", HERE.parent / "sat_finish"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import parts                                                  # noqa: E402
from mirror import search_pairs                               # noqa: E402
from superperm.kernel import tables                           # noqa: E402
from superperm.routes import join_table, lay                  # noqa: E402

MIXES = ((1, 0), (0, 1), (1, 1), (2, 0), (0, 2), (2, 1), (1, 2), (3, 0), (0, 3))   # pairs of `4666`x4, of 3-cycles


def run(inp: str, out: str, cap: float, seeds: int, sat: float, targets=(10, 15, 20), most: int = 2) -> dict:
    t = tables(7)
    G, rev, on1 = parts.actions(7)
    inv = parts.involutions(7)
    CA, CB = parts.Chains("4666466646664666"), parts.Chains("66666")
    tot = collections.Counter()
    for x in open(inp):
        text = json.loads(x)["route"]
        kR = lay(text, 7, 0)
        if kR is None or kR.start not in (int(join_table(7, "321")[kR.end]), int(join_table(7, "4321")[kR.end])):
            raise ValueError(f"not a closed chain: {text}")
        R = np.zeros(t.n_cycles, bool)
        R[kR.cycles] = True
        T_root = int(kR.score)
        is_exit = np.zeros(t.n_perms, bool)
        is_exit[parts.exits_of(kR)] = True
        tot["rings"] += 1
        mixes = [(i, j) for i, j in MIXES if i + j <= most and any(4 * i - 2 * j == T - T_root for T in targets)]
        if not mixes:
            continue
        tot["rings of a fitting value"] += 1
        for k in inv[(R[on1[inv]] == R[None, :]).all(axis=1)]:
            s1 = on1[k]
            s2 = parts.on2(s1, 7)
            tot["symmetries"] += 1
            pa, pb = parts.chain_pairs(CA, R, is_exit, s1, s2), parts.chain_pairs(CB, R, is_exit, s1, s2)
            for i, j in mixes:
                T = T_root + 4 * i - 2 * j
                for chosen in (list(sa) + list(sb) for sa in itertools.combinations(pa, i)
                               for sb in itertools.combinations(pb, j)):
                    pr = parts.pair_problem(kR, s1, s2, chosen)
                    if pr is None:
                        continue
                    tot[f"T {T} fit"] += 1
                    if isinstance(pr, str):
                        tot[f"T {T} fail the first test"] += 1
                        continue
                    hm, use, on = pr
                    res, ch, steps, tool = "open", None, 0, "pairs"
                    for seed in range(seeds):
                        res, ch, nd = search_pairs(hm, on, int(cap), seed)
                        steps += int(nd)
                        if res != "open":
                            break
                    if res == "open" and sat > 0:
                        from satfin import sat_finish
                        s = sat_finish(hm, on, sat)
                        res, ch, tool = s["result"], s.get("chosen"), "sat"
                    tot[f"T {T} {res}"] += 1
                    line = dict(ring=text, rows=len(kR.rows), T=T, symmetry=parts.name_of(int(k)),
                                chains=[[c[0].text, int(c[0].items[c[1]][2].start), int(c[0].items[c[2]][2].start),
                                         c[3]] for c in chosen], result=res, tool=tool, steps=steps)
                    if res == "works":
                        loops = parts.lift(use, s2, ch)
                        w = parts.build(text, [c[0].items[c[q]][2] for c in chosen for q in (1, 2)], loops)
                        line.update(loops=loops, length=len(w) if w else None, string=w)
                        print("WORKS", text, T, line["symmetry"], line["length"], flush=True)
                    with open(out, "a") as fh:
                        fh.write(json.dumps(line) + "\n")
    return dict(tot)


if __name__ == "__main__":
    a = sys.argv
    t0 = time.time()
    tot = run(a[1], a[2], float(a[3]), int(a[4]), float(a[5]),
              [int(x) for x in a[6].split(",")] if len(a) > 6 else (10, 15, 20), int(a[7]) if len(a) > 7 else 2)
    print("done", dict(sorted(tot.items())), f"{time.time() - t0:.1f} s", flush=True)
