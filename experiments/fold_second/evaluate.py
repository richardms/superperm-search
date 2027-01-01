"""The unchanged loop map on placed kernels: how right it is, and the exact solver's steps and time in its order.

usage: evaluate.py SET OUT.jsonl [SHARD OF]
SET: second (one random place of the pieces for each of the 250 main paths), shortest (all 18 places for the one main
path with 31 loops left), first SOLUTIONS.jsonl as last argument (the 36 `val_ends` kernels of the first family, the
control, no pieces; the stored sets of loops need not be all there are)
Orders and seeds are those of experiments/fold_map/evaluate.py. "true" is the order taken from a known finish.
"scarce" tries loops first whose 1-cycles have few other loops, "blank" is the same network with random weights: what
the passes and the solver's rules give without any training."""
import gzip
import json
import random
import sys
import time

import numpy as np
import torch

from placed import ROOT, Placed, board, hangs, loop_map, solve, view
from common import DATA, R  # noqa: E402  (placed puts experiments/fold_map on the path)
from net import MapNet  # noqa: E402

CAP = 300_000


def cases(name, extra=None):
    if name == "first":
        sets = {d["route"]: d["loops"] for d in map(json.loads, open(extra))}
        rows = [r for r in R.read(DATA / "routes.jsonl.gz") if r["kind"] == "kernel" and r["n"] == 7 and r["split"] == "val_ends" and r["label"] == "works"]
        return [dict(route=r["route"], start=r["entry"], pieces=[], loops=sets.get(r["id"], [])) for r in rows]
    rows = {}
    for r in map(json.loads, gzip.open(ROOT / "data/fold_second/cases.jsonl.gz", "rt")):
        rows.setdefault(r["route"], []).append(r)
    if name == "shortest":
        return max(rows.values(), key=lambda v: len(v[0]["loops"][0]))
    rng = random.Random(364)
    return [rng.choice(v) for _, v in sorted(rows.items())]


def auc(y, s):
    d = s[y][:, None] - s[~y][None]
    return float((d > 0).mean() + 0.5 * (d == 0).mean())


def scarce(k):
    b = board(k.n)
    at = (~k.bad).astype(float) @ b.inc
    return -np.where((k.on | k.apart)[b.members], 99, at[b.members]).min(1)


def quality(k, sets, score):
    """AUC over the pairs (2-cycle, 1-cycle it hangs from) the solver may use, and how many of the map's first
    choices, as many as loops are missing, are right: as pairs, and as 2-cycles alone. Best known set each."""
    ok = view(k, np.zeros((1, board(k.n).nq), np.float32))[3][0] > 0
    s = np.where(ok, score, -1e9)
    top, loops = np.argsort(-s, axis=None)[:k.need], np.argsort(-s.max(1))[:k.need]
    return dict(auc=max(auc(y[ok], score[ok]) for y in sets), pairs=int(max(y.reshape(-1)[top].sum() for y in sets)),
                loops=int(max(y.any(1)[loops].sum() for y in sets)), chance=float(k.need / (~k.bad).sum()))


if __name__ == "__main__":
    name, out = sys.argv[1], sys.argv[2]
    shard, of = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 1)
    torch.set_num_threads(1)
    nets = {}
    for p in ("loop_map_n6", "loop_map_n67"):
        nets[p] = MapNet()
        nets[p].load_state_dict(torch.load(ROOT / f"data/fold_map/{p}.pt"))
        nets[p].eval()
    torch.manual_seed(0)
    nets["blank"] = MapNet().eval()
    todo = cases(name, sys.argv[-1])[shard::of]
    warm = Placed(todo[0]["route"], todo[0]["pieces"], 7, todo[0].get("start", 0))
    solve(warm)
    for m in nets.values():
        loop_map(m, warm)
    with open(out, "w") as f:
        for r in todo:
            k = Placed(r["route"], r["pieces"], 7, r.get("start", 0))
            sets = np.zeros((len(r["loops"]), board(7).nq, 6), bool)
            for i, s in enumerate(r["loops"]):
                for q, a in hangs(k, s).items():
                    sets[i, q, a] = True
            rec = dict(route=r["route"], need=k.need, choices=int((~k.bad).sum()), apart=int(k.apart.sum()), runs={}, quality={})
            orders = [("random", lambda: None), ("settle", lambda: "settle"), ("attached", lambda: (k.hits == 1).astype(float)), ("scarce", lambda: scarce(k))]
            if len(sets):
                orders.append(("true", lambda: sets[0].astype(float)))
            orders += [(f"{m}/{p}", lambda net=net, p=p: loop_map(net, k, p)) for m, net in nets.items() for p in ((1, 4) if m == "blank" else (1, 2, 4, 8))]
            if k.apart.any():
                orders += [(f"{m}/{p}/main", lambda net=net, p=p: loop_map(net, k, p, "main")) for m, net in nets.items() if m != "blank" for p in (1, 4)]
            for label, fn in orders:
                t0 = time.perf_counter()
                order = fn()
                t1, runs = time.perf_counter(), []
                for seed in range(3):
                    t2 = time.perf_counter()
                    status, loops, steps = solve(k, order, cap=CAP, seed=seed)
                    runs.append((status, steps, round(1000 * (time.perf_counter() - t2), 3)))
                    assert status != "works" or k.string(loops), "the loops make no string"
                rec["runs"][label] = dict(order_ms=round(1000 * (t1 - t0), 3), runs=runs)
                if label.startswith(("loop_map", "blank")) and len(sets):
                    rec["quality"][label] = quality(k, sets, order)
            f.write(json.dumps(rec) + "\n")
            f.flush()
