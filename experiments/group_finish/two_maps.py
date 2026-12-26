"""Finishes kept by a group of two maps, found by search with two barred symbols and many random orders.

A group of two maps leaves a problem too large to list (60 orbits of loops to choose on the corpus's main
path), so this is the search of `mirror_finish/more_seeds.py` on the orbits: two symbols may not hop, and every
random order is another run.  The barred pair must be kept by the map.  The plain mirror of a palindromic main
path is one of these groups; this tool runs the others as well.

usage: two_maps.py OUT.jsonl CAP SEEDS PROCS ROUTE [MAP ...]
       SEEDS  "0-39": the random orders to run for every group and barred pair
       MAP    only the groups of these maps, by name as printed (for example 3412576 or 1432576r); default all
One line per run: the main path, the map, the barred pair, the order, "works" | "dead" | "open" (step limit),
the steps and, when it works, the loops.  Runs already in OUT are skipped.
"""
from __future__ import annotations

import itertools
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def groups_of_two(text: str):
    """One representative of every class of subgroups of two maps: (position of the map, name, conjugates)."""
    from orbits import conjugacy_classes, group, subgroups
    rows, names = group(text)
    subs, mult = subgroups(rows)
    out = []
    for K, size in conjugacy_classes(subs, mult, len(rows)):
        if len(K) == 2:
            g = [i for i in K if names[i] != ("1234567", False)][0]
            out.append((g, f"{names[g][0]}{'r' if names[g][1] else ''}", size))
    return rows, names, out


def job(a):
    from orbits import first_finish, group
    text, g, name, size, pair, seed, cap = a
    rows, names = group(text)
    ident = [i for i, nm in enumerate(names) if nm == ("1234567", False)][0]
    t0 = time.time()
    try:
        r = first_finish(text, [rows[ident], rows[g]], pair, cap, seed)
    except ValueError:                      # the map does not keep the barred pair
        return None
    out = dict(route=text, map=name, conjugates=size, barred=[s + 1 for s in pair], seed=seed, cap=cap,
               result=r["result"], steps=r["steps"], seconds=round(time.time() - t0, 1))
    if r["result"] == "works":
        out["loops"] = r["loops"]
    return out


if __name__ == "__main__":
    out, cap, procs = sys.argv[1], int(float(sys.argv[2])), int(sys.argv[4])
    lo, hi = (int(x) for x in sys.argv[3].split("-"))
    done = set()
    if os.path.exists(out):
        for x in open(out):
            r = json.loads(x)
            done.add((r["route"], r["map"], tuple(r["barred"]), r["seed"]))
    text, only = sys.argv[5], set(sys.argv[6:])
    rows, names, reps = groups_of_two(text)
    assert only <= {name for _, name, _ in reps}, "no class of two maps has that representative"
    jobs = []
    for seed in range(lo, hi + 1):
        for g, name, size in reps:
            if only and name not in only:
                continue
            for pair in itertools.combinations(range(7), 2):
                if (text, name, tuple(s + 1 for s in pair), seed) not in done:
                    jobs.append((text, g, name, size, pair, seed, cap))
    print("to do", len(jobs), flush=True)
    t0, n, tally = time.time(), 0, {}
    with open(out, "a") as f, Pool(procs) as pool:
        for r in pool.imap_unordered(job, jobs, chunksize=4):
            n += 1
            if r is not None:
                f.write(json.dumps(r) + "\n")
                f.flush()
                tally[(r["map"], r["result"])] = tally.get((r["map"], r["result"]), 0) + 1
            if n % 200 == 0:
                print(n, "of", len(jobs), sorted(tally.items()), round(time.time() - t0), "s", flush=True)
    print("done", sorted(tally.items()), round(time.time() - t0), "s", flush=True)
