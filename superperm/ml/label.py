"""Label kernels as completable or not with the exact tree solver.

python -m superperm.ml.label --n 6 --max-digits 12 --per-bucket 400 --out results/labels_n6.csv
Kernels are sampled evenly over (score, number of digits) so short and long,
good and bad kernels all appear. Each row: n, digits, score, cycles, label
(solved / infeasible / timeout), quick-check reason, seconds.
"""
from __future__ import annotations

import argparse
import collections
import csv
import multiprocessing as mp
import os
import random
import time

from ..complete_tree import complete_tree
from ..kernel import make_kernel
from ..kernel_search import search
from .features import masks, quick_infeasible
from .sample_kernels import random_kernels


def _solve(args):
    n, digits, seconds = args
    k = make_kernel(digits, 0, n)
    in_kernel, usable = masks(k)
    quick = quick_infeasible(in_kernel, usable, n)
    if quick:
        return n, digits, k.score, len(k.cycles), "infeasible", quick, 0.0
    status, _, _, used = complete_tree(k, seconds=seconds, workers=1, max_depth=200)
    return n, digits, k.score, len(k.cycles), status, "", used


def sample(n, max_digits, per_bucket, min_score, seed):
    rng = random.Random(seed)
    buckets = collections.defaultdict(list)
    seen = collections.Counter()
    for score, d in search(n=n, min_score=min_score, max_digits=max_digits):
        key = (score, len(d))
        seen[key] += 1
        b = buckets[key]
        if len(b) < per_bucket:          # reservoir sampling per bucket
            b.append(d)
        else:
            j = rng.randrange(seen[key])
            if j < per_bucket:
                b[j] = d
    return [d for b in buckets.values() for d in b]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--max-digits", type=int, default=12)
    ap.add_argument("--min-score", type=int, default=-16)
    ap.add_argument("--per-bucket", type=int, default=400)
    ap.add_argument("--seconds", type=float, default=30.0)
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--random-lengths", type=int, nargs=3, metavar=("LO", "HI", "PER_LENGTH"))
    ap.add_argument("--top-first", type=float, default=0.6)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.random_lengths:
        # long kernels at n=7: random depth-first samples of each length, keeping only those that pass the
        # cheap checks (most random long kernels leave some 1-cycle with no usable 2-cycle)
        kernels = []
        lo, hi, per_len = a.random_lengths
        for length in range(lo, hi + 1):
            got = 0
            for _, d in random_kernels(a.n, per_len * 40, -10**6, max_digits=length, min_digits=length,
                                       seed=a.seed * 1000 + length, top_first=a.top_first,
                                       nodes_per_restart=3000, per_restart=1):
                k = make_kernel(d, 0, a.n)
                if quick_infeasible(*masks(k), a.n) is None:
                    kernels.append(d)
                    got += 1
                    if got >= per_len:
                        break
            print("length", length, "kept", got, flush=True)
    else:
        kernels = sample(a.n, a.max_digits, a.per_bucket, a.min_score, a.seed)
    done = set()
    if os.path.exists(a.out):                     # resume: keep rows already written
        with open(a.out) as f:
            done = {r["digits"] for r in csv.DictReader(f)}
    kernels = [d for d in kernels if d not in done]
    print(f"{len(kernels)} kernels to label ({len(done)} already done)", flush=True)
    t0 = time.time()
    with open(a.out, "a", newline="") as f, mp.Pool(a.procs) as pool:
        w = csv.writer(f)
        if not done:
            w.writerow(["n", "digits", "score", "cycles", "label", "quick", "seconds"])
        counts = collections.Counter()
        for i, row in enumerate(pool.imap_unordered(_solve, [(a.n, d, a.seconds) for d in kernels], chunksize=1)):
            w.writerow(row)
            counts[row[4]] += 1
            if (i + 1) % 1000 == 0:
                f.flush()
                print(i + 1, dict(counts), round(time.time() - t0), "s", flush=True)
    print("done", dict(counts), round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
