"""Overnight sweep: re-solve regions of every known 5,905 string, looking for a 5,904.

Usage:
    python experiments/resolve_sweep.py --strings data/known/5905 --out results/resolve_sweep \
        --hours 9 --processes 2 --workers 4 --size 80 --seeds 20 --seconds 90

For each string and each of `--seeds` regions (about `--size` 1-cycles each, seeded so that together
they spread over all 720 1-cycles), the region is freed and re-solved exactly. Every result is appended
to <out>/log.jsonl, so the sweep can be stopped and restarted. Any string shorter than the input is
verified twice and written to <out>/SHORTER_<length>_<n>.txt.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import time
from itertools import permutations
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from superperm import evaluate, hamiltonian_route, route_length, route_to_string  # noqa: E402
from superperm.resolve import region_around, resolve_region  # noqa: E402


def job(args):
    path, seed_cycle, size, seconds, workers, max_weight, deadline, rng_seed = args
    if time.time() + seconds > deadline:
        return None
    text = "".join(Path(path).read_text().split())
    route = hamiltonian_route(text)
    rng = np.random.default_rng(rng_seed)
    free = region_around(route, seed_cycle, size, 7, rng)
    res = resolve_region(route, free, 7, max_weight=max_weight, seconds=seconds, workers=workers, seed=rng_seed)
    row = {"file": os.path.basename(path), "seed_cycle": seed_cycle, "size": size, "status": res.status,
           "length": res.length, "start_length": route_length(route), "proved": res.proved_optimal,
           "freed": res.freed, "fragments": res.fragments, "seconds": res.seconds}
    shorter = None
    if res.status == "improved":
        s = route_to_string(res.route)
        ok1 = evaluate(s).valid
        ok2 = all("".join(p) in s for p in permutations("1234567"))
        row["verified"] = bool(ok1 and ok2)
        shorter = s
    return row, shorter


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strings", required=True, help="folder of .txt files, one string each")
    ap.add_argument("--out", required=True)
    ap.add_argument("--hours", type=float, required=True)
    ap.add_argument("--processes", type=int, default=2)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--size", type=int, default=80)
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--seconds", type=float, default=90)
    ap.add_argument("--max-weight", type=int, default=4)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    log = out / "log.jsonl"
    done = set()
    if log.exists():
        for line in log.read_text().splitlines():
            r = json.loads(line)
            done.add((r["file"], r["seed_cycle"], r["size"]))
    files = sorted(glob.glob(os.path.join(args.strings, "*.txt")))
    deadline = time.time() + args.hours * 3600
    rng = np.random.default_rng(12345)
    jobs = []
    for round_ in range(args.seeds):                 # round-robin: every string gets a region before any gets two
        for path in files:
            seed_cycle = int(rng.integers(720))
            key = (os.path.basename(path), seed_cycle, args.size)
            if key not in done:
                jobs.append((path, seed_cycle, args.size, args.seconds, args.workers, args.max_weight, deadline,
                             int(rng.integers(1 << 30))))
    print(f"{len(files)} strings, {len(jobs)} regions to do, {len(done)} already done", flush=True)
    counts = {}
    found = 0
    with Pool(args.processes) as pool:
        for result in pool.imap_unordered(job, jobs):
            if result is None:
                continue
            row, shorter = result
            with log.open("a") as f:
                f.write(json.dumps(row) + "\n")
            counts[row["status"]] = counts.get(row["status"], 0) + 1
            if shorter is not None:
                found += 1
                (out / f"SHORTER_{row['length']}_{found}.txt").write_text(shorter + "\n")
                print("SHORTER STRING FOUND", row, flush=True)
            if sum(counts.values()) % 25 == 0:
                print(time.strftime("%H:%M:%S"), counts, flush=True)
    print("finished", counts, flush=True)


if __name__ == "__main__":
    main()
