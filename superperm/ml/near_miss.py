"""Near-miss n=7 kernels: one-edit variants of the kernels known to complete.

python -m superperm.ml.near_miss --out results/near_miss_n7.csv
For every distinct kernel in data/corpus/corpus.jsonl, try every single edit:
change one digit, insert a digit, delete a digit, flip one join between weight 3
and weight 4, or trim a digit off either end. Variants that are valid kernels
(no repeated 1-cycle, 1-cycle count right) are checked with the tree solver.
Rows: family (the base kernel), digits, edit, score, cycles, label, quick, seconds.
"""
from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import os
import time

from ..complete_tree import complete_tree
from ..kernel import make_kernel
from .features import masks, quick_infeasible


def tokens(k: str):
    """Split a kernel text into digits and joins: [(digit, join_after)] with join '' or '-'."""
    out = []
    for ch in k:
        if ch == "-":
            out[-1] = (out[-1][0], "-")
        else:
            out.append((ch, ""))
    return out


def text(toks):
    s = "".join(d + j for d, j in toks)
    return s.rstrip("-")


def edits(k: str):
    t = tokens(k)
    for i in range(len(t)):
        for d in "123456":
            if d != t[i][0]:
                yield f"set{i}={d}", text(t[:i] + [(d, t[i][1])] + t[i + 1:])
        yield f"del{i}", text(t[:i] + t[i + 1:])
        if i < len(t) - 1:
            yield f"flip{i}", text(t[:i] + [(t[i][0], "" if t[i][1] else "-")] + t[i + 1:])
    for i in range(len(t) + 1):
        for d in "123456":
            yield f"ins{i}={d}", text(t[:i] + [(d, "")] + t[i:])


def solve(args):
    family, digits, edit, seconds = args
    k = make_kernel(digits, 0, 7)
    q = quick_infeasible(*masks(k), 7)
    if q:
        return family, digits, edit, k.score, len(k.cycles), "infeasible", q, 0.0
    status, _, _, used = complete_tree(k, seconds=seconds, workers=1)
    return family, digits, edit, k.score, len(k.cycles), status, "", used


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default="data/corpus/corpus.jsonl")
    ap.add_argument("--seconds", type=float, default=60.0)
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    with open(a.corpus) as f:
        bases = sorted({json.loads(line)["kernel"] for line in f})
    jobs, seen = [], set()
    for b in bases:
        jobs.append((b, b, "base"))
        seen.add(b)
        for e, v in edits(b):
            if v in seen or not v:
                continue
            k = make_kernel(v, 0, 7)
            if k is None or (720 - len(k.cycles)) % 5:
                continue
            seen.add(v)
            jobs.append((b, v, e))
    print(len(bases), "base kernels,", len(jobs), "valid kernels to check", flush=True)
    done = set()
    if os.path.exists(a.out):
        with open(a.out) as f:
            done = {r["digits"] for r in csv.DictReader(f)}
    todo = [(b, v, e, a.seconds) for b, v, e in jobs if v not in done]
    t0 = time.time()
    with open(a.out, "a", newline="") as f, mp.Pool(a.procs) as pool:
        w = csv.writer(f)
        if not done:
            w.writerow(["family", "digits", "edit", "score", "cycles", "label", "quick", "seconds"])
        for i, row in enumerate(pool.imap_unordered(solve, todo)):
            w.writerow(row)
            f.flush()
            if (i + 1) % 50 == 0:
                print(i + 1, "of", len(todo), round(time.time() - t0), "s", flush=True)
    print("done", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
