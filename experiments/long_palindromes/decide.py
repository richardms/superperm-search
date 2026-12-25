"""Every listed main path that passes the first test: can it be finished with whole 2-cycles?

    python experiments/long_palindromes/decide.py OUT.jsonl PROCS CAP SAT_SECONDS IN.jsonl [IN.jsonl ...]

Each main path goes to the exact finisher `settle` (superperm/forest.py) with CAP steps; what it leaves open goes
to the SAT finisher (experiments/sat_finish/satfin.py, needs PySAT) for SAT_SECONDS (0: not at all).  "dead" is a
proof that no set of whole 2-cycles finishes the main path; "works" comes with the loops of one finish and the
length of the checked string.  Main paths already in OUT are skipped.
"""
from __future__ import annotations

import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "sat_finish"))
sys.path.insert(0, str(ROOT / "experiments" / "mirror_finish"))

from superperm.forest import settle  # noqa: E402
from superperm.routes import build_string  # noqa: E402


def one(job):
    r, cap, seconds = job
    t0 = time.time()
    res, loops, nodes = settle(r["route"], 7, 0, cap)
    out = dict(route=r["route"], rows=r["rows"], value=r["value"], tool="settle", result=res, steps=int(nodes))
    if res == "open" and seconds > 0:
        from satfin import finish
        s = finish(r["route"], "full", seconds)
        out.update(tool="sat", result=s["result"], conflicts=s.get("conflicts"))
        loops = s.get("loops")
    if out["result"] == "works":
        w = build_string(r["route"], loops, 7, 0)
        out.update(loops=[int(q) for q in loops], length=len(w))
    out["seconds"] = round(time.time() - t0, 2)
    return out


if __name__ == "__main__":
    out, procs, cap, seconds = sys.argv[1], int(sys.argv[2]), int(float(sys.argv[3])), float(sys.argv[4])
    done = {json.loads(x)["route"] for x in open(out)} if os.path.exists(out) else set()
    jobs = []
    for f in sys.argv[5:]:
        for line in open(f):
            r = json.loads(line)
            if r.get("first_test", True) and r["route"] not in done:
                done.add(r["route"])
                jobs.append((r, cap, seconds))
    jobs.sort(key=lambda j: (-j[0]["value"], j[0]["rows"]))
    print(len(jobs), "main paths to decide", flush=True)
    count, t0 = {}, time.time()
    with Pool(procs) as pool, open(out, "a") as fh:
        for i, r in enumerate(pool.imap_unordered(one, jobs, chunksize=20)):
            fh.write(json.dumps(r) + "\n")
            count[r["result"]] = count.get(r["result"], 0) + 1
            if r["result"] != "dead":
                print(r["result"].upper(), r["value"], r["rows"], r["route"], r.get("length"), flush=True)
            if (i + 1) % 5000 == 0:
                fh.flush()
                print(i + 1, count, round(time.time() - t0), "s", flush=True)
    print("done", count, round(time.time() - t0), "s", flush=True)
