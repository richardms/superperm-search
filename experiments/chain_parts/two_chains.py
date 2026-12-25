"""Closed chains tied together by loops only, without a main path (issue 112).

    python experiments/chain_parts/two_chains.py CHAIN [CAP] [SEEDS] [SAT_SECONDS] [OUT.jsonl]

Two placements of the same closed chain that do not meet, tied by loops, give T = 2 V - 6 (the first chain is cut
open at a join and is the main path).  For the 16-row chain `4666`x4 (V = 8) that is T = 10, a string of 5,906.

The script prints the packing facts of the chain (how two placements can overlap, the largest set of pairwise
disjoint placements), then every different way to place the second chain beside the first (classes under the
symmetries of the first), with
  - the plain verdict (any finish): the search up to CAP steps, then the SAT finisher for SAT_SECONDS,
  - for every symmetry of order two that swaps the two chains and keeps no 1-cycle in place: the finishes that it
    maps to themselves.  Such a finish has one loop that the symmetry keeps (the centre); every centre is tried.
A symmetry that keeps both chains and no 1-cycle allows no symmetric finish at all (the tree between the two chains
would be kept in place), so those are not tried.
"""
from __future__ import annotations

import collections
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import parts                                                  # noqa: E402
from parts import search_pairs, tables                        # noqa: E402


def packing(CH: parts.Chains) -> dict:
    """overlaps of the first placement with all, and the sizes of the sets of pairwise disjoint placements that
    hold the first (all placements are alike under the symmetries when they form one orbit)"""
    M = CH.mask.astype(np.int32)
    ov = M @ M.T
    adj = [set(np.flatnonzero(ov[i] == 0).tolist()) for i in range(len(M))]
    count: dict[int, int] = {}

    def grow(last, size, cand):
        count[size] = count.get(size, 0) + 1
        for v in sorted(cand):
            if size == 1 or v > last:
                grow(v, size + 1, cand & adj[v])
    grow(0, 1, adj[0])
    return dict(placements=len(M), overlaps=dict(sorted(collections.Counter(ov[0].tolist()).items())),
                disjoint_sets_by_size=count)


def classes(CH: parts.Chains, n: int = 7):
    """-> [(second placement, size of its class, symmetries that swap it with the first)]"""
    G, rev, on1 = parts.actions(n)
    st = parts.stabiliser(CH.mask[0], n)
    key = {m.tobytes(): i for i, m in enumerate(CH.mask)}
    if len(key) != len(CH.mask):
        raise ValueError("two walks on one set of 1-cycles: not handled here")
    M = CH.mask.astype(np.int32)

    def image(k, b):
        img = np.zeros(CH.mask.shape[1], bool)
        img[on1[k][CH.mask[b]]] = True
        return key.get(img.tobytes())
    out, seen = [], set()
    for b in np.flatnonzero(M @ M[0] == 0):
        b = int(b)
        if b in seen:
            continue
        orbit = {image(k, b) for k in st}
        seen |= orbit
        out.append((b, len(orbit), [k for k in range(len(G)) if image(k, 0) == b and image(k, b) == 0]))
    return out


def centre_problems(CH: parts.Chains, b: int, k: int, n: int = 7):
    """For symmetry k (it swaps placement 0 and placement b): every loop it keeps, as centre, with the problem in
    pairs.  -> None if k is not of order two or keeps a 1-cycle, else [(centre, rows, 2-cycles, on, s2, passes)]"""
    t = tables(n)
    s1 = parts.actions(n)[2][k]
    ar = np.arange(t.n_cycles)
    if not (s1[s1] == ar).all() or (s1 == ar).any():
        return None
    s2 = parts.on2(s1, n)
    chain = CH.mask[0] | CH.mask[b]
    vid = np.full(t.n_cycles, -1, np.int64)
    count = 0
    for c in range(t.n_cycles):
        if not chain[c] and vid[c] < 0:
            vid[c] = vid[s1[c]] = count
            count += 1
    vid[chain] = count                         # the two chains are one vertex
    forb = np.zeros(len(t.tc_cycles), bool)
    forb[np.unique(t.tc[np.array(parts.exits_of(CH.items[0][2]) + parts.exits_of(CH.items[b][2]))])] = True
    rows = vid[t.tc_cycles]
    srt = np.sort(rows, axis=1)
    six = (srt[:, 1:] != srt[:, :-1]).all(axis=1)
    out = []
    for q0 in np.flatnonzero((s2 == np.arange(len(s2))) & ~forb):
        ids, cnt = np.unique(rows[q0], return_counts=True)
        if len(ids) != 3 or not (cnt == 2).all():
            continue
        on = np.zeros(count + 1, bool)
        on[ids] = True
        use = np.flatnonzero(six & ~forb & (s2 > np.arange(len(s2))) & (on[rows].sum(axis=1) <= 1))
        cover = np.zeros(count + 1, bool)
        cover[rows[use].ravel()] = True
        out.append((int(q0), rows[use].astype(np.int32), use, on, s2, bool(cover[~on].all())))
    return out


def run(textC: str, cap: float = 2e5, seeds: int = 1, sat: float = 0.0, out=None) -> list:
    CH = parts.Chains(textC)
    kA = CH.items[0][2]
    T = 2 * CH.value - 6
    lines = []
    for b, size, swaps in classes(CH):
        pr = parts.tree_problem(kA, [], [CH.items[b]])
        line = dict(chain=textC, second=int(CH.items[b][2].start), placements_alike=size, T=T, symmetric=[])
        if pr is None:
            line.update(result="dead", tool="first test")
        else:
            hm, use, on = pr
            res, chosen, tool, steps = parts.decide(hm, on, cap, sat)
            line.update(result=res, tool=tool, steps=steps)
            if res == "works":
                loops = sorted(int(use[o]) for o in chosen)
                w = parts.build(textC, [CH.items[b][2]], loops, 7, kA.start)
                line.update(loops=loops, length=len(w) if w else None, string=w)
        for k in swaps:
            cps = centre_problems(CH, b, k)
            if not cps:
                continue
            tot = collections.Counter()
            for q0, hm, use, on, s2, passes in cps:
                res = "fails the first test"
                if passes:
                    for seed in range(seeds):
                        res, chosen, nodes = search_pairs(hm, on, int(cap), seed)
                        if res != "open":
                            break
                    if res == "works":
                        loops = sorted([q0] + parts.lift(use, s2, chosen))
                        w = parts.build(textC, [CH.items[b][2]], loops, 7, kA.start)
                        line.update(result="works", tool="centre " + parts.name_of(k), loops=loops,
                                    length=len(w) if w else None, string=w)
                tot[res] += 1
            line["symmetric"].append([parts.name_of(k), dict(tot)])
        lines.append(line)
        if out:
            with open(out, "a") as fh:
                fh.write(json.dumps(line) + "\n")
    return lines


if __name__ == "__main__":
    textC = sys.argv[1]
    cap = float(sys.argv[2]) if len(sys.argv) > 2 else 2e5
    seeds = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    sat = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
    out = sys.argv[5] if len(sys.argv) > 5 else None
    t0 = time.time()
    CH = parts.Chains(textC)
    print("chain value", CH.value, "rows", CH.rows, "| packing:", packing(CH), flush=True)
    for line in run(textC, cap, seeds, sat, out):
        print({k: v for k, v in line.items() if k not in ("string", "loops")}, flush=True)
    print(f"{time.time() - t0:.1f} s")
