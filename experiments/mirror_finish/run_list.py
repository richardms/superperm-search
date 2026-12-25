"""Run finish.py over a list of main paths, several at a time.  Results are appended to OUT, so a run can be
resumed, and a later run with a larger CAP redoes only the cases still open.

usage: run_list.py IN.jsonl OUT.jsonl CAP [PROCS] [SEED] [MAXROWS] [BARS 0|1|2] [MINROWS]
       BARS: how many symbols are barred from hopping (0 = plain mirror pairs, default 1)
"""
from __future__ import annotations

import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def previous_runs(lines, bars):
    """Keep a decision or the highest open limit for each case in this family."""
    by_route = {}
    for line in lines:
        r = json.loads(line)
        still = tuple(r.get("still") or ())
        # Setup refusals precede case selection and apply to every bar family.
        if r["result"] in ("open", "works", "dead") and len(still) != bars:
            continue
        mine = by_route.setdefault(r["route"], {})
        old = mine.get(still)
        limit = r.get("cap", 0)
        if old is None or (old[0] == "open" and (r["result"] != "open" or limit > old[1])):
            mine[still] = (r["result"], limit)
    return by_route


def job(args):
    text, symbols, cap, seed, bars = args
    from finish import finish
    return finish(text, cap, seed, symbols, bars=bars)


if __name__ == "__main__":
    src, out, cap = sys.argv[1], sys.argv[2], int(float(sys.argv[3]))
    procs = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    seed = int(sys.argv[5]) if len(sys.argv) > 5 else 0
    maxrows = int(sys.argv[6]) if len(sys.argv) > 6 else 999
    bars = int(sys.argv[7]) if len(sys.argv) > 7 else 1
    minrows = int(sys.argv[8]) if len(sys.argv) > 8 else 0
    by_route = {}
    if os.path.exists(out):
        with open(out) as f:
            by_route = previous_runs(f, bars)
    todo = []
    for line in open(src):
        r = json.loads(line)
        if r["rows"] > maxrows or r["rows"] < minrows:
            continue
        mine = by_route.get(r["route"])
        if not mine:
            todo.append((r["route"], None, cap, seed, bars))
        else:
            again = [tuple(z - 1 for z in k) for k, v in mine.items() if v[0] == "open" and v[1] < cap]
            if again:
                todo.append((r["route"], again, cap, seed, bars))
    todo.sort(key=lambda a: -len(a[0]))            # long paths first: they are decided fastest
    print("to do", len(todo), flush=True)
    t0, stats = time.time(), {}
    with Pool(procs) as pool, open(out, "a") as f:
        for i, recs in enumerate(pool.imap_unordered(job, todo), 1):
            for rec in recs:
                rec["cap"] = cap
                stats[rec["result"]] = stats.get(rec["result"], 0) + 1
                f.write(json.dumps(rec) + "\n")
                if rec["result"] == "works":
                    print("WORKS", rec["route"], "still", rec["still"], "length", rec["length"], "mirror", rec["mirror"],
                          "nodes", rec["nodes"], flush=True)
            f.flush()
            if i % 20 == 0:
                print(i, "of", len(todo), stats, round(time.time() - t0), "s", flush=True)
    print("done", stats, round(time.time() - t0), "s", flush=True)
