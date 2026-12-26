"""Decide the closed chains listed by chains.py: can whole 2-cycles finish them?

Each closed chain is taken once (one turn of its unit, and one of the two reading directions).  In order:
  first   the test of chains.py: some 1-cycle has no whole 2-cycle left      -> dead
  any     `settle` of superperm/forest.py, any set of whole 2-cycles, up to CAP nodes -> dead / works / open
A chain that is dead with any set of whole 2-cycles is dead with a symmetric set as well.
The chains left open are written out and go to symforest.py (symmetric sets) and cp_route.py (CP-SAT).

usage: decide.py OUT.jsonl CAP SHARD NSHARDS CHAINS.npz [CHAINS.npz ...]
"""
from __future__ import annotations

import collections
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.forest import settle  # noqa: E402
from superperm.routes import _mirror_code, build_string, lay, unparse  # noqa: E402


def turn(seq):
    """Least rotation of a unit."""
    return min(tuple(seq[i:] + seq[:i]) for i in range(len(seq)))


def mirrored(seq):
    """The unit of the same closed chain read backwards: rows in reverse order, each followed by the mirror
    image of the join that came before it."""
    m = len(seq)
    return [(seq[i][0], _mirror_code(seq[i - 1][1])) for i in range(m - 1, -1, -1)]


def distinct_chains(files):
    """{(unit, k): [value of the closed chain, passes the first test]} with one unit for each closed chain."""
    out, turns = {}, set()
    for fn in files:
        z = np.load(fn)
        codes = [str(c) for c in z["codes"]]
        assert int(z["found"]) == len(z["len"]), "the catalogue was cut off"
        for dig, jnt, m, v, k, alive in zip(z["dig"], z["jnt"], z["len"], z["val"], z["k"], z["alive"]):
            m, k = int(m), int(k)
            seq = [(int(dig[i]), codes[int(jnt[i])]) for i in range(m)]
            turns.add((turn(seq), k))
            key = (min(turn(seq), turn(mirrored(seq))), k)
            old = out.setdefault(key, [k * int(v), bool(alive)])
            assert old == [k * int(v), bool(alive)], (key, old)
    return out, len(turns)


if __name__ == "__main__":
    out, cap, shard, nshards = sys.argv[1], int(float(sys.argv[2])), int(sys.argv[3]), int(sys.argv[4])
    chains, both_ways = distinct_chains(sys.argv[5:])
    todo = sorted(chains, key=lambda c: (-chains[c][0], len(c[0]) * c[1], c))
    print(both_ways, "closed chains,", len(todo), "up to reading direction", dict(sorted(collections.Counter((k, chains[(u, k)][0]) for u, k in todo).items())), flush=True)
    done = set()
    if os.path.exists(out):
        done = {(r["unit"], r["k"]) for r in map(json.loads, open(out))}
    f = open(out, "a")
    tally = collections.Counter()
    t0 = time.time()
    for i, (seq, k) in enumerate(todo):
        V, alive = chains[(seq, k)]
        unit = unparse(list(seq))
        if i % nshards != shard or (unit, k) in done:
            continue
        text = unit * k
        L = lay(text, 7, 0)
        assert L is not None and L.closes and L.score == V, (unit, k)
        joins = sorted({j for _, j in seq})
        rec = dict(unit=unit, k=k, rows=len(L.rows), classes=len(L.cycles), V=V, joins=joins, first=alive)
        if not alive:
            rec["any"] = "dead"
        else:
            res, loops, nodes = settle(text, 7, 0, cap=cap)
            rec["any"], rec["nodes"] = res, nodes
            if res == "works":
                w = build_string(text, loops, 7, 0)
                rec["length"], rec["string"] = len(w), w
                print("WORKS", unit, "x", k, "V", V, "length", len(w), flush=True)
        tally[(k, V, rec["any"])] += 1
        f.write(json.dumps(rec) + "\n")
        f.flush()
    print(f"{time.time() - t0:.0f}s", {str(k): v for k, v in sorted(tally.items())}, flush=True)
