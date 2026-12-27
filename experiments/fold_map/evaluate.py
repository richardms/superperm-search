"""Exact solver steps and time on held-out kernels, with the loops tried in different orders.
usage: evaluate.py OUT.jsonl N SPLIT LABEL COUNT CAP NET.pt [NET.pt ...]
orders: random (all options ranked once at random), settle (each 1-cycle's options shuffled on their own, as in
superperm.forest.settle), attached (loops hung on the kernel first), scarce (loops whose 1-cycles have the fewest other
loops first), and for each network the map after 1, 2, 4 and 8 passes.
Each order runs with three seeds (the seed breaks ties and sets the restarts). Times are single-threaded; the map's
time is given apart from the solver's."""
import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch

from common import DATA, Kernel, R, board, solve
from net import MapNet, loop_map, prepare

out, n, split, label, count, cap = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4], int(sys.argv[5]), int(sys.argv[6])
torch.set_num_threads(1)
nets = {}
for p in sys.argv[7:]:
    nets[Path(p).stem] = MapNet()
    nets[Path(p).stem].load_state_dict(torch.load(p))
    nets[Path(p).stem].eval()
routes = [r for r in R.read(DATA / "routes.jsonl.gz") if r["kind"] == "kernel" and r["n"] == n and r["split"] == split and r["label"] == label]
routes = random.Random(5).sample(routes, min(count, len(routes)))
b = prepare(board(n))


def attached(k):
    return (k.hits == 1).astype(float)


def scarce(k):
    usable = (~k.bad).astype(float)
    at = (usable @ b.inc) * (~k.on)                      # loops left for each 1-cycle off the kernel
    return -np.where(k.on[b.members], 99, at[b.members]).min(1)


solve(Kernel("5555", 6))
with open(out, "w") as f:
    for r in routes:
        k = Kernel(r["route"], n, r["entry"])
        rec = dict(id=r["id"], route=r["route"], need=k.need, family=r["family"], runs={})
        orders = [("random", lambda: None), ("settle", lambda: "settle"), ("attached", lambda: attached(k)), ("scarce", lambda: scarce(k))]
        orders += [(f"{name}/{p}", lambda net=net, p=p: loop_map(net, k, p)) for name, net in nets.items() for p in (1, 2, 4, 8)]
        for name, fn in orders:
            t0 = time.perf_counter()
            order = fn()
            t1 = time.perf_counter()
            runs = []
            for seed in range(3):
                t2 = time.perf_counter()
                s = solve(k, order, cap=cap, seed=seed, check=False)
                runs.append((s[0], s[2], round(1000 * (time.perf_counter() - t2), 3)))
            rec["runs"][name] = dict(order_ms=round(1000 * (t1 - t0), 3), runs=runs)
        f.write(json.dumps(rec) + "\n")
        f.flush()
