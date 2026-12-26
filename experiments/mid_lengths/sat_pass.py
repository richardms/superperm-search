"""The SAT finisher (experiments/sat_finish/satfin.py, any finish) on every main path of a list (issue 147).

    python experiments/mid_lengths/sat_pass.py IN.jsonl OUT.jsonl PROCS SECONDS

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

SECONDS = float(sys.argv[4])


def one(r):
    from satfin import finish
    t0 = time.time()
    s = finish(r["route"], "full", SECONDS)
    out = dict(route=r["route"], rows=r["rows"], value=r["value"], tool="sat", result=s["result"],
               conflicts=s.get("conflicts"))
    if s["result"] == "works":
        w = build_string(r["route"], s["loops"], 7, 0)
        out.update(loops=[int(q) for q in s["loops"]], length=len(w) if w else None)
    out["seconds"] = round(time.time() - t0, 2)
    return out


if __name__ == "__main__":
    inp, outp, procs = sys.argv[1], sys.argv[2], int(sys.argv[3])
    done = {json.loads(x)["route"] for x in open(outp)} if os.path.exists(outp) else set()
    jobs = [r for r in map(json.loads, open(inp)) if r["route"] not in done]
    print(len(jobs), "to decide", flush=True)
    count, t0 = {}, time.time()
    with Pool(procs) as pool, open(outp, "a") as fh:
        for i, r in enumerate(pool.imap_unordered(one, jobs, chunksize=4)):
            fh.write(json.dumps(r) + "\n")
            count[r["result"]] = count.get(r["result"], 0) + 1
            if r["result"] != "dead":
                print(r["result"].upper(), r["rows"], r["route"], r.get("length"), flush=True)
            if (i + 1) % 2000 == 0:
                fh.flush()
                print(i + 1, count, round(time.time() - t0), "s", flush=True)
    print("done", count, round(time.time() - t0), "s", flush=True)
