"""Train the loop map.  usage: train.py OUT.pt SOLUTIONS.jsonl EPOCHS SEED THREADS NS
NS: "6" trains on n=6 training kernels only, "67" adds the n=7 training kernels (the 5,905 family and the 5,908 one).
One example = a training kernel, one of its known loop sets, and a random part of that set given as input. The
target is the rest of the set. Half the examples give nothing, which is the one-pass case."""
import json
import random
import sys
import time

import numpy as np
import torch
from torch import nn

from common import DATA, Kernel, R, board, hangs
from net import MapNet, encode, prepare

out, sols, epochs, seed, threads, ns = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
torch.set_num_threads(threads)
torch.manual_seed(seed)
rng = np.random.default_rng(seed)
routes = {r["id"]: r for r in R.read(DATA / "routes.jsonl.gz") if r["kind"] == "kernel"}
data = {}
for line in open(sols):
    d = json.loads(line)
    r = routes[d["route"]]
    if str(r["n"]) in ns and r["split"] in ("train", "val") and d["loops"]:
        k = Kernel(r["route"], r["n"], r["entry"])
        sets = []
        for s in d["loops"]:
            h = hangs(k, s)
            sets.append((np.array(s), np.array([h[q] for q in s])))
        data.setdefault((r["n"], r["split"]), []).append((k.on, k.bad, sets))
print({k: (len(v), sum(len(x[2]) for x in v)) for k, v in data.items()}, flush=True)


CHOICES = 4


def batch(items, n, r):
    """Half the examples give part of one set and ask for its rest. The other half give nothing and offer up to
    CHOICES known sets as targets; the loss takes the one the map is nearest to, so that a kernel with several
    answers does not teach their average."""
    b = prepare(board(n))
    on, bad = np.stack([x[0] for x in items]), np.stack([x[1] for x in items])
    sol, given = np.zeros((len(items), CHOICES, b.nq, n - 1), np.float32), np.zeros((len(items), b.nq), np.float32)
    for i, x in enumerate(items):
        if r.random() < 0.5:
            s, h = x[2][r.integers(len(x[2]))]
            sol[i, :, s, h] = 1
            given[i, s[r.random(len(s)) < r.random()]] = 1
        else:
            pick = r.permutation(len(x[2]))[:CHOICES]
            for c in range(CHOICES):
                s, h = x[2][pick[c % len(pick)]]
                sol[i, c, s, h] = 1
    ring, loop, glob, cand = encode(b, on, bad, given)
    return b, ring, loop, glob, torch.from_numpy(cand), torch.from_numpy(sol)


def loss_of(net, items, n, r):
    b, ring, loop, glob, cand, sol = batch(items, n, r)
    logit = net(b, ring, loop, glob)[:, None].expand(-1, CHOICES, -1, -1)
    l = nn.functional.binary_cross_entropy_with_logits(logit, sol, reduction="none")
    per = (l * cand[:, None]).sum((2, 3)) / cand.sum((1, 2)).clamp_min(1)[:, None]
    return per.amin(1).mean()


net = MapNet()
BS = {6: 64, 7: 8}
per_epoch = len(data[6, "train"]) // BS[6]
steps = epochs * per_epoch
opt = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=1e-3)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, 2e-3, total_steps=steps + 1, pct_start=0.1)
print("parameters", sum(p.numel() for p in net.parameters()), "steps", steps, flush=True)
t0 = time.time()
for ep in range(epochs):
    order = rng.permutation(len(data[6, "train"]))
    tot = []
    net.train()
    for k in range(per_epoch):
        n = 7 if "7" in ns and k % 4 == 3 else 6
        pool = data[n, "train"]
        items = [pool[i] for i in (order[BS[6] * k:BS[6] * (k + 1)] if n == 6 else rng.integers(len(pool), size=BS[7]))]
        l = loss_of(net, items, n, rng)
        opt.zero_grad()
        l.backward()
        nn.utils.clip_grad_norm_(net.parameters(), 1.0)
        opt.step()
        sched.step()
        tot.append(l.item())
        if ep == 0 and k == 20:
            print("20 steps", round(time.time() - t0, 1), "s", flush=True)
    net.eval()
    with torch.no_grad():
        r = np.random.default_rng(0)
        v = np.mean([loss_of(net, data[6, "val"][k:k + 64], 6, r).item() for k in range(0, len(data[6, "val"]), 64)])
    print(json.dumps(dict(epoch=ep + 1, train=round(float(np.mean(tot)), 4), val=round(float(v), 4), seconds=round(time.time() - t0))), flush=True)
    torch.save(net.state_dict(), out)
