"""Every finish with a prescribed symmetry group, for every class of subgroups of the maps of a main path.

usage: run_groups.py OUT.jsonl CAP MOST PROCS MINORDER MAXORDER ROUTE [ROUTE ...]
One line per (main path, class of subgroups): the group, the verdict, every finish found (lists of loops).
Lines already in OUT with a final verdict ("complete", or a reason why the group cannot be used) are kept;
a class that stopped at a limit is run again when CAP or MOST is larger.
"""
from __future__ import annotations

import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def job(a):
    from orbits import conjugacy_classes, describe, group, invariant_finishes, subgroups
    text, which, cap, most = a
    rows, names = group(text)
    subs, mult = subgroups(rows)
    K, size = conjugacy_classes(subs, mult, len(rows))[which]
    t0 = time.time()
    r = invariant_finishes(text, [rows[i] for i in K], cap, most)
    d = describe([names[i] for i in K])
    return dict(route=text, group_order=len(rows), order=d["order"], reversing=d["reversing"], conjugates=size,
                maps=[f"{nm}{'r' if rev else ''}" for nm, rev, _ in d["maps"]],
                cycle_types=sorted({ct for _, _, ct in d["maps"]}), result=r["result"], cap=cap, most=most,
                steps=r["steps"], loop_orbits=r.get("loop_orbits"), node_orbits_off=r.get("node_orbits_off"),
                finishes=r["finishes"], seconds=round(time.time() - t0, 1))


if __name__ == "__main__":
    from orbits import conjugacy_classes, group, subgroups
    out, cap, most, procs = sys.argv[1], int(float(sys.argv[2])), int(sys.argv[3]), int(sys.argv[4])
    lo, hi = int(sys.argv[5]), int(sys.argv[6])
    done = {}
    if os.path.exists(out):
        for x in open(out):
            r = json.loads(x)
            key = (r["route"], tuple(r["maps"]))
            final = r["result"] not in ("step limit", "stopped at MOST") or (r["cap"] >= cap and r["most"] >= most)
            if final or key not in done:
                done[key] = (final, x)
    jobs = []
    for text in sys.argv[7:]:
        rows, names = group(text)
        subs, mult = subgroups(rows)
        for which, (K, size) in enumerate(conjugacy_classes(subs, mult, len(rows))):
            if lo <= len(K) <= hi:
                key = (text, tuple(f"{names[i][0]}{'r' if names[i][1] else ''}" for i in K))
                if not done.get(key, (False,))[0]:
                    jobs.append((text, which, cap, most))
    print("to do", len(jobs), flush=True)
    t0 = time.time()
    with open(out, "a") as f, Pool(procs) as pool:
        for r in pool.imap_unordered(job, jobs):
            f.write(json.dumps(r) + "\n")
            f.flush()
            print(r["route"][:40], "order", r["order"], "rev", r["reversing"], r["result"], "finishes", len(r["finishes"]),
                  "steps", r["steps"], r["seconds"], "s", flush=True)
    print("done", round(time.time() - t0), "s", flush=True)
