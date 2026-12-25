"""More strings on main paths that are known to work: the same barred symbols, other random orders of the search.

usage: more_seeds.py STRINGS.jsonl OUT.jsonl SEEDS CAP [PROCS]
For every (main path, barred symbols) of STRINGS.jsonl run seeds 1..SEEDS (or FIRST-LAST when SEEDS is written
like 41-240); different seeds mostly give different finishes.  Results in the format of run_list.py, so collect.py reads them.
"""
from __future__ import annotations

import json
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def job(args):
    text, zs, cap, seed = args
    from finish import finish
    recs = finish(text, cap, seed, [zs])
    for r in recs:
        r["seed"] = seed
    return recs


if __name__ == "__main__":
    src, out, cap = sys.argv[1], sys.argv[2], int(float(sys.argv[4]))
    first, _, last = sys.argv[3].rpartition("-")
    first, last = int(first or 1), int(last)
    procs = int(sys.argv[5]) if len(sys.argv) > 5 else 4
    cases = sorted({(r["route"], tuple(z - 1 for z in r["never_hop"])) for r in map(json.loads, open(src))})
    todo = [(text, zs, cap, seed) for seed in range(first, last + 1) for text, zs in cases]
    found = 0
    with Pool(procs) as pool, open(out, "w") as f:
        for recs in pool.imap_unordered(job, todo):
            for rec in recs:
                found += rec["result"] == "works"
                f.write(json.dumps(rec) + "\n")
            f.flush()
    print("cases", len(cases), "runs", len(todo), "finished", found)
