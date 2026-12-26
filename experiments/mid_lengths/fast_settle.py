"""The exact search of `settle` (superperm/forest.py) with a faster set-up, for long lists of main paths.

`settle` spends most of its time on a short main path building its tables in Python and shuffling them; the
search itself is `forest._search`.  `fast_settle` builds the same options (every whole 2-cycle with at most one
1-cycle on the main path and none of the main path's own 2-letter steps, hung from that 1-cycle, or from any of
its six if it has none) with numpy, in a fixed order, and runs the same search: "dead" is a proof as in settle
(the search ran to its end), "works" is checked by build_string, "open" means CAP steps were reached.  Only the
order differs, so a main path can be dead for one and open for the other at the same cap.  About six times
faster than settle on main paths of 41 to 48 rows (issue 147).

    python experiments/mid_lengths/fast_settle.py IN.jsonl OUT.jsonl PROCS CAP

Main paths already in OUT are skipped.
"""
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.forest import _search  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import build_string, lay  # noqa: E402

N, NB = 7, 5
T = tables(N)
TC = np.asarray(T.tc_cycles, np.int32)                  # 840 x 6
NR = T.n_cycles
OPT_Q = np.repeat(np.arange(TC.shape[0], dtype=np.int32), 6)
OPT_HANG = TC.reshape(-1)
_others = np.array([[j for j in range(6) if j != i] for i in range(6)], np.int32)
OPT_BRINGS = TC[:, _others].reshape(-1, 5)              # option 6q+i: hang member i, brings the other five
PRIO = np.random.default_rng(0).permutation(NR).astype(np.int32)


def fast_settle(text, cap):
    k = lay(text, N, 0)
    on = np.zeros(NR, bool)
    on[k.cycles] = True
    if (NR - len(k.cycles)) % NB:
        return "dead", None, 0
    hits = on[TC].sum(axis=1)
    hits[sorted(k.forbidden)] = 99
    usable = hits <= 1
    sel = usable[OPT_Q] & ((hits[OPT_Q] == 0) | on[OPT_HANG])
    if not sel.any():
        return "dead", None, 0
    hang = np.ascontiguousarray(OPT_HANG[sel])
    brings = np.ascontiguousarray(OPT_BRINGS[sel])
    use = OPT_Q[sel]
    flat = brings.reshape(-1)
    order = np.argsort(flat, kind="stable")
    rn = np.bincount(flat, minlength=NR).astype(np.int32)
    ro = np.full((NR, max(int(rn.max()), 1)), -1, np.int32)
    starts = np.concatenate(([0], np.cumsum(rn)[:-1]))
    cs = flat[order]
    ro[cs, np.arange(len(order)) - starts[cs]] = (order // NB).astype(np.int32)
    sol = np.zeros(NR, np.int32)
    d, nodes = _search(hang, brings, ro, rn, on, PRIO, cap, sol, NB)
    if d == -2:
        return "open", None, int(nodes)
    if d == -1:
        return "dead", None, int(nodes)
    loops = sorted({int(use[o]) for o in sol[:d]})
    if build_string(text, loops, N, 0) is None:
        return "error", None, int(nodes)
    return "works", loops, int(nodes)


def one(job):
    r, cap = job
    t0 = time.time()
    res, loops, nodes = fast_settle(r["route"], cap)
    out = dict(route=r["route"], rows=r["rows"], value=r["value"], tool="settle", result=res, steps=nodes)
    if res == "works":
        out.update(loops=loops, length=len(build_string(r["route"], loops, N, 0)))
    out["seconds"] = round(time.time() - t0, 4)
    return out


if __name__ == "__main__":
    inp, outp, procs, cap = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    done = {json.loads(x)["route"] for x in open(outp)} if os.path.exists(outp) else set()
    jobs = [(r, cap) for r in map(json.loads, open(inp)) if r["route"] not in done]
    print(len(jobs), "to decide", flush=True)
    count, t0 = {}, time.time()
    with Pool(procs) as pool, open(outp, "a") as fh:
        for i, r in enumerate(pool.imap_unordered(one, jobs, chunksize=200)):
            fh.write(json.dumps(r) + "\n")
            count[r["result"]] = count.get(r["result"], 0) + 1
            if r["result"] in ("works", "error"):
                print(r["result"].upper(), r["value"], r["rows"], r["route"], r.get("length"), flush=True)
            if (i + 1) % 100000 == 0:
                fh.flush()
                print(i + 1, count, round(time.time() - t0), "s", flush=True)
    print("done", count, round(time.time() - t0), "s", flush=True)
