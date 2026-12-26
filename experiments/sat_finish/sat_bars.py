"""The clause-learning finisher with one symbol barred in added loops, over a list of main paths.

In every published string of 5,905 one symbol never hops (docs/never_hop.md).  Barring a symbol takes its loops
out of the problem, which makes it smaller and much easier to decide.  For every main path of IN.jsonl each
symbol is barred in turn; on a main path that is its own mirror image two symbols that the mirror renaming
swaps give the same case read backwards, so only one of them is run.
The bar leaves the main path unchanged. A negative result rules out all finishes without added loops
of that symbol. For a positive result check the string before concluding that the symbol never hops.

usage: sat_bars.py IN.jsonl OUT.jsonl SECONDS [PROCS 1] [SOLVER cadical195]
OUT: one line per main path and barred symbol (`never_hop`, one-based loop bar); cases already there are skipped.
"""
from __future__ import annotations

import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "experiments" / "mirror_finish"))
sys.path.insert(0, str(ROOT))
import satfin  # noqa: E402


def symbols_to_bar(text: str, n: int = 7) -> list[int]:
    """Symbols (from 0) to bar, one from every pair that the mirror renaming swaps."""
    from mirror import setup
    D, _ = setup(text, n)
    if D is None:
        return list(range(n))
    rel = [int(ch) - 1 for ch in D["relabel"]]
    return [z for z in range(n) if z <= rel[z]]


def one(job):
    from superperm.evaluator import is_superpermutation
    from superperm.routes import build_string
    text, z, seconds, name = job
    hm, on, use = satfin.full(text, (z,))
    r = dict(route=text, never_hop=[z + 1], mode="full", **satfin.sat_finish(hm, on, seconds, name))
    if r["result"] == "works":
        loops = sorted(int(use[o]) for o in r.pop("chosen"))
        w = build_string(text, loops, 7, 0)
        assert w and is_superpermutation(w, 7)
        r.update(loops=loops, length=len(w), string=w)
    return r


if __name__ == "__main__":
    src, out, seconds = sys.argv[1], sys.argv[2], float(sys.argv[3])
    procs = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    name = sys.argv[5] if len(sys.argv) > 5 else "cadical195"
    done = set()
    if os.path.exists(out):
        for x in open(out):
            r = json.loads(x)
            done.add((r["route"], r["never_hop"][0]))
    jobs, seen = [], set()
    for x in open(src):
        text = json.loads(x)["route"]
        for z in symbols_to_bar(text):
            if (text, z + 1) not in done and (text, z) not in seen:
                seen.add((text, z))
                jobs.append((text, z, seconds, name))
    t0, tally = time.time(), {}
    with mp.Pool(procs) as pool, open(out, "a") as f:
        for i, r in enumerate(pool.imap_unordered(one, jobs), 1):
            f.write(json.dumps(r) + "\n")
            f.flush()
            tally[r["result"]] = tally.get(r["result"], 0) + 1
            if r["result"] == "works":
                print("WORKS", r["route"], r["never_hop"], r["length"], flush=True)
            print(i, "of", len(jobs), tally, round(time.time() - t0), "s", flush=True)
