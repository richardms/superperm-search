"""Several different sets of loops for every working kernel of a split, found by the exact solver with different
random orders. Kernels with many known solutions keep up to `keep` of the stored ones as well.
usage: make_solutions.py OUT.jsonl SEEDS KEEP PROCESSES [SPLIT ...]"""
import collections
import json
import multiprocessing as mp
import random
import sys
from functools import partial

from common import DATA, Kernel, R, solve


def work(r, *, seeds):
    k, found = Kernel(r["route"], r["n"], r["entry"]), set()
    for seed in range(seeds if r["n"] == 6 else 2 * seeds):
        s = solve(k, seed=seed + 1, cap=2_000_000, check=False)
        if s[0] == "works":
            found.add(tuple(s[1]))
    return r["id"], sorted(found)


if __name__ == "__main__":
    out, seeds, keep, procs = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    splits = sys.argv[5:] or ("train", "val")
    routes = [r for r in R.read(DATA / "routes.jsonl.gz") if r["kind"] == "kernel" and r["label"] == "works" and r["split"] in splits]
    if not routes:
        raise SystemExit(f"No working kernels for splits {splits}")
    stored = collections.defaultdict(list)
    for s in R.read(DATA / "solutions.jsonl.gz"):
        stored[s["route"]].append(tuple(s["loops"]))
    rng = random.Random(0)
    with mp.Pool(procs) as pool, open(out, "w") as f:
        for i, (rid, found) in enumerate(pool.imap_unordered(partial(work, seeds=seeds), routes, chunksize=16)):
            old = stored[rid]
            sols = sorted(set(found) | set(rng.sample(old, min(keep, len(old)))))
            f.write(json.dumps(dict(route=rid, loops=sols)) + "\n")
            if i % 2000 == 0:
                print(i, len(routes), flush=True)
