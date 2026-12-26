"""The SAT finisher (experiments/sat_finish/satfin.py, any finish) on a list of main paths, in the list's order
(issue 151). Each result is written and flushed at once, so a long run can be stopped and started again.

    python experiments/wall/wall_sat.py IN.jsonl OUT.jsonl PROCS SECONDS

IN has one main path per line (`route`, `rows`, optional `est` from tree_size.py, copied to OUT). OUT gets
`result` (dead / open / works), `seconds`, `conflicts` and `limit`; for works, `loops` and the string's `length`.
Main paths already in OUT are skipped.
"""
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "sat_finish"))
from superperm.routes import build_string  # noqa: E402


def one(job):
    from satfin import finish
    r, seconds = job
    t0 = time.time()
    s = finish(r["route"], "full", seconds)
    out = dict(route=r["route"], rows=r["rows"], tool="sat", limit=seconds, result=s["result"],
               conflicts=s.get("conflicts"))
    if "est" in r:
        out["est"] = r["est"]
    if s["result"] == "works":
        w = build_string(r["route"], s["loops"], 7, 0)
        out.update(loops=[int(q) for q in s["loops"]], length=len(w) if w else None)
    out["seconds"] = round(time.time() - t0, 2)
    return out


if __name__ == "__main__":
    inp, outp, procs, seconds = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
    done = {json.loads(x)["route"] for x in open(outp)} if os.path.exists(outp) else set()
    jobs = [(r, seconds) for r in map(json.loads, open(inp)) if r["route"] not in done]
    print(len(jobs), "to decide", flush=True)
    count, t0 = {}, time.time()
    with Pool(procs) as pool, open(outp, "a") as fh:
        for i, r in enumerate(pool.imap_unordered(one, jobs, chunksize=1)):
            fh.write(json.dumps(r) + "\n")
            fh.flush()
            count[r["result"]] = count.get(r["result"], 0) + 1
            if r["result"] == "works":
                print("WORKS", r["rows"], r["route"], r.get("length"), flush=True)
            if (i + 1) % 50 == 0:
                print(i + 1, count, round(time.time() - t0), "s", flush=True)
    print("done", count, round(time.time() - t0), "s", flush=True)
