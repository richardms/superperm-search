"""Train on 5,907 main paths with one family kept out and test on that family.
usage: retrain.py START.pt SEED STEPS THREADS OUT.json FOLD [FOLD ...]      FOLD 0-3 as in common.fold; 4 keeps none out
Each run starts from weights trained at n=6. Final weights are used, nothing is picked by its test score.
The 5,905 family is never trained on; fold 4 tests on it."""
import random
import time

import torch
from common import *  # noqa: F403
from net import RouteNet, encode
from torch import nn

path, seed, steps, threads, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
torch.set_num_threads(threads)
D = [d for d in mirror_labels().values() if d["value"] == 5 and d["label"] != "open"]
for d in D:
    d["fold"], d["group"], d["state"] = fold(d["route"]), core(d["route"], 5), whole(d["route"])


def record_family():
    Z = [r for r in lines(ROOT / "data/route_training_set/routes.jsonl.gz") if r["n"] == 7 and r["kind"] == "kernel" and r["score"] == 15 and r["rows"] > 1]
    live = [r for r in Z if r["label"] == "works"]
    dead = [r for r in Z if r["label"] == "dead" and "passes_fast_test" in r["source"] and 62 <= r["rows"] <= 74]
    return live + random.Random(0).sample(dead, min(len(dead), 3000))


def score(net, S):
    net.eval()
    with torch.no_grad():
        return np.concatenate([net.works(S[0].b, encode(S[k:k + 64])).numpy() for k in range(0, len(S), 64)])


def plain(X, y, T):
    """logistic regression on `shape`, classes weighted equally"""
    m, s = X.mean(0), X.std(0) + 1e-6
    X, T = (torch.tensor((a - m) / s, dtype=torch.float32) for a in (X, T))
    y = torch.tensor(y, dtype=torch.float32)
    w, b = torch.zeros(X.shape[1], requires_grad=True), torch.zeros(1, requires_grad=True)
    opt = torch.optim.LBFGS([w, b], max_iter=200)
    k = torch.where(y > 0, 0.5 / y.sum(), 0.5 / (1 - y).sum())

    def f():
        opt.zero_grad()
        a = (k * nn.functional.binary_cross_entropy_with_logits(X @ w + b, y, reduction="none")).sum() + 1e-3 * (w ** 2).sum()
        a.backward()
        return a
    opt.step(f)
    return (T @ w + b).detach().numpy()


for q in map(int, sys.argv[6:]):
    t0, rng = time.time(), random.Random(seed)
    torch.manual_seed(seed)
    train = [d for d in D if d["fold"] != q]
    live, by = collections.defaultdict(list), collections.defaultdict(list)
    for d in train:
        if d["label"] == "works":
            live[d["group"]].append(d)
        else:
            by[d["rows"], d["pairs"]].append(d)
    dead = [d for v in by.values() for d in v]
    net = RouteNet()
    net.load_state_dict(torch.load(path))
    opt = torch.optim.AdamW(net.parameters(), 5e-4, weight_decay=1e-2)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, 5e-4, total_steps=steps + 1, pct_start=0.1)
    groups, log = sorted(live), []
    size = [len(live[g]) ** 0.5 for g in groups]                     # big families count, but less than by their number
    for i in range(steps):
        net.train()
        p = [rng.choice(live[g]) for g in rng.choices(groups, size, k=16)]
        n = [rng.choice(by.get((d["rows"], d["pairs"])) or dead) for d in p] + rng.sample(dead, 16)
        b = nn.functional.binary_cross_entropy_with_logits(net.works(p[0]["state"].b, encode([d["state"] for d in p + n])), torch.tensor([1.0] * 16 + [0.0] * 32))
        opt.zero_grad()
        b.backward()
        nn.utils.clip_grad_norm_(net.parameters(), 1.0)
        opt.step()
        sched.step()
        log.append(b.item())
    old = RouteNet()
    old.load_state_dict(torch.load(path))
    if q < 4:
        test = [d for d in D if d["fold"] == q]
        y, S, T = [d["label"] == "works" for d in test], [d["state"] for d in test], [d["route"] for d in test]
    else:
        test = record_family()
        y, S, T = [d["label"] == "works" for d in test], [whole(d["route"]) for d in test], [d["route"] for d in test]
    X = np.array([shape(d["route"]) for d in train], float)
    lr = plain(X, [d["label"] == "works" for d in train], np.array([shape(t) for t in T], float))
    rec = dict(fold=q, seed=seed, start=Path(path).stem, steps=steps, seconds=round(time.time() - t0), loss=[round(float(np.mean(log[:20])), 3), round(float(np.mean(log[-20:])), 3)],
               test=[[t, bool(a), float(b), float(c), float(d)] for t, a, b, c, d in zip(T, y, score(old, S), score(net, S), lr)])
    with open(out, "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(q, seed, rec["seconds"], "s, loss", rec["loss"], flush=True)
    torch.save(net.state_dict(), f"{out}.f{q}s{seed}.pt")
