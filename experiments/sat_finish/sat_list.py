"""Run the clause-learning finisher (satfin.py) over a list of main paths.

Every line of IN.jsonl needs `route`.  One line per main path is appended to OUT.jsonl as soon as it is
decided or its time is up; main paths that OUT.jsonl already holds in the same mode are skipped, so a stopped run
can be started again.  "dead" is a proof that the main path has no finish (mode full) or no finish that is its own
mirror image (mode pairs), so a line of one mode does not stand in for the other; "open" means the time ran out.

usage: sat_list.py IN.jsonl OUT.jsonl SECONDS [PROCS 1] [MODE full] [SOLVER cadical195]
"""
from __future__ import annotations

import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from satfin import finish  # noqa: E402


def one(job):
    text, mode, seconds, name = job
    try:
        return finish(text, mode, seconds, name)
    except ValueError as e:                      # pairs mode on a main path that is not its own mirror image
        return dict(route=text, mode=mode, result=str(e), seconds=0.0, solves=0, cuts=0, conflicts=0)


def to_do(src, out, mode):
    """The main paths of `src`, each once and in the order of the file, that `out` does not hold in this mode."""
    done = set()
    if os.path.exists(out):
        done = {r["route"] for r in map(json.loads, open(out)) if r["mode"] == mode}
    return [r for r in dict.fromkeys(json.loads(x)["route"] for x in open(src)) if r not in done]


if __name__ == "__main__":
    src, out, seconds = sys.argv[1], sys.argv[2], float(sys.argv[3])
    procs = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    mode = sys.argv[5] if len(sys.argv) > 5 else "full"
    name = sys.argv[6] if len(sys.argv) > 6 else "cadical195"
    routes = to_do(src, out, mode)
    t0, tally = time.time(), {}
    with mp.Pool(procs) as pool, open(out, "a") as f:
        for i, r in enumerate(pool.imap_unordered(one, [(r, mode, seconds, name) for r in routes]), 1):
            f.write(json.dumps(r) + "\n")
            f.flush()
            tally[r["result"]] = tally.get(r["result"], 0) + 1
            if r["result"] == "works":
                print("WORKS", r["route"], r["length"], flush=True)
            print(i, "of", len(routes), tally, round(time.time() - t0), "s", flush=True)
