"""Train and evaluate the completion predictor.

python -m superperm.ml.train --data results/labels_n6.csv --split length --out results/model_n6.pt
Splits: "random" (80/20 by kernel), "length" (train on shorter kernels, test on
the longest ones: the situation at n=7, where we want to rank kernels longer
than anything labelled). Reports AUC and how many completable kernels survive
if the solver only tries the top 10/20/50% of the ranking, for the network and
for a logistic-regression baseline on simple counts.
"""
from __future__ import annotations

import argparse
import csv
import json
import time

import numpy as np
import torch

from .features import kernel_masks, membership
from .model import CompletionNet, graph_index, graph_inputs, hand_features


def load(paths, keep_timeouts=False):
    rows = []
    for p in paths:
        with open(p) as f:
            rows += [r for r in csv.DictReader(f) if r["label"] in ("solved", "infeasible")]
    data = []
    for r in rows:
        n = int(r["n"])
        ik, us = kernel_masks(r["digits"], n)
        cyc, tc = graph_inputs(ik, us, n)
        data.append(dict(n=n, digits=r["digits"], y=float(r["label"] == "solved"), cyc=cyc, tc=tc,
                         hand=hand_features(ik, us, n), quick=r.get("quick", ""), score=int(r["score"])))
    return data


def auc(y, s):
    y, s = np.asarray(y), np.asarray(s)
    order = np.argsort(s)
    ranks = np.empty(len(s))
    ranks[order] = np.arange(1, len(s) + 1)
    pos = y == 1
    npos, nneg = pos.sum(), (~pos).sum()
    if npos == 0 or nneg == 0:
        return float("nan")
    return float((ranks[pos].sum() - npos * (npos + 1) / 2) / (npos * nneg))


def kept(y, s, frac):
    """Share of completable kernels in the top `frac` of the ranking."""
    y, s = np.asarray(y), np.asarray(s)
    k = max(1, int(round(len(s) * frac)))
    top = np.argsort(-s)[:k]
    return float(y[top].sum() / max(y.sum(), 1))


def report(name, y, s):
    r = dict(model=name, n=len(y), positives=int(sum(y)), auc=round(auc(y, s), 4),
             **{f"kept@{int(f*100)}%": round(kept(y, s, f), 3) for f in (0.1, 0.2, 0.5)})
    print(json.dumps(r), flush=True)
    return r


def batches(items, size, rng=None):
    idx = np.arange(len(items))
    if rng is not None:
        rng.shuffle(idx)
    for i in range(0, len(idx), size):
        yield [items[j] for j in idx[i:i + size]]


def by_n(items):
    out = {}
    for it in items:
        out.setdefault(it["n"], []).append(it)
    return out


def predict(net, items, device, size=64):
    net.eval()
    scores = {}
    with torch.no_grad():
        for n, group in by_n(items).items():
            M = graph_index(n, device)
            for b in batches(group, size):
                cyc = torch.tensor(np.stack([x["cyc"] for x in b]), device=device)
                tc = torch.tensor(np.stack([x["tc"] for x in b]), device=device)
                for x, v in zip(b, net(cyc, tc, M, n).cpu().numpy()):
                    scores[id(x)] = float(v)
    return [scores[id(x)] for x in items]


def train_net(train, device, epochs=30, lr=2e-3, hidden=64, layers=6, size=64, seed=0, log=True):
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    net = CompletionNet(hidden, layers).to(device)
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    groups = by_n(train)
    Ms = {n: graph_index(n, device) for n in groups}
    for ep in range(epochs):
        net.train()
        t0, tot, cnt = time.time(), 0.0, 0
        jobs = [(n, b) for n, g in groups.items() for b in batches(g, size, rng)]
        rng.shuffle(jobs)
        for n, b in jobs:
            cyc = torch.tensor(np.stack([x["cyc"] for x in b]), device=device)
            tc = torch.tensor(np.stack([x["tc"] for x in b]), device=device)
            y = torch.tensor([x["y"] for x in b], device=device)
            loss = torch.nn.functional.binary_cross_entropy_with_logits(net(cyc, tc, Ms[n], n), y)
            opt.zero_grad()
            loss.backward()
            opt.step()
            tot += loss.item() * len(b)
            cnt += len(b)
        sched.step()
        if log:
            print(f"epoch {ep+1} loss {tot/cnt:.4f} {time.time()-t0:.0f}s", flush=True)
    return net


def logreg(train, test, steps=2000):
    X = torch.tensor(np.stack([x["hand"] for x in train]))
    mu, sd = X.mean(0), X.std(0) + 1e-6
    X = (X - mu) / sd
    y = torch.tensor([x["y"] for x in train])
    w = torch.zeros(X.shape[1], requires_grad=True)
    b = torch.zeros(1, requires_grad=True)
    opt = torch.optim.LBFGS([w, b], max_iter=steps)

    def closure():
        opt.zero_grad()
        loss = torch.nn.functional.binary_cross_entropy_with_logits(X @ w + b, y) + 1e-3 * (w ** 2).sum()
        loss.backward()
        return loss
    opt.step(closure)
    Xt = (torch.tensor(np.stack([x["hand"] for x in test])) - mu) / sd
    return (Xt @ w + b).detach().numpy().tolist()


def split(data, how, seed=0, test_frac=0.2):
    rng = np.random.default_rng(seed)
    if how == "random":
        idx = rng.permutation(len(data))
        cut = int(len(data) * (1 - test_frac))
        return [data[i] for i in idx[:cut]], [data[i] for i in idx[cut:]]
    if how == "length":
        lens = sorted(len(x["digits"]) for x in data)
        cut = lens[int(len(lens) * (1 - test_frac))]
        return [x for x in data if len(x["digits"]) < cut], [x for x in data if len(x["digits"]) >= cut]
    raise ValueError(how)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", nargs="+", required=True)
    ap.add_argument("--test-data", nargs="*", default=[])
    ap.add_argument("--split", default="random")
    ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--hidden", type=int, default=64)
    ap.add_argument("--layers", type=int, default=6)
    ap.add_argument("--skip-quick", action="store_true", help="drop kernels the cheap checks already rule out")
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    ap.add_argument("--out")
    a = ap.parse_args()
    data = load(a.data)
    if a.skip_quick:
        data = [x for x in data if not x["quick"]]
    if a.test_data:
        train, test = data, [x for x in load(a.test_data) if not (a.skip_quick and x["quick"])]
    else:
        train, test = split(data, a.split)
    print(f"train {len(train)} ({sum(x['y'] for x in train):.0f} completable), "
          f"test {len(test)} ({sum(x['y'] for x in test):.0f} completable)", flush=True)
    net = train_net(train, a.device, a.epochs, hidden=a.hidden, layers=a.layers)
    y = [x["y"] for x in test]
    results = [report("gnn", y, predict(net, test, a.device)), report("logreg", y, logreg(train, test)),
               report("score", y, [x["score"] for x in test]), report("shorter", y, [-len(x["digits"]) for x in test])]
    if a.out:
        torch.save(dict(state=net.state_dict(), hidden=a.hidden, layers=a.layers, results=results), a.out)


if __name__ == "__main__":
    main()
