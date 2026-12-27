"""How good is the map, and how good would it have to be?  usage: diagnose.py SOLUTIONS.jsonl N SPLIT COUNT NET.pt...
1. The one-pass map against the known loop sets of held-out kernels: AUC over all (2-cycle, hanging place) pairs
   the solver may use, and the share of the map's top choices that are right, each for the best-matching known set.
2. Solver steps per loop needed when the order comes from a true set ("oracle"): loops alone, loops with the
   1-cycle they hang from, and the latter with part of the set hidden."""
import json
import random
import sys
from pathlib import Path

import numpy as np
import torch

from common import DATA, Kernel, R, board, hangs, solve
from net import MapNet, encode, loop_map, prepare

sols, n, split, count = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4])
torch.set_num_threads(2)
routes = {r["id"]: r for r in R.read(DATA / "routes.jsonl.gz") if r["kind"] == "kernel"}
items = [json.loads(line) for line in open(sols)]
items = [d for d in items if routes[d["route"]]["n"] == n and routes[d["route"]]["split"] == split]
if not items:
    raise SystemExit(f"No solutions for n={n}, split={split}. Export this split with make_solutions.py.")
items = random.Random(3).sample(items, min(count, len(items)))
nets = {}
for p in sys.argv[5:]:
    nets[Path(p).stem] = MapNet()
    nets[Path(p).stem].load_state_dict(torch.load(p))
    nets[Path(p).stem].eval()


def auc(y, s):
    pos, neg = s[y], s[~y]
    d = pos[:, None] - neg[None]
    return float((d > 0).mean() + 0.5 * (d == 0).mean())


rng = np.random.default_rng(0)
res = {}
b = prepare(board(n))
for d in items:
    r = routes[d["route"]]
    k = Kernel(r["route"], n, r["entry"])
    ok = encode(b, k.on[None], k.bad[None], np.zeros((1, b.nq)))[3][0] > 0
    S = np.zeros((len(d["loops"]), b.nq, n - 1), bool)
    for i, s in enumerate(d["loops"]):
        for q, a in hangs(k, s).items():
            S[i, q, a] = True
    for name, net in nets.items():
        m = loop_map(net, k, 1)
        res.setdefault((name, "AUC"), []).append(max(auc(s[ok], m[ok]) for s in S))
        top = np.argsort(-np.where(ok, m, -1e9), axis=None)[:k.need]
        res.setdefault((name, "share of the top choices that are right"), []).append(max(s.reshape(-1)[top].mean() for s in S))
    res.setdefault(("random", "steps per loop needed"), []).append(solve(k, None, check=False)[2] / k.need)
    res.setdefault(("oracle", "steps per loop needed, true loops without the hanging place"), []).append(solve(k, S[0].any(1).astype(float), check=False)[2] / k.need)
    for hide in (0.0, 0.1, 0.25, 0.5):
        m = S[0] * (rng.random(b.nq) >= hide)[:, None]
        res.setdefault(("oracle", f"steps per loop needed, {int(100 * hide)}% of the true loops hidden"), []).append(solve(k, m.astype(float), check=False)[2] / k.need)
print(f"n={n} {split}: {len(items)} kernels")
for key, v in res.items():
    print(f"  {key[0]:10s} {key[1]:62s} mean {np.mean(v):9.3f}  median {np.median(v):9.3f}")
