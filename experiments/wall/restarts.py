"""Random restarts of our exact search on main paths it leaves open (issue 151).

The search of `fast_settle` (experiments/mid_lengths, the search of `settle` in superperm/forest.py) always takes
the uncovered 1-cycle with the fewest live options and breaks ties by a fixed order of the 1-cycles (PRIO, from
seed 0). Ties are common, and on some main paths another tie order ends the whole search within a few steps
(Codex's runs with other orders in #152). Here each main path gets the search again with the tie orders of seeds
1, 2, ..., SEEDS, each run with at most CAP steps, until one run ends. A run that ends is a proof whatever its
order: "dead" means the main path has no finish, "works" is checked by build_string. "open" means no run ended.

    python experiments/wall/restarts.py IN.jsonl OUT.jsonl PROCS SEEDS CAP

IN has one main path per line (`route`, `rows`). OUT gets `result`, `seed` and `steps` of the run that ended,
`tries` (runs made) and `total_steps`; for works, `loops` and `length`. Main paths already in OUT are skipped.
"""
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "mid_lengths"))
import fast_settle as fs  # noqa: E402
from superperm.forest import _search  # noqa: E402
from superperm.routes import build_string, lay  # noqa: E402


def tie_order(seed):
    """The tie order of a seed; seed 0 gives fast_settle's own PRIO."""
    return np.random.default_rng(seed).permutation(fs.NR).astype(np.int32)


def problem(text):
    """fast_settle's options for this main path: (hang, brings, ro, rn, on, use), or None if no finish fits."""
    k = lay(text, fs.N, 0)
    on = np.zeros(fs.NR, bool)
    on[k.cycles] = True
    if (fs.NR - len(k.cycles)) % fs.NB:
        return None
    hits = on[fs.TC].sum(axis=1)
    hits[sorted(k.forbidden)] = 99
    sel = (hits <= 1)[fs.OPT_Q] & ((hits[fs.OPT_Q] == 0) | on[fs.OPT_HANG])
    if not sel.any():
        return None
    hang = np.ascontiguousarray(fs.OPT_HANG[sel])
    brings = np.ascontiguousarray(fs.OPT_BRINGS[sel])
    flat = brings.reshape(-1)
    order = np.argsort(flat, kind="stable")
    rn = np.bincount(flat, minlength=fs.NR).astype(np.int32)
    ro = np.full((fs.NR, max(int(rn.max()), 1)), -1, np.int32)
    starts = np.concatenate(([0], np.cumsum(rn)[:-1]))
    cs = flat[order]
    ro[cs, np.arange(len(order)) - starts[cs]] = (order // fs.NB).astype(np.int32)
    return hang, brings, ro, rn, on, fs.OPT_Q[sel]


def restarts(text, seeds, cap, first=1):
    """-> dict(result, seed, steps, tries, total_steps[, loops, length]) for seeds first .. seeds."""
    p = problem(text)
    if p is None:
        return dict(result="dead", seed=None, steps=0, tries=0, total_steps=0)
    hang, brings, ro, rn, on, use = p
    total = 0
    for s in range(first, seeds + 1):
        sol = np.zeros(fs.NR, np.int32)
        d, nodes = _search(hang, brings, ro, rn, on, tie_order(s), cap, sol, fs.NB)
        total += int(nodes)
        if d == -2:
            continue
        out = dict(result="dead", seed=s, steps=int(nodes), tries=s - first + 1, total_steps=total)
        if d >= 0:
            loops = sorted({int(use[o]) for o in sol[:d]})
            w = build_string(text, loops, fs.N, 0)
            out.update(result="works" if w else "error", loops=loops, length=len(w) if w else None)
        return out
    return dict(result="open", seed=None, steps=None, tries=seeds - first + 1, total_steps=total)


def one(job):
    r, seeds, cap = job
    t0 = time.time()
    out = dict(route=r["route"], rows=r["rows"], tool="restarts", seeds=seeds, cap=cap,
               **restarts(r["route"], seeds, cap))
    out["seconds"] = round(time.time() - t0, 2)
    return out


if __name__ == "__main__":
    inp, outp, procs, seeds, cap = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    done = {json.loads(x)["route"] for x in open(outp)} if os.path.exists(outp) else set()
    jobs = [(r, seeds, cap) for r in map(json.loads, open(inp)) if r["route"] not in done]
    print(len(jobs), "to decide", flush=True)
    count, t0 = {}, time.time()
    with Pool(procs) as pool, open(outp, "a") as fh:
        for i, r in enumerate(pool.imap_unordered(one, jobs, chunksize=1)):
            fh.write(json.dumps(r) + "\n")
            fh.flush()
            count[r["result"]] = count.get(r["result"], 0) + 1
            if r["result"] in ("works", "error"):
                print(r["result"].upper(), r["rows"], r["route"], r.get("length"), flush=True)
            if (i + 1) % 50 == 0:
                print(i + 1, count, round(time.time() - t0), "s", flush=True)
    print("done", count, round(time.time() - t0), "s", flush=True)
