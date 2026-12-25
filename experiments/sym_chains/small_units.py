"""Strings with exact rotational symmetry from short units: list every closed symmetric chain with units of
up to MMAX rows and value at least VMIN, and finish each with whole 2-cycles chosen in orbits (symforest.py).

A chain of value V gives a string of 5908 - V / 5 letters, one fewer if it has a join of four letters to cut at.
The search for the 2-cycles is tried with SEEDS different random orders of CAP nodes each; "open" means none
of them ended.

usage: small_units.py JOINS MMAX VMIN OUT.jsonl [CAP] [SEEDS] [SHARD NSHARDS]
       e.g. small_units.py all4 5 -10 strings.jsonl 300000 4
"""
from __future__ import annotations

import collections
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chains  # noqa: E402
import decide  # noqa: E402
import symforest  # noqa: E402
from superperm.routes import unparse  # noqa: E402


def cut_at_longest_join(seq):
    """Turn the unit so that it ends with one of its longest joins: the string is cut there."""
    m = len(seq)
    i = max(range(m), key=lambda i: (len(seq[i][1]), -i))
    return list(seq[i + 1:]) + list(seq[:i + 1])


if __name__ == "__main__":
    spec, mmax, Vmin, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    cap = int(float(sys.argv[5])) if len(sys.argv) > 5 else 300_000
    seeds = int(sys.argv[6]) if len(sys.argv) > 6 else 4
    shard, nshards = (int(sys.argv[7]), int(sys.argv[8])) if len(sys.argv) > 8 else (0, 1)
    vmin = -((-Vmin) // 2) if Vmin < 0 else -(-Vmin // 12)
    t0 = time.time()
    r = chains.enumerate_units(spec, mmax, vmin, Vmin, 99)
    assert r["found"] == len(r["len"])
    found = {}
    for dig, jnt, m, v, k, alive in zip(r["dig"], r["jnt"], r["len"], r["val"], r["k"], r["alive"]):
        m, k = int(m), int(k)
        seq = [(int(dig[i]), r["codes"][int(jnt[i])]) for i in range(m)]
        found[(min(decide.turn(seq), decide.turn(decide.mirrored(seq))), k)] = (k * int(v), bool(alive))
    todo = sorted(found, key=lambda c: (-found[c][0], len(c[0]) * c[1], c))
    print(len(todo), "closed chains up to reading direction,", sum(a for _, a in found.values()), "pass the first test,",
          r["nodes"], "nodes", f"{time.time() - t0:.0f}s", flush=True)
    done = set()
    if os.path.exists(out):
        done = {(x["chain"], x["k"]) for x in map(json.loads, open(out))}
    f = open(out, "a")
    tally = collections.Counter()
    for i, (seq, k) in enumerate(todo):
        V, alive = found[(seq, k)]
        name = unparse(list(seq))
        if i % nshards != shard or (name, k) in done or not alive:
            continue
        unit = unparse(cut_at_longest_join(seq))
        nodes = 0
        for seed in range(seeds):
            res, w, facts = symforest.symmetric_string(unit, k, cap, seed)
            nodes += facts.get("nodes", 0)
            if res != "open":
                break
        rec = dict(facts, chain=name, joins=sorted({j for _, j in seq}), nodes=nodes)
        if w:
            rec["string"] = w
            print("string of", len(w), "from", unit, "x", k, flush=True)
        tally[(k, V, res, rec.get("length"))] += 1
        f.write(json.dumps(rec) + "\n")
        f.flush()
    print(f"{time.time() - t0:.0f}s", {str(a): b for a, b in sorted(tally.items(), key=str)}, flush=True)
