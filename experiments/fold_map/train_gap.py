"""Train the gap map on the n=6 training gaps.  usage: train_gap.py OUT.pt EPOCHS SEED THREADS
Target: the 1-cycles and 2-cycles of a working fill. A gap with several working fills offers up to four of them and
the loss counts the nearest."""
import json
import sys
import time

import numpy as np
import torch
from torch import nn

from common import DATA, R
from gapmap import E, GapNet, features, fill_sets

out, epochs, seed, threads = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
torch.set_num_threads(threads)
torch.manual_seed(seed)
rng = np.random.default_rng(seed)
CHOICES = 4
split = {r["id"]: r["split"] for r in R.read(DATA / "routes.jsonl.gz") if r["n"] == 6}
b = E.board(6)
data = {"train": [], "val": []}
for g in R.read(DATA / "route_gaps.jsonl.gz"):
    if split.get(g["route"]) in ("train", "val") and g["split"] in data:
        s = E.start(g["text"], g["from"], g["to"], 6)
        fills = sorted({tuple(E.fill_of(t, g["from"], g["to"])) for t in g["answers"]})
        data[g["split"]].append((*features(s), [fill_sets(s, f) for f in fills]))
print({k: len(v) for k, v in data.items()}, flush=True)


def loss_of(net, items, r):
    ring, loop, glob = (torch.from_numpy(np.stack([x[i] for x in items])) for i in range(3))
    tr, tq = np.zeros((len(items), CHOICES, b.nr), np.float32), np.zeros((len(items), CHOICES, b.nq), np.float32)
    for i, x in enumerate(items):
        pick = r.permutation(len(x[3]))[:CHOICES]
        for c in range(CHOICES):
            rings, loops = x[3][pick[c % len(pick)]]
            tr[i, c, rings] = 1
            tq[i, c, loops] = 1
    pr, pq = net(b, ring, loop, glob)
    free = ring[:, :, 4]
    lr = nn.functional.binary_cross_entropy_with_logits(pr[:, None].expand(-1, CHOICES, -1), torch.from_numpy(tr), reduction="none")
    lq = nn.functional.binary_cross_entropy_with_logits(pq[:, None].expand(-1, CHOICES, -1), torch.from_numpy(tq), reduction="none")
    per = (lr * free[:, None]).sum(2) / free.sum(1, keepdim=True) + lq.mean(2)
    return per.amin(1).mean()


net = GapNet()
BS = 64
per_epoch = len(data["train"]) // BS
steps = epochs * per_epoch
opt = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=1e-3)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, 2e-3, total_steps=steps + 1, pct_start=0.1)
print("parameters", sum(p.numel() for p in net.parameters()), "steps", steps, flush=True)
t0 = time.time()
for ep in range(epochs):
    order = rng.permutation(len(data["train"]))
    tot = []
    net.train()
    for k in range(per_epoch):
        l = loss_of(net, [data["train"][i] for i in order[BS * k:BS * (k + 1)]], rng)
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
        v = np.mean([loss_of(net, data["val"][k:k + 64], r).item() for k in range(0, len(data["val"]), 64)])
    print(json.dumps(dict(epoch=ep + 1, train=round(float(np.mean(tot)), 4), val=round(float(v), 4), seconds=round(time.time() - t0))), flush=True)
    torch.save(net.state_dict(), out)
